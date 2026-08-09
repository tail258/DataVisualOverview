from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from .. import database
from ..ai.client import (
    ModelConfigurationError,
    ModelServiceError,
    create_model_client,
)
from ..ai.schemas import (
    AiBrief,
    AiProjectCreate,
    GenerateRequest,
    GeneratedDraftResponse,
    RecommendationResponse,
    SafetyReport,
    ValidateDraftRequest,
)
from ..ai.service import AiService
from ..ai.draft_registry import consume_draft, register_draft
from ..ai.validators import validate_ai_code
from ..schemas import ProjectCreate, ProjectResponse


router = APIRouter(prefix="/api/ai", tags=["ai"])


def get_ai_service() -> AiService:
    try:
        return AiService(create_model_client())
    except ModelConfigurationError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error


def _model_error(error: Exception) -> HTTPException:
    if isinstance(error, ModelConfigurationError):
        return HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error))
    if isinstance(error, ModelServiceError):
        return HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error))
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error))


@router.post("/recommendations", response_model=RecommendationResponse)
async def recommendations(
    payload: AiBrief,
    service: AiService = Depends(get_ai_service),
) -> RecommendationResponse:
    try:
        return await service.recommend(payload)
    except (ModelConfigurationError, ModelServiceError, ValueError) as error:
        raise _model_error(error) from error


@router.post("/generate", response_model=GeneratedDraftResponse)
async def generate(
    payload: GenerateRequest,
    service: AiService = Depends(get_ai_service),
) -> GeneratedDraftResponse:
    try:
        draft = await service.generate(payload)
        return draft.model_copy(
            update={"review_token": register_draft(draft.code, draft.parameters)}
        )
    except (ModelConfigurationError, ModelServiceError, ValueError) as error:
        raise _model_error(error) from error


@router.post("/validate", response_model=SafetyReport)
def validate_draft(payload: ValidateDraftRequest) -> SafetyReport:
    return validate_ai_code(payload.code, payload.parameters)


@router.post(
    "/projects",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ai_project(payload: AiProjectCreate) -> dict:
    report = validate_ai_code(payload.code, payload.parameters)
    if report.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "代码未通过安全审查，不能创建或运行项目",
                "report": report.model_dump(),
            },
        )
    if not consume_draft(payload.review_token):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="AI 草稿确认凭证已失效，请重新生成后审核确认",
        )

    project = database.create_project(
        ProjectCreate(
            title=payload.title,
            code=payload.code,
            parameters=payload.parameters,
        )
    )
    baseline_parameters = {
        parameter.name: parameter.default_value for parameter in payload.parameters
    }
    database.write_ai_context(
        project["id"],
        {
            "origin": "ai",
            "analysis_goal": payload.analysis_goal,
            "fields_description": payload.fields_description,
            "data_mode": payload.data_mode,
            "sample_rows": payload.sample_rows,
            "selected_option": payload.selected_option.model_dump(),
            "baseline_parameters": baseline_parameters,
            "prompt_version": payload.prompt_version,
            "model": payload.model,
            "safety_warnings": [warning.model_dump() for warning in report.warnings],
        },
    )
    created = database.get_project(project["id"])
    if created is None:
        raise HTTPException(status_code=500, detail="AI 项目创建后无法读取")
    return created
