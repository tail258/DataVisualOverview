from __future__ import annotations

import ast
from collections.abc import Iterable

from ..schemas import ParameterDefinition
from .schemas import SafetyFinding, SafetyReport


ALLOWED_IMPORT_ROOTS = {
    "altair",
    "bokeh",
    "collections",
    "datetime",
    "folium",
    "itertools",
    "json",
    "math",
    "matplotlib",
    "numpy",
    "pandas",
    "plotly",
    "scipy",
    "seaborn",
    "statistics",
    "typing",
}
FORBIDDEN_CALLS = {
    "__import__",
    "breakpoint",
    "compile",
    "delattr",
    "dir",
    "eval",
    "exec",
    "getattr",
    "globals",
    "help",
    "input",
    "locals",
    "open",
    "setattr",
    "super",
    "type",
    "vars",
}
FORBIDDEN_ATTRIBUTE_CALLS = {
    "load",
    "loads",
    "read_bytes",
    "read_csv",
    "read_excel",
    "read_html",
    "read_json",
    "read_pickle",
    "read_text",
    "savefig",
    "to_csv",
    "to_excel",
    "to_html",
    "to_json",
    "to_pickle",
    "write_bytes",
    "write_html",
    "write_image",
    "write_text",
}
FORBIDDEN_DUNDER_STRINGS = {
    "__bases__",
    "__builtins__",
    "__class__",
    "__dict__",
    "__globals__",
    "__import__",
    "__mro__",
    "__subclasses__",
}
FORBIDDEN_MODULES = {
    "asyncio",
    "httpx",
    "importlib",
    "os",
    "pathlib",
    "requests",
    "shutil",
    "socket",
    "subprocess",
    "sys",
    "urllib",
}


class _SafetyVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.blocking_findings: list[SafetyFinding] = []
        self.warnings: list[SafetyFinding] = []
        self.render_function: ast.FunctionDef | ast.AsyncFunctionDef | None = None

    def block(self, code: str, message: str) -> None:
        self.blocking_findings.append(SafetyFinding(code=code, message=message))

    def warn(self, code: str, message: str) -> None:
        self.warnings.append(SafetyFinding(code=code, message=message))

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self._validate_import(alias.name)
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module:
            self._validate_import(node.module)
        self.generic_visit(node)

    def _validate_import(self, module: str) -> None:
        root = module.split(".", 1)[0]
        if root in FORBIDDEN_MODULES or root not in ALLOWED_IMPORT_ROOTS:
            self.block("forbidden_import", f"不允许导入模块：{module}")

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
            self.block("forbidden_call", f"不允许调用：{node.func.id}")
        if not isinstance(node.func, (ast.Name, ast.Attribute)):
            self.block("dynamic_call", "不允许通过下标或表达式动态调用函数")
        if isinstance(node.func, ast.Attribute):
            root = _attribute_root(node.func)
            if root in FORBIDDEN_MODULES:
                self.block("forbidden_call", f"不允许调用 {root} 模块能力")
            if node.func.attr in FORBIDDEN_ATTRIBUTE_CALLS:
                self.block("forbidden_io", f"不允许调用可能读写文件的能力：{node.func.attr}")
            if node.func.attr.startswith("__"):
                self.block("dunder_access", "不允许访问双下划线属性")
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr.startswith("__"):
            self.block("dunder_access", "不允许访问双下划线属性")
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if node.id.startswith("__"):
            self.block("dunder_access", "不允许访问双下划线名称")
        self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str) and node.value in FORBIDDEN_DUNDER_STRINGS:
            self.block("dunder_string", "不允许使用危险的双下划线字符串")
        self.generic_visit(node)

    def visit_While(self, node: ast.While) -> None:
        if isinstance(node.test, ast.Constant) and node.test.value is True:
            self.warn("unbounded_loop", "检测到 while True，运行可能无法结束")
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        if node.name == "render":
            self.render_function = node
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        if node.name == "render":
            self.render_function = node
        self.generic_visit(node)


def _attribute_root(node: ast.Attribute) -> str | None:
    value: ast.expr = node
    while isinstance(value, ast.Attribute):
        value = value.value
    return value.id if isinstance(value, ast.Name) else None


def _render_parameter_names(node: ast.AST) -> set[str]:
    names: set[str] = set()
    for candidate in ast.walk(node):
        if not isinstance(candidate, ast.Subscript):
            continue
        if not isinstance(candidate.value, ast.Name) or candidate.value.id != "params":
            continue
        slice_node = candidate.slice
        if isinstance(slice_node, ast.Constant) and isinstance(slice_node.value, str):
            names.add(slice_node.value)
    return names


def _deduplicate(findings: Iterable[SafetyFinding]) -> list[SafetyFinding]:
    unique: dict[tuple[str, str], SafetyFinding] = {}
    for finding in findings:
        unique[(finding.code, finding.message)] = finding
    return list(unique.values())


def validate_ai_code(
    code: str, parameters: list[ParameterDefinition]
) -> SafetyReport:
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return SafetyReport(
            blocking_findings=[
                SafetyFinding(code="syntax_error", message=f"Python 语法错误：{error.msg}")
            ]
        )

    visitor = _SafetyVisitor()
    visitor.visit(tree)
    if visitor.render_function is None:
        visitor.block("missing_render", "代码必须定义 render(params) 函数")
    else:
        argument_names = [argument.arg for argument in visitor.render_function.args.args]
        if "params" not in argument_names:
            visitor.block("missing_params_argument", "render 函数必须接收 params 参数")
        used_names = _render_parameter_names(visitor.render_function)
        for parameter in parameters:
            if parameter.name not in used_names:
                visitor.block(
                    "unused_parameter",
                    f"参数“{parameter.label}”没有在 render(params) 中影响结果",
                )

    return SafetyReport(
        blocking_findings=_deduplicate(visitor.blocking_findings),
        warnings=_deduplicate(visitor.warnings),
    )
