from __future__ import annotations

import pytest

from app.ai.sample_data import parse_sample_data
from app.ai.validators import validate_ai_code
from app.schemas import ParameterDefinition


def parameter(name: str) -> ParameterDefinition:
    return ParameterDefinition(
        name=name,
        label=name,
        min_value=1,
        max_value=10,
        step=1,
        default_value=5,
    )


def test_parse_json_returns_record_rows():
    rows = parse_sample_data("json", '[{"city": "上海", "value": 3}]')

    assert rows == [{"city": "上海", "value": 3}]


def test_parse_csv_rejects_more_than_fifty_rows():
    content = "value\n" + "\n".join(str(index) for index in range(51))

    with pytest.raises(ValueError, match="50"):
        parse_sample_data("csv", content)


def test_parse_data_rejects_more_than_thirty_fields():
    payload = {f"field_{index}": index for index in range(31)}

    with pytest.raises(ValueError, match="30"):
        parse_sample_data("json", str([payload]).replace("'", '"'))


def test_validator_blocks_network_and_dynamic_execution():
    report = validate_ai_code("import requests\neval('1 + 1')", [])

    assert report.is_blocked is True
    assert {item.code for item in report.blocking_findings} >= {
        "forbidden_import",
        "forbidden_call",
    }


def test_validator_accepts_render_function_that_reads_declared_parameter():
    report = validate_ai_code(
        "def render(params):\n    return f'<p>{params[\"top_n\"]}</p>'",
        [parameter("top_n")],
    )

    assert report.is_blocked is False
    assert report.blocking_findings == []


def test_validator_blocks_code_that_ignores_a_declared_parameter():
    report = validate_ai_code(
        "def render(params):\n    return '<p>static</p>'",
        [parameter("top_n")],
    )

    assert report.is_blocked is True
    assert any(item.code == "unused_parameter" for item in report.blocking_findings)


def test_validator_warns_about_unbounded_loop():
    report = validate_ai_code(
        "def render(params):\n    while True:\n        pass",
        [],
    )

    assert any(item.code == "unbounded_loop" for item in report.warnings)


def test_validator_blocks_builtin_introspection_escape():
    report = validate_ai_code(
        "def render(params):\n    return getattr(__builtins__, 'open')('secret.txt').read()",
        [],
    )

    assert report.is_blocked is True
    assert any(item.code in {"forbidden_call", "dunder_access"} for item in report.blocking_findings)


def test_validator_blocks_globals_subscript_escape_and_file_io():
    report = validate_ai_code(
        "def render(params):\n"
        "    return globals()['__builtins__']['open']('secret.txt').read()\n",
        [],
    )

    assert report.is_blocked is True
    assert {item.code for item in report.blocking_findings} >= {
        "forbidden_call",
        "dunder_string",
        "dynamic_call",
    }

    io_report = validate_ai_code(
        "import pandas as pd\n\ndef render(params):\n    return pd.read_csv('x.csv')",
        [],
    )
    assert any(item.code == "forbidden_io" for item in io_report.blocking_findings)
