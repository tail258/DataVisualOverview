from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from ..schemas import ParameterDefinition


class SafetyFinding(BaseModel):
    code: str
    message: str


class SafetyReport(BaseModel):
    blocking_findings: list[SafetyFinding] = Field(default_factory=list)
    warnings: list[SafetyFinding] = Field(default_factory=list)

    @computed_field
    @property
    def is_blocked(self) -> bool:
        return bool(self.blocking_findings)


class SampleDataInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Literal["csv", "json"]
    content: str = Field(min_length=1, max_length=64 * 1024)


class AiBrief(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fields_description: str = Field(min_length=1, max_length=4_000)
    analysis_goal: str = Field(min_length=1, max_length=2_000)
    sample_data: SampleDataInput | None = None
    preferences: dict[str, str] = Field(default_factory=dict)


class ChartOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=120)
    chart_type: str = Field(min_length=1, max_length=80)
    library: Literal["matplotlib", "plotly", "altair", "bokeh", "folium"]
    why: str = Field(min_length=1, max_length=600)
    encodings: dict[str, str] = Field(default_factory=dict)
    adjustable_parameters: list[str] = Field(default_factory=list, max_length=6)
    tradeoff: str = Field(min_length=1, max_length=400)
    is_recommended: bool


class RecommendationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analysis_summary: str = Field(min_length=1, max_length=1_000)
    data_observations: list[str] = Field(default_factory=list, max_length=12)
    options: list[ChartOption] = Field(min_length=2, max_length=4)

    @model_validator(mode="after")
    def validate_options(self) -> "RecommendationResponse":
        option_ids = [option.id for option in self.options]
        if len(option_ids) != len(set(option_ids)):
            raise ValueError("图表方案 id 不能重复")
        if sum(option.is_recommended for option in self.options) != 1:
            raise ValueError("图表方案必须且只能有一个首选推荐")
        return self


class GenerateRequest(AiBrief):
    selected_option_id: str = Field(min_length=1, max_length=80)


class DraftReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1, max_length=1_000)
    assumptions: list[str] = Field(default_factory=list, max_length=12)
    warnings: list[str] = Field(default_factory=list, max_length=12)


class GeneratedDraftResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=120)
    selected_option_id: str = Field(min_length=1, max_length=80)
    data_mode: Literal["provided_sample", "synthetic_demo"]
    synthetic_rows: list[dict[str, Any]] = Field(default_factory=list, max_length=50)
    data_rows: list[dict[str, Any]] = Field(default_factory=list, max_length=50)
    code: str = Field(min_length=1, max_length=500_000)
    parameters: list[ParameterDefinition] = Field(min_length=1, max_length=6)
    review: DraftReview
    safety_report: SafetyReport = Field(default_factory=SafetyReport)
    review_token: str = ""
    model_name: str = "configured-model"

    @model_validator(mode="after")
    def validate_data_mode(self) -> "GeneratedDraftResponse":
        if self.data_mode == "provided_sample" and self.synthetic_rows:
            raise ValueError("真实样例模式不能包含合成数据")
        if self.data_mode == "synthetic_demo" and not self.synthetic_rows:
            raise ValueError("合成演示模式必须包含合成数据")
        return self


class ValidateDraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=500_000)
    parameters: list[ParameterDefinition] = Field(max_length=6)


class AiProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=120)
    code: str = Field(min_length=1, max_length=500_000)
    parameters: list[ParameterDefinition] = Field(min_length=1, max_length=6)
    analysis_goal: str = Field(min_length=1, max_length=2_000)
    fields_description: str = Field(min_length=1, max_length=4_000)
    data_mode: Literal["provided_sample", "synthetic_demo"]
    sample_rows: list[dict[str, Any]] = Field(min_length=1, max_length=50)
    selected_option: ChartOption
    prompt_version: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=120)
    safety_warnings: list[SafetyFinding] = Field(default_factory=list, max_length=24)
    review_token: str = Field(min_length=20, max_length=200)

    @model_validator(mode="after")
    def validate_parameter_names(self) -> "AiProjectCreate":
        names = [parameter.name for parameter in self.parameters]
        if len(names) != len(set(names)):
            raise ValueError("同一项目内的参数变量名不能重复")
        return self


class ExplainRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    baseline_parameters: dict[str, float]
    current_parameters: dict[str, float]


class ExplanationChange(BaseModel):
    parameter: str
    from_value: float = Field(alias="from")
    to_value: float = Field(alias="to")
    effect: str = Field(min_length=1, max_length=600)


class ExplanationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    headline: str = Field(min_length=1, max_length=600)
    changes: list[ExplanationChange] = Field(default_factory=list, max_length=12)
    interpretation: list[str] = Field(default_factory=list, max_length=12)
    next_actions: list[str] = Field(default_factory=list, max_length=3)
    caveat: str = Field(min_length=1, max_length=800)
