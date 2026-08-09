import { useCallback, useEffect, useRef, useState } from "react";
import { renderProject } from "../api";
import { explainProject } from "../ai/api";
import type { ExplanationResponse } from "../ai/types";
import type { Project, RenderState } from "../types";
import { ProjectWorkspace } from "./ProjectWorkspace";

interface ProjectSessionProps {
  project: Project;
  projectNumber: string;
  isCodeOpen: boolean;
  onCodeToggle: () => void;
  onSidebarOpen: () => void;
}

const INITIAL_RENDER_STATE: RenderState = {
  status: "idle",
  html: null,
  error: null,
  duration_ms: 0,
};

function getDefaultValues(project: Project): Record<string, number> {
  return Object.fromEntries(
    project.parameters.map((parameter) => [
      parameter.name,
      parameter.default_value,
    ]),
  );
}

export function ProjectSession({
  project,
  projectNumber,
  isCodeOpen,
  onCodeToggle,
  onSidebarOpen,
}: ProjectSessionProps) {
  const [parameterValues, setParameterValues] = useState<
    Record<string, number>
  >(() => getDefaultValues(project));
  const [renderState, setRenderState] =
    useState<RenderState>(INITIAL_RENDER_STATE);
  const [retryCount, setRetryCount] = useState(0);
  const [explanation, setExplanation] = useState<ExplanationResponse | null>(null);
  const [explanationError, setExplanationError] = useState<string | null>(null);
  const [isExplaining, setIsExplaining] = useState(false);
  const renderAbortRef = useRef<AbortController | null>(null);
  const explanationAbortRef = useRef<AbortController | null>(null);
  const isFirstRenderRef = useRef(true);
  const baselineParametersRef = useRef(getDefaultValues(project));

  const runVisualization = useCallback(
    async (values: Record<string, number>, signal: AbortSignal) => {
      setRenderState((current) => ({
        ...current,
        status: "loading",
        error: null,
      }));
      try {
        const result = await renderProject(project.id, values, signal);
        setRenderState({
          ...result,
          status: result.error ? "error" : "success",
        });
      } catch (error) {
        if (signal.aborted) {
          return;
        }
        setRenderState((current) => ({
          ...current,
          status: "error",
          error: error instanceof Error ? error.message : "运行请求失败。",
        }));
      }
    },
    [project.id],
  );

  useEffect(() => {
    const controller = new AbortController();
    const delay = isFirstRenderRef.current ? 0 : 280;
    isFirstRenderRef.current = false;
    const timer = window.setTimeout(() => {
      renderAbortRef.current?.abort();
      renderAbortRef.current = controller;
      void runVisualization(parameterValues, controller.signal);
    }, delay);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [parameterValues, retryCount, runVisualization]);

  useEffect(
    () => () => {
      renderAbortRef.current?.abort();
      explanationAbortRef.current?.abort();
    },
    [],
  );

  const requestExplanation = useCallback(async () => {
    if (!project.is_ai_generated) return;
    explanationAbortRef.current?.abort();
    const controller = new AbortController();
    explanationAbortRef.current = controller;
    setIsExplaining(true);
    setExplanationError(null);
    try {
      const result = await explainProject(
        project.id,
        baselineParametersRef.current,
        parameterValues,
        controller.signal,
      );
      if (!controller.signal.aborted) setExplanation(result);
    } catch (error) {
      if (!controller.signal.aborted) {
        setExplanationError(error instanceof Error ? error.message : "无法生成 AI 解读。");
      }
    } finally {
      if (!controller.signal.aborted) setIsExplaining(false);
    }
  }, [parameterValues, project.id, project.is_ai_generated]);

  return (
    <ProjectWorkspace
      project={project}
      projectNumber={projectNumber}
      parameterValues={parameterValues}
      renderState={renderState}
      isCodeOpen={isCodeOpen}
      onParameterChange={(name, value) =>
        setParameterValues((current) => ({ ...current, [name]: value }))
      }
      onCodeToggle={onCodeToggle}
      onSidebarOpen={onSidebarOpen}
      onRetry={() => setRetryCount((current) => current + 1)}
      isAiGenerated={project.is_ai_generated}
      explanation={explanation}
      explanationError={explanationError}
      isExplaining={isExplaining}
      onExplain={() => void requestExplanation()}
      onExplanationClose={() => {
        explanationAbortRef.current?.abort();
        setExplanation(null);
        setExplanationError(null);
        setIsExplaining(false);
      }}
    />
  );
}
