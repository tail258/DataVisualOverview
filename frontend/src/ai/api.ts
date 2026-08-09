import type { Project } from "../types";
import type {
  AiBrief,
  AiProjectCreate,
  ExplanationResponse,
  GeneratedDraft,
  RecommendationResponse,
  SafetyReport,
} from "./types";

interface ErrorPayload {
  detail?: string | { message?: string } | Array<{ msg?: string }>;
}

async function request<T>(
  path: string,
  options?: RequestInit,
): Promise<T> {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...options?.headers },
  });
  if (!response.ok) {
    let message = `请求失败（${response.status}）`;
    try {
      const payload = (await response.json()) as ErrorPayload;
      if (typeof payload.detail === "string") {
        message = payload.detail;
      } else if (Array.isArray(payload.detail)) {
        message = payload.detail.map((item) => item.msg).filter(Boolean).join("；");
      } else if (payload.detail?.message) {
        message = payload.detail.message;
      }
    } catch {
      message = response.statusText || message;
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export function recommendCharts(
  payload: AiBrief,
  signal?: AbortSignal,
): Promise<RecommendationResponse> {
  return request("/api/ai/recommendations", {
    method: "POST",
    body: JSON.stringify(payload),
    signal,
  });
}

export function generateDraft(
  payload: AiBrief & { selected_option_id: string },
  signal?: AbortSignal,
): Promise<GeneratedDraft> {
  return request("/api/ai/generate", {
    method: "POST",
    body: JSON.stringify(payload),
    signal,
  });
}

export function validateDraft(
  code: string,
  parameters: GeneratedDraft["parameters"],
  signal?: AbortSignal,
): Promise<SafetyReport> {
  return request("/api/ai/validate", {
    method: "POST",
    body: JSON.stringify({ code, parameters }),
    signal,
  });
}

export function createAiProject(payload: AiProjectCreate): Promise<Project> {
  return request("/api/ai/projects", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function explainProject(
  projectId: string,
  baselineParameters: Record<string, number>,
  currentParameters: Record<string, number>,
  signal?: AbortSignal,
): Promise<ExplanationResponse> {
  return request(`/api/projects/${projectId}/explain`, {
    method: "POST",
    body: JSON.stringify({
      baseline_parameters: baselineParameters,
      current_parameters: currentParameters,
    }),
    signal,
  });
}
