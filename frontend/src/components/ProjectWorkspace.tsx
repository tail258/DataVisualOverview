import {
  ArrowClockwise,
  Code,
  SidebarSimple,
  Sparkle,
  SpinnerGap,
  WarningCircle,
} from "@phosphor-icons/react";
import { lazy, Suspense } from "react";
import type { Project, RenderState } from "../types";
import { ParameterControl } from "./ParameterControl";
import { AiExplanationPanel } from "./ai/AiExplanationPanel";
import type { ExplanationResponse } from "../ai/types";

const CodePanel = lazy(() => import("./CodePanel"));

interface ProjectWorkspaceProps {
  project: Project;
  projectNumber: string;
  parameterValues: Record<string, number>;
  renderState: RenderState;
  isCodeOpen: boolean;
  onParameterChange: (name: string, value: number) => void;
  onCodeToggle: () => void;
  onSidebarOpen: () => void;
  onRetry: () => void;
  isAiGenerated: boolean;
  explanation: ExplanationResponse | null;
  explanationError: string | null;
  isExplaining: boolean;
  onExplain: () => void;
  onExplanationClose: () => void;
}

export function ProjectWorkspace({
  project,
  projectNumber,
  parameterValues,
  renderState,
  isCodeOpen,
  onParameterChange,
  onCodeToggle,
  onSidebarOpen,
  onRetry,
  isAiGenerated,
  explanation,
  explanationError,
  isExplaining,
  onExplain,
  onExplanationClose,
}: ProjectWorkspaceProps) {
  return (
    <main className="workspace">
      <section className="workspace__main">
        <header className="workspace-header">
          <button
            className="icon-button workspace-header__menu"
            type="button"
            onClick={onSidebarOpen}
            aria-label="打开项目栏"
            title="打开项目栏"
          >
            <SidebarSimple size={20} />
          </button>
          <div className="workspace-header__title">
            <p className="workspace-project-number">PROJECT / {projectNumber}</p>
            <h1>{project.title}</h1>
          </div>
          <div className="workspace-header__actions">
            <span
              className={[
                "run-status",
                renderState.status === "error" ? "run-status--error" : "",
              ]
                .filter(Boolean)
                .join(" ")}
              aria-live="polite"
            >
              {renderState.status === "loading" ? (
                <>
                  <SpinnerGap className="spin" size={14} />
                  运行中
                </>
              ) : renderState.status === "error" ? (
                <>
                  <WarningCircle size={14} />
                  运行失败
                </>
              ) : (
                <>
                  <span className="run-status__dot" aria-hidden="true" />
                  {renderState.duration_ms
                    ? `${renderState.duration_ms} ms`
                    : "等待运行"}
                </>
              )}
            </span>
            <button
              className={[
                "button",
                isCodeOpen ? "button--active" : "button--secondary",
              ].join(" ")}
              type="button"
              onClick={onCodeToggle}
              aria-label="代码"
              aria-expanded={isCodeOpen}
            >
              <Code size={17} />
              <span>代码</span>
            </button>
          </div>
        </header>

        <section className="parameters-section" aria-labelledby="parameters-title">
          <div className="parameters-section__heading">
            <div>
              <h2 id="parameters-title" aria-label={`参数，${project.parameters.length} 项`}>
                PARAMETERS <span aria-hidden="true">/ {String(project.parameters.length).padStart(2, "0")}</span>
              </h2>
              <p>拖动滑块或直接输入数值</p>
            </div>
          </div>
          <div className="parameters-grid">
            {project.parameters.map((definition) => (
              <ParameterControl
                key={definition.name}
                definition={definition}
                value={
                  parameterValues[definition.name] ?? definition.default_value
                }
                disabled={false}
                onChange={(value) => onParameterChange(definition.name, value)}
              />
            ))}
          </div>
        </section>

        <section className="result-section" aria-labelledby="result-title">
          <header className="result-section__header">
            <div>
              <h2 id="result-title" aria-label="可视化结果">
                RESULT <span aria-hidden="true">/ LIVE</span>
              </h2>
              <p>Python 代码在独立进程中重新运行</p>
            </div>
            <div className="result-section__actions">
              {isAiGenerated && <button className="button button--secondary button--small" type="button" onClick={onExplain} disabled={isExplaining}><Sparkle size={16} weight="fill" /> AI 解读</button>}
              <button
                className="icon-button"
                type="button"
                onClick={onRetry}
                aria-label="重新运行"
                title="重新运行"
                disabled={renderState.status === "loading"}
              >
                <ArrowClockwise size={18} />
              </button>
            </div>
          </header>
          <div
            className={[
              "result-canvas",
              renderState.status === "loading" ? "result-canvas--loading" : "",
            ]
              .filter(Boolean)
              .join(" ")}
          >
            {renderState.html && (
              <iframe
                className="result-frame"
                title={`${project.title}可视化结果`}
                srcDoc={renderState.html}
                sandbox="allow-scripts"
              />
            )}
            {!renderState.html && renderState.status === "loading" && (
              <div className="result-placeholder" aria-live="polite">
                <div className="result-placeholder__line" />
                <div className="result-placeholder__chart" />
                <p>正在生成可视化结果</p>
              </div>
            )}
            {renderState.status === "error" && (
              <div className="render-error" role="alert">
                <WarningCircle size={24} weight="duotone" />
                <div>
                  <h3>代码运行失败</h3>
                  <p>参数没有被重置，可以修改后重新运行。</p>
                  <pre>{renderState.error}</pre>
                </div>
              </div>
            )}
            {renderState.status === "loading" && renderState.html && (
              <div className="result-loading-bar" aria-label="正在更新结果" />
            )}
          </div>
        </section>
        {isAiGenerated && (isExplaining || explanation || explanationError) && <AiExplanationPanel result={explanation} error={explanationError} isLoading={isExplaining} onClose={onExplanationClose} />}
      </section>

      {isCodeOpen && (
        <Suspense
          fallback={<div className="code-panel code-panel--loading">加载代码</div>}
        >
          <CodePanel code={project.code} onClose={onCodeToggle} />
        </Suspense>
      )}
    </main>
  );
}
