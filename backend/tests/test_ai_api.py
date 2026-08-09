from __future__ import annotations

from app.ai.schemas import (
    GeneratedDraftResponse,
    RecommendationResponse,
)
from app.routers.ai import get_ai_service


class FakeAiService:
    async def recommend(self, _payload):
        return RecommendationResponse.model_validate(
            {
                "analysis_summary": "比较销售趋势",
                "data_observations": ["date 是时间字段"],
                "options": [
                    {
                        "id": "line",
                        "title": "趋势折线图",
                        "chart_type": "折线图",
                        "library": "plotly",
                        "why": "比较趋势",
                        "encodings": {"x": "date", "y": "sales"},
                        "adjustable_parameters": ["top_n"],
                        "tradeoff": "类别多时较拥挤",
                        "is_recommended": True,
                    },
                    {
                        "id": "scatter",
                        "title": "销售利润散点图",
                        "chart_type": "散点图",
                        "library": "plotly",
                        "why": "比较关系",
                        "encodings": {"x": "sales", "y": "profit"},
                        "adjustable_parameters": ["point_size"],
                        "tradeoff": "不展示时间顺序",
                        "is_recommended": False,
                    },
                ],
            }
        )

    async def generate(self, _payload):
        return GeneratedDraftResponse.model_validate(
            {
                "title": "销售趋势",
                "selected_option_id": "line",
                "data_mode": "provided_sample",
                "synthetic_rows": [],
                "code": "DATA_ROWS = []\n\ndef render(params):\n    return f'<p>{params[\"top_n\"]}</p>'",
                "parameters": [
                    {
                        "name": "top_n",
                        "label": "显示类别数",
                        "min_value": 1,
                        "max_value": 10,
                        "step": 1,
                        "default_value": 5,
                    }
                ],
                "review": {"summary": "趋势图", "assumptions": [], "warnings": []},
                "safety_report": {"blocking_findings": [], "warnings": []},
            }
        )

    async def explain(self, _context, _payload):
        return {
            "headline": "增加显示类别数后，图表覆盖更多类别。",
            "changes": [
                {
                    "parameter": "top_n",
                    "from": 5,
                    "to": 8,
                    "effect": "更多类别被显示。",
                }
            ],
            "interpretation": ["比较范围扩大。"],
            "next_actions": ["检查低排名类别是否影响结论。"],
            "caveat": "结果基于有限样例。",
        }


def brief_payload() -> dict:
    return {
        "fields_description": "date 为日期，sales 为销售额",
        "analysis_goal": "比较销售趋势",
        "sample_data": {
            "format": "json",
            "content": '[{"date": "2026-01", "sales": 10}]',
        },
    }


def test_recommendations_return_options_without_creating_project(client):
    from app.main import app

    app.dependency_overrides[get_ai_service] = lambda: FakeAiService()
    try:
        response = client.post("/api/ai/recommendations", json=brief_payload())
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert len(response.json()["options"]) == 2
    assert client.get("/api/projects").json() == []


def test_generate_returns_draft_without_creating_project(client):
    from app.main import app

    app.dependency_overrides[get_ai_service] = lambda: FakeAiService()
    payload = {**brief_payload(), "selected_option_id": "line"}
    try:
        response = client.post("/api/ai/generate", json=payload)
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert "render(params)" in response.json()["code"]
    assert len(response.json()["review_token"]) >= 20
    assert client.get("/api/projects").json() == []


def test_validate_blocks_code_without_executing_it(client):
    response = client.post(
        "/api/ai/validate",
        json={
            "code": "import os\n\ndef render(params):\n    return '<p>unsafe</p>'",
            "parameters": [],
        },
    )

    assert response.status_code == 200
    assert response.json()["is_blocked"] is True


def test_recommendations_report_missing_model_configuration_without_leaking_a_key(client, monkeypatch):
    monkeypatch.delenv("AI_API_KEY", raising=False)
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)

    response = client.post("/api/ai/recommendations", json=brief_payload())

    assert response.status_code == 503
    assert "AI_API_KEY" in response.json()["detail"]
    assert "fallback-key" not in response.text


def ai_project_payload() -> dict:
    return {
        "title": "AI 销售趋势",
        "code": "def render(params):\n    return f'<p>{params[\"top_n\"]}</p>'",
        "parameters": [
            {
                "name": "top_n",
                "label": "显示类别数",
                "min_value": 1,
                "max_value": 10,
                "step": 1,
                "default_value": 5,
            }
        ],
        "analysis_goal": "比较销售趋势",
        "fields_description": "date 为日期，sales 为销售额",
        "data_mode": "provided_sample",
        "sample_rows": [{"date": "2026-01", "sales": 10}],
        "selected_option": {
            "id": "line",
            "title": "趋势折线图",
            "chart_type": "折线图",
            "library": "plotly",
            "why": "比较趋势",
            "encodings": {"x": "date", "y": "sales"},
            "adjustable_parameters": ["top_n"],
            "tradeoff": "类别多时较拥挤",
            "is_recommended": True,
        },
        "prompt_version": "ai-viz-v1",
        "model": "chart-model",
    }


def test_confirmed_ai_project_writes_context_and_only_then_creates_project(client):
    from app.main import app

    app.dependency_overrides[get_ai_service] = lambda: FakeAiService()
    try:
        draft = client.post(
            "/api/ai/generate", json={**brief_payload(), "selected_option_id": "line"}
        ).json()
    finally:
        app.dependency_overrides.clear()
    payload = ai_project_payload()
    payload.update(
        code=draft["code"],
        parameters=draft["parameters"],
        review_token=draft["review_token"],
    )
    created = client.post("/api/ai/projects", json=payload)

    assert created.status_code == 201
    project = created.json()
    assert project["is_ai_generated"] is True

    from pathlib import Path
    import os

    project_directory = Path(os.environ["PROJECTS_PATH"]) / project["id"]
    assert (project_directory / "ai_context.json").is_file()
    replay = client.post("/api/ai/projects", json=payload)
    assert replay.status_code == 409


def test_pending_ai_draft_cannot_bypass_review_via_manual_create_endpoint(client):
    from app.main import app

    app.dependency_overrides[get_ai_service] = lambda: FakeAiService()
    try:
        draft = client.post(
            "/api/ai/generate", json={**brief_payload(), "selected_option_id": "line"}
        ).json()
    finally:
        app.dependency_overrides.clear()

    response = client.post(
        "/api/projects",
        json={
            "title": "未确认草稿",
            "code": draft["code"],
            "parameters": draft["parameters"],
        },
    )

    assert response.status_code == 409
    assert client.get("/api/projects").json() == []


def test_manual_project_cannot_request_ai_explanation(client):
    project = client.post(
        "/api/projects",
        json={
            "title": "手工项目",
            "code": "def render(params): return '<p>ok</p>'",
            "parameters": [
                {
                    "name": "count",
                    "label": "数量",
                    "min_value": 1,
                    "max_value": 10,
                    "step": 1,
                    "default_value": 5,
                }
            ],
        },
    ).json()

    response = client.post(
        f"/api/projects/{project['id']}/explain",
        json={
            "baseline_parameters": {"count": 5},
            "current_parameters": {"count": 8},
        },
    )

    assert response.status_code == 404
