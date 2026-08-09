import json
from pathlib import Path

from app.renderer import render_project_code


ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "demo" / "sales-trend"


def test_sales_trend_demo_assets_render_offline():
    code = (DEMO / "code.py").read_text(encoding="utf-8")
    parameters = json.loads((DEMO / "parameters.json").read_text(encoding="utf-8"))
    defaults = {item["name"]: item["default_value"] for item in parameters}

    rendered = render_project_code(code, defaults)

    assert "plotly" in rendered.html.lower()
    assert "\\u9500\\u552e\\u8d8b\\u52bf" in rendered.html
