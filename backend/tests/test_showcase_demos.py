from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pandas as pd

from app.renderer import render_project_code


ROOT = Path(__file__).resolve().parents[2]
GENERATOR_PATH = ROOT / "scripts" / "generate_showcase_data.py"

CITY_COLUMNS = [
    "timestamp",
    "district",
    "footfall",
    "spending",
    "transit",
    "rainfall",
    "event_heat",
]

OCEAN_COLUMNS = [
    "month",
    "station",
    "latitude",
    "longitude",
    "depth_m",
    "temperature_c",
    "salinity_psu",
    "dissolved_oxygen_mg_l",
    "chlorophyll_ug_l",
    "turbidity_ntu",
    "ph",
    "biodiversity_index",
    "microplastic_items_m3",
    "current_speed_m_s",
    "current_direction_deg",
]


def load_generator():
    spec = importlib.util.spec_from_file_location("showcase_generator", GENERATOR_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_demo(demo_name: str) -> tuple[str, dict[str, float]]:
    directory = ROOT / "demo" / demo_name
    code = (directory / "code.py").read_text(encoding="utf-8")
    parameters = json.loads((directory / "parameters.json").read_text(encoding="utf-8"))
    defaults = {item["name"]: item["default_value"] for item in parameters}
    return code, defaults


def test_generated_showcase_data_is_deterministic(tmp_path: Path):
    generator = load_generator()
    first = tmp_path / "first"
    second = tmp_path / "second"

    generator.generate_all(first)
    generator.generate_all(second)

    for demo_name in ("urban-night-pulse", "coastal-ecology"):
        for file_name in ("data.csv", "metadata.json", "code.py", "parameters.json"):
            assert (first / demo_name / file_name).read_bytes() == (
                second / demo_name / file_name
            ).read_bytes()


def test_generated_city_data_contract(tmp_path: Path):
    generator = load_generator()
    generator.generate_all(tmp_path)

    path = tmp_path / "urban-night-pulse"
    frame = pd.read_csv(path / "data.csv")
    metadata = json.loads((path / "metadata.json").read_text(encoding="utf-8"))

    assert frame.shape == (1008, 7)
    assert frame.columns.tolist() == CITY_COLUMNS
    assert frame["district"].nunique() == 6
    assert frame["timestamp"].nunique() == 168
    assert not frame.duplicated(["timestamp", "district"]).any()
    assert not frame.isna().any().any()
    assert frame["footfall"].between(0, 20_000).all()
    assert frame["spending"].between(0, 5_000_000).all()
    assert frame["transit"].between(0, 20_000).all()
    assert frame["rainfall"].between(0, 100).all()
    assert frame["event_heat"].between(0, 100).all()
    assert metadata["synthetic"] is True
    assert metadata["row_count"] == 1008


def test_generated_ocean_data_contract(tmp_path: Path):
    generator = load_generator()
    generator.generate_all(tmp_path)

    path = tmp_path / "coastal-ecology"
    frame = pd.read_csv(path / "data.csv")
    metadata = json.loads((path / "metadata.json").read_text(encoding="utf-8"))

    assert frame.shape == (1152, 15)
    assert frame.columns.tolist() == OCEAN_COLUMNS
    assert frame["month"].nunique() == 12
    assert frame["station"].nunique() == 12
    assert frame["depth_m"].nunique() == 8
    assert not frame.duplicated(["month", "station", "depth_m"]).any()
    assert not frame.isna().any().any()
    assert frame["latitude"].between(-90, 90).all()
    assert frame["longitude"].between(-180, 180).all()
    assert frame["temperature_c"].between(0, 35).all()
    assert frame["salinity_psu"].between(20, 40).all()
    assert frame["dissolved_oxygen_mg_l"].between(0, 15).all()
    assert frame["chlorophyll_ug_l"].between(0, 30).all()
    assert frame["turbidity_ntu"].between(0, 100).all()
    assert frame["ph"].between(7, 9).all()
    assert frame["biodiversity_index"].between(0, 1).all()
    assert frame["microplastic_items_m3"].between(0, 500).all()
    assert frame["current_speed_m_s"].between(0, 3).all()
    assert frame["current_direction_deg"].between(0, 360).all()
    assert metadata["synthetic"] is True
    assert metadata["row_count"] == 1152
    assert metadata["events"] == ["spring_algal_bloom", "summer_hypoxia", "storm_runoff"]


def test_urban_template_renders_and_responds_to_parameters():
    code, defaults = load_demo("urban-night-pulse")

    first = render_project_code(code, defaults)
    changed = render_project_code(
        code,
        {"time_index": 150, "district_count": 3},
    )

    assert first.error is None
    assert first.html is not None
    assert "plotly" in first.html.lower()
    assert "\\u865a\\u6784\\u5408\\u6210\\u6570\\u636e" in first.html
    assert changed.error is None
    assert changed.html is not None
    assert first.html != changed.html


def test_coastal_template_renders_and_responds_to_parameters():
    code, defaults = load_demo("coastal-ecology")

    first = render_project_code(code, defaults)
    changed = render_project_code(
        code,
        {
            "month_index": 8,
            "max_depth": 50,
            "risk_threshold": 45,
            "current_scale": 1.5,
        },
    )

    assert first.error is None
    assert first.html is not None
    assert "plotly" in first.html.lower()
    assert "\\u865a\\u6784\\u5408\\u6210\\u6570\\u636e" in first.html
    assert "\\u9ad8\\u98ce\\u9669\\u89c2\\u6d4b\\u70b9 0" not in first.html
    assert changed.error is None
    assert changed.html is not None
    assert first.html != changed.html
