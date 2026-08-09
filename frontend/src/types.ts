export interface ParameterDefinition {
  name: string;
  label: string;
  min_value: number;
  max_value: number;
  step: number;
  default_value: number;
}

export interface Project {
  id: string;
  title: string;
  code: string;
  parameters: ParameterDefinition[];
  is_pinned: boolean;
  created_at: string;
  updated_at: string;
  is_ai_generated: boolean;
}

export interface ProjectCreate {
  title: string;
  code: string;
  parameters: ParameterDefinition[];
}

export interface ProjectPatch {
  title?: string;
  is_pinned?: boolean;
}

export interface RenderResult {
  html: string | null;
  error: string | null;
  duration_ms: number;
}

export type RenderStatus = "idle" | "loading" | "success" | "error";

export interface RenderState extends RenderResult {
  status: RenderStatus;
}
