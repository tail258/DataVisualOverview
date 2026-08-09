from __future__ import annotations

import keyword
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ParameterDefinition(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=1, max_length=80)
    min_value: float
    max_value: float
    step: float = Field(gt=0)
    default_value: float

    @model_validator(mode="after")
    def validate_definition(self) -> "ParameterDefinition":
        if not self.name.isidentifier() or keyword.iskeyword(self.name):
            raise ValueError("参数变量名必须是合法且非关键字的 Python 标识符")
        if self.max_value <= self.min_value:
            raise ValueError("参数最大值必须大于最小值")
        if not self.min_value <= self.default_value <= self.max_value:
            raise ValueError("参数初始值必须位于最小值和最大值之间")
        return self


class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    code: str = Field(min_length=1, max_length=500_000)
    parameters: list[ParameterDefinition] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def validate_parameter_names(self) -> "ProjectCreate":
        names = [parameter.name for parameter in self.parameters]
        if len(names) != len(set(names)):
            raise ValueError("同一项目内的参数变量名不能重复")
        return self


class ProjectPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    is_pinned: bool | None = None

    @model_validator(mode="after")
    def validate_change(self) -> "ProjectPatch":
        if self.title is None and self.is_pinned is None:
            raise ValueError("至少需要修改一个字段")
        return self


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    code: str
    parameters: list[ParameterDefinition]
    is_pinned: bool
    created_at: datetime
    updated_at: datetime
    is_ai_generated: bool


class RenderRequest(BaseModel):
    parameters: dict[str, float]


class RenderResponse(BaseModel):
    html: str | None = None
    error: str | None = None
    duration_ms: int = Field(ge=0)
