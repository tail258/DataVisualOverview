import type { ParameterDefinition, Project } from "../types";

export type SampleDataFormat = "csv" | "json";

export interface AiBrief {
  fields_description: string;
  analysis_goal: string;
  sample_data?: {
    format: SampleDataFormat;
    content: string;
  };
  preferences?: Record<string, string>;
}

export interface ChartOption {
  id: string;
  title: string;
  chart_type: string;
  library: "matplotlib" | "plotly" | "altair" | "bokeh" | "folium";
  why: string;
  encodings: Record<string, string>;
  adjustable_parameters: string[];
  tradeoff: string;
  is_recommended: boolean;
}

export interface RecommendationResponse {
  analysis_summary: string;
  data_observations: string[];
  options: ChartOption[];
}

export interface SafetyFinding {
  code: string;
  message: string;
}

export interface SafetyReport {
  blocking_findings: SafetyFinding[];
  warnings: SafetyFinding[];
  is_blocked: boolean;
}

export interface GeneratedDraft {
  title: string;
  selected_option_id: string;
  data_mode: "provided_sample" | "synthetic_demo";
  synthetic_rows: Array<Record<string, unknown>>;
  data_rows: Array<Record<string, unknown>>;
  code: string;
  parameters: ParameterDefinition[];
  review: {
    summary: string;
    assumptions: string[];
    warnings: string[];
  };
  safety_report: SafetyReport;
  review_token: string;
  model_name: string;
}

export interface AiProjectCreate {
  title: string;
  code: string;
  parameters: ParameterDefinition[];
  analysis_goal: string;
  fields_description: string;
  data_mode: GeneratedDraft["data_mode"];
  sample_rows: Array<Record<string, unknown>>;
  selected_option: ChartOption;
  prompt_version: string;
  model: string;
  safety_warnings: SafetyFinding[];
  review_token: string;
}

export interface ExplanationResponse {
  headline: string;
  changes: Array<{
    parameter: string;
    from: number;
    to: number;
    effect: string;
  }>;
  interpretation: string[];
  next_actions: string[];
  caveat: string;
}

export type AiProject = Project;
