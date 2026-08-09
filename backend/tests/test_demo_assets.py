import json
from pathlib import Path
import subprocess

import pytest

from app.renderer import render_project_code


ROOT = Path(__file__).resolve().parents[2]
DEMO_ROOT = ROOT / "demo"


@pytest.mark.parametrize(
    ("demo_name", "expected_text"),
    [
        ("sales-trend", "\\u9500\\u552e\\u8d8b\\u52bf"),
        ("urban-night-pulse", "\\u865a\\u6784\\u5408\\u6210\\u6570\\u636e"),
        ("coastal-ecology", "\\u865a\\u6784\\u5408\\u6210\\u6570\\u636e"),
    ],
)
def test_demo_assets_render_offline(demo_name: str, expected_text: str):
    directory = DEMO_ROOT / demo_name
    code = (directory / "code.py").read_text(encoding="utf-8")
    parameters = json.loads((directory / "parameters.json").read_text(encoding="utf-8"))
    defaults = {item["name"]: item["default_value"] for item in parameters}

    rendered = render_project_code(code, defaults)

    assert rendered.error is None
    assert rendered.html is not None
    assert "plotly" in rendered.html.lower()
    assert expected_text in rendered.html


def test_prepare_script_registers_all_demo_directories():
    script = (DEMO_ROOT / "prepare-demo.ps1").read_text(encoding="utf-8")

    assert '"sales-trend"' in script
    assert '"urban-night-pulse"' in script
    assert '"coastal-ecology"' in script


def test_prepare_script_has_valid_powershell_syntax():
    script_path = DEMO_ROOT / "prepare-demo.ps1"
    command = (
        "$errors = $null; "
        f"[System.Management.Automation.Language.Parser]::ParseFile('{script_path}', "
        "[ref]$null, [ref]$errors) | Out-Null; "
        "if ($errors.Count -gt 0) { $errors | ForEach-Object { Write-Error $_ }; exit 1 }"
    )

    completed = subprocess.run(
        ["powershell", "-NoProfile", "-Command", command],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
