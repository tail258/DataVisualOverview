from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status

from .. import database
from ..renderer import render_project_code
from ..ai.client import (
    ModelConfigurationError,
    ModelServiceError,
    create_model_client,
)
from ..ai.schemas import ExplainRequest, ExplanationResponse
from ..ai.service import AiService
from ..ai.draft_registry import is_pending_draft
from ..schemas import (
    ProjectCreate,
    ProjectPatch,
    ProjectResponse,
    RenderRequest,
    RenderResponse,
)


router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("", response_model=list[ProjectResponse])
def get_projects() -> list[dict]:
    return database.list_projects()


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def post_project(payload: ProjectCreate) -> dict:
    if is_pending_draft(payload.code, payload.parameters):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该代码是待确认的 AI 草稿，请在 AI 审核界面确认后创建项目",
        )
    return database.create_project(payload)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: str) -> dict:
    project = database.get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    return project


@router.patch("/{project_id}", response_model=ProjectResponse)
def patch_project(project_id: str, payload: ProjectPatch) -> dict:
    project = database.update_project(project_id, payload)
    if project is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_project(project_id: str) -> Response:
    if not database.delete_project(project_id):
        raise HTTPException(status_code=404, detail="项目不存在")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/render", response_model=RenderResponse)
def render_project(project_id: str, payload: RenderRequest) -> RenderResponse:
    project = database.get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="项目不存在")

    definitions = {
        parameter["name"]: parameter for parameter in project["parameters"]
    }
    unknown_names = set(payload.parameters) - set(definitions)
    if unknown_names:
        names = "、".join(sorted(unknown_names))
        raise HTTPException(status_code=422, detail=f"包含未知参数：{names}")

    values = {
        name: float(definition["default_value"])
        for name, definition in definitions.items()
    }
    values.update(payload.parameters)
    for name, value in values.items():
        definition = definitions[name]
        if not definition["min_value"] <= value <= definition["max_value"]:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"参数“{definition['label']}”必须位于 "
                    f"{definition['min_value']} 到 {definition['max_value']} 之间"
                ),
            )

    return render_project_code(project["code"], values)


@router.post("/{project_id}/explain", response_model=ExplanationResponse)
async def explain_project(
    project_id: str,
    payload: ExplainRequest,
) -> ExplanationResponse:
    project = database.get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    context = database.read_ai_context(project_id)
    if context is None:
        raise HTTPException(status_code=404, detail="该项目没有 AI 分析上下文")
    try:
        service = AiService(create_model_client())
        return await service.explain(context, payload)
    except ModelConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ModelServiceError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except (KeyError, ValueError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
