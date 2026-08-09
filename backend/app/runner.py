from __future__ import annotations

import io
import json
import sys
import traceback
from pathlib import Path
from typing import Any


CJK_FONT_CANDIDATES = (
    "Microsoft YaHei",
    "Noto Sans SC",
    "SimHei",
    "SimSun",
    "Microsoft JhengHei",
    "PingFang SC",
    "Heiti SC",
    "WenQuanYi Micro Hei",
    "Source Han Sans SC",
    "Arial Unicode MS",
)

WINDOWS_CJK_FONT_FILES = (
    Path("C:/Windows/Fonts/msyh.ttc"),
    Path("C:/Windows/Fonts/msyhbd.ttc"),
    Path("C:/Windows/Fonts/simhei.ttf"),
    Path("C:/Windows/Fonts/simsun.ttc"),
)

DOCUMENT_STYLE = """
html, body { margin: 0; min-height: 100%; background: #FFFFFF; color: #202522; }
body { font-family: "Segoe UI Variable", "PingFang SC", "Microsoft YaHei", sans-serif; }
.visualization-root { box-sizing: border-box; min-height: 100vh; padding: 16px; }
svg, canvas, img { max-width: 100%; height: auto; }
"""


def configure_matplotlib_defaults() -> None:
    """为 Matplotlib 预设中文字体，避免标题和坐标轴中文渲染成方块。"""
    try:
        import matplotlib
        from matplotlib import font_manager
    except ImportError:
        return

    for font_path in WINDOWS_CJK_FONT_FILES:
        if font_path.exists():
            font_manager.fontManager.addfont(str(font_path))

    available_fonts = {font.name for font in font_manager.fontManager.ttflist}
    selected_fonts = [
        font_name
        for font_name in CJK_FONT_CANDIDATES
        if font_name in available_fonts
    ]
    if selected_fonts:
        existing_fonts = list(matplotlib.rcParams.get("font.sans-serif", []))
        matplotlib.rcParams["font.family"] = "sans-serif"
        matplotlib.rcParams["font.sans-serif"] = selected_fonts + [
            font_name
            for font_name in existing_fonts
            if font_name not in selected_fonts
        ]

    # 中文字体环境下把 U+2212 负号关掉，避免坐标轴负数再次缺字。
    matplotlib.rcParams["axes.unicode_minus"] = False


def wrap_document(content: str) -> str:
    lowered = content.lstrip().lower()
    if lowered.startswith("<!doctype") or lowered.startswith("<html"):
        return content
    return (
        "<!doctype html><html lang=\"zh-CN\"><head>"
        "<meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        f"<style>{DOCUMENT_STYLE}</style></head>"
        f"<body><main class=\"visualization-root\">{content}</main></body></html>"
    )


def render_matplotlib(value: Any) -> str | None:
    try:
        from matplotlib.figure import Figure
    except ImportError:
        return None
    if not isinstance(value, Figure):
        return None

    output = io.StringIO()
    value.savefig(output, format="svg", bbox_inches="tight")
    return wrap_document(output.getvalue())


def render_plotly(value: Any) -> str | None:
    module_name = value.__class__.__module__
    if not module_name.startswith("plotly") or not hasattr(value, "to_html"):
        return None
    return value.to_html(
        full_html=True,
        include_plotlyjs=True,
        config={"responsive": True, "displaylogo": False},
    )


def render_altair(value: Any) -> str | None:
    module_name = value.__class__.__module__
    if not module_name.startswith("altair") or not hasattr(value, "to_html"):
        return None
    return value.to_html()


def render_bokeh(value: Any) -> str | None:
    module_name = value.__class__.__module__
    if not module_name.startswith("bokeh"):
        return None
    try:
        from bokeh.embed import file_html
        from bokeh.resources import INLINE

        return file_html(value, INLINE, "参数视界")
    except (ImportError, ValueError, TypeError):
        return None


def render_folium(value: Any) -> str | None:
    module_name = value.__class__.__module__
    if not module_name.startswith("folium") or not hasattr(value, "get_root"):
        return None
    return value.get_root().render()


def render_value(value: Any) -> str:
    if isinstance(value, str):
        return wrap_document(value)

    for adapter in (
        render_plotly,
        render_matplotlib,
        render_altair,
        render_bokeh,
        render_folium,
    ):
        rendered = adapter(value)
        if rendered is not None:
            return rendered

    representation = getattr(value, "_repr_html_", None)
    if callable(representation):
        return wrap_document(str(representation()))

    raise TypeError(
        "render(params) 返回了不支持的对象。请返回 HTML 字符串、Plotly、"
        "Matplotlib、Altair、Bokeh 或 Folium 图形。"
    )


def find_implicit_matplotlib_figure() -> Any | None:
    try:
        import matplotlib.pyplot as plt

        figure_numbers = plt.get_fignums()
        if figure_numbers:
            return plt.figure(figure_numbers[-1])
    except ImportError:
        return None
    return None


def execute_job(job_path: Path) -> dict[str, str | None]:
    configure_matplotlib_defaults()

    job = json.loads(job_path.read_text(encoding="utf-8"))
    code = str(job["code"])
    parameters = dict(job["parameters"])
    namespace: dict[str, Any] = {
        "__name__": "__visualization__",
        "PARAMS": parameters,
    }

    exec(compile(code, "<用户可视化代码>", "exec"), namespace, namespace)
    render_function = namespace.get("render")
    if callable(render_function):
        value = render_function(parameters)
    else:
        value = namespace.get("result")

    if value is None:
        value = find_implicit_matplotlib_figure()
    if value is None:
        raise ValueError(
            "代码没有产生可视化结果。请定义 render(params) 并返回图形或 HTML，"
            "也可以把结果赋给全局变量 result。"
        )

    return {"html": render_value(value), "error": None}


def main() -> None:
    job_path = Path(sys.argv[1])
    result_path = Path(sys.argv[2])
    try:
        result = execute_job(job_path)
    except Exception:
        result = {"html": None, "error": traceback.format_exc()}
    result_path.write_text(
        json.dumps(result, ensure_ascii=False),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
