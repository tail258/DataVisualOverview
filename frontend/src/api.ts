import type {
  Project,
  ProjectCreate,
  ProjectPatch,
  RenderResult,
} from "./types";

interface ErrorPayload {
  detail?: string | Array<{ msg?: string }>;
}

async function request<T>(
  path: string,
  options?: RequestInit,
): Promise<T> {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    let message = `请求失败（${response.status}）`;
    try {
      const payload = (await response.json()) as ErrorPayload;
      if (typeof payload.detail === "string") {
        message = payload.detail;
      } else if (Array.isArray(payload.detail)) {
        message = payload.detail
          .flatMap((item) => (item.msg ? [item.msg] : []))
          .join("；");
      }
    } catch {
      message = response.statusText || message;
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export function getProjects(): Promise<Project[]> {
  return request<Project[]>("/api/projects");
}

export function createProject(payload: ProjectCreate): Promise<Project> {
  return request<Project>("/api/projects", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function patchProject(
  projectId: string,
  payload: ProjectPatch,
): Promise<Project> {
  return request<Project>(`/api/projects/${projectId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteProject(projectId: string): Promise<void> {
  return request<void>(`/api/projects/${projectId}`, {
    method: "DELETE",
  });
}

export function renderProject(
  projectId: string,
  parameters: Record<string, number>,
  signal?: AbortSignal,
): Promise<RenderResult> {
  return request<RenderResult>(`/api/projects/${projectId}/render`, {
    method: "POST",
    body: JSON.stringify({ parameters }),
    signal,
  });
}
