from __future__ import annotations

import json
from typing import Any

from .client import JsonModelClient
from .prompts import (
    build_explanation_prompt,
    build_generation_prompt,
    build_recommendation_prompt,
)
from .sample_data import parse_sample_data
from .schemas import (
    AiBrief,
    GenerateRequest,
    ExplainRequest,
    ExplanationResponse,
    GeneratedDraftResponse,
    RecommendationResponse,
)
from .validators import validate_ai_code


def _sample_rows(brief: AiBrief) -> list[dict[str, Any]] | None:
    if brief.sample_data is None:
        return None
    return parse_sample_data(brief.sample_data.format, brief.sample_data.content)


def _model_payload(brief: AiBrief, sample_rows: list[dict[str, Any]] | None) -> dict[str, Any]:
    return {
        "fields_description": brief.fields_description,
        "analysis_goal": brief.analysis_goal,
        "preferences": brief.preferences,
        "sample_rows": sample_rows,
        "sample_rows_are_untrusted_data": True,
    }


def assemble_data_rows(code: str, rows: list[dict[str, Any]]) -> str:
    serialized_rows = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    preamble = f"import json as _ai_json\nDATA_ROWS = _ai_json.loads({serialized_rows!r})\n\n"
    return f"{preamble}{code.strip()}\n"


class AiService:
    def __init__(self, client: JsonModelClient) -> None:
        self._client = client
        self._model_name = getattr(client, "model_name", "configured-model")

    async def recommend(self, brief: AiBrief) -> RecommendationResponse:
        rows = _sample_rows(brief)
        response = await self._client.complete_json(
            system_prompt=build_recommendation_prompt(),
            user_payload=_model_payload(brief, rows),
        )
        return RecommendationResponse.model_validate(response)

    async def generate(self, payload: GenerateRequest) -> GeneratedDraftResponse:
        provided_rows = _sample_rows(payload)
        response = await self._client.complete_json(
            system_prompt=build_generation_prompt(),
            user_payload={
                **_model_payload(payload, provided_rows),
                "selected_option_id": payload.selected_option_id,
            },
        )
        draft = GeneratedDraftResponse.model_validate(response)
        if draft.selected_option_id != payload.selected_option_id:
            raise ValueError("模型返回的图表方案与用户选择不一致")
        if provided_rows is not None and draft.data_mode != "provided_sample":
            raise ValueError("提供样例数据时必须使用真实样例模式")
        if provided_rows is None and draft.data_mode != "synthetic_demo":
            raise ValueError("未提供样例数据时必须使用合成演示模式")

        rows = provided_rows if provided_rows is not None else draft.synthetic_rows
        draft.data_rows = rows
        draft.code = assemble_data_rows(draft.code, rows)
        draft.safety_report = validate_ai_code(draft.code, draft.parameters)
        draft.model_name = self._model_name
        return draft

    async def explain(
        self,
        context: dict[str, Any],
        payload: ExplainRequest,
    ) -> ExplanationResponse:
        response = await self._client.complete_json(
            system_prompt=build_explanation_prompt(),
            user_payload={
                "analysis_goal": context["analysis_goal"],
                "fields_description": context["fields_description"],
                "selected_option": context["selected_option"],
                "data_mode": context["data_mode"],
                "sample_rows": context["sample_rows"],
                "baseline_parameters": payload.baseline_parameters,
                "current_parameters": payload.current_parameters,
            },
        )
        return ExplanationResponse.model_validate(response)
