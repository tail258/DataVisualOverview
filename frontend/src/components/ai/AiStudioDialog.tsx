import { ArrowLeft, ArrowRight, Check, SpinnerGap, WarningCircle, X } from "@phosphor-icons/react";
import { useEffect, useId, useMemo, useRef, useState } from "react";
import { createAiProject, generateDraft, recommendCharts, validateDraft } from "../../ai/api";
import type { AiBrief, ChartOption, GeneratedDraft, SafetyReport } from "../../ai/types";
import { createEmptyParameter, type EditableParameter } from "../../parameterEditorModel";
import type { ParameterDefinition, Project } from "../../types";
import { ParameterEditor } from "../ParameterEditor";

type AiStep = "brief" | "options" | "review";

interface AiStudioDialogProps {
  onClose: () => void;
  onCreated: (project: Project) => void;
}

function toEditableParameters(parameters: ParameterDefinition[]): EditableParameter[] {
  return parameters.map((parameter, index) => ({
    ...parameter,
    rowId: `ai-${index}-${parameter.name}`,
  }));
}

function toDefinitions(parameters: EditableParameter[]): ParameterDefinition[] {
  return parameters.map(({ rowId: _rowId, ...parameter }) => parameter);
}

function buildBrief(
  fieldsDescription: string,
  analysisGoal: string,
  sampleFormat: "csv" | "json",
  sampleContent: string,
): AiBrief {
  return {
    fields_description: fieldsDescription.trim(),
    analysis_goal: analysisGoal.trim(),
    ...(sampleContent.trim()
      ? { sample_data: { format: sampleFormat, content: sampleContent.trim() } }
      : {}),
  };
}

function SafetySummary({ report }: { report: SafetyReport | null }) {
  if (!report) {
    return <p className="ai-review__muted">编辑后会自动重新检查代码。</p>;
  }
  if (report.is_blocked) {
    return (
      <div className="ai-safety ai-safety--blocked" role="alert">
        <WarningCircle size={18} />
        <div>
          <strong>发现阻断问题</strong>
          {report.blocking_findings.map((finding) => <p key={`${finding.code}-${finding.message}`}>{finding.message}</p>)}
        </div>
      </div>
    );
  }
  return (
    <div className="ai-safety ai-safety--safe">
      <Check size={18} weight="bold" />
      <div>
        <strong>静态检查通过</strong>
        {report.warnings.map((finding) => <p key={`${finding.code}-${finding.message}`}>{finding.message}</p>)}
      </div>
    </div>
  );
}

export function AiStudioDialog({ onClose, onCreated }: AiStudioDialogProps) {
  const headingId = useId();
  const dialogRef = useRef<HTMLDialogElement>(null);
  const validationAbortRef = useRef<AbortController | null>(null);
  const [step, setStep] = useState<AiStep>("brief");
  const [fieldsDescription, setFieldsDescription] = useState("");
  const [analysisGoal, setAnalysisGoal] = useState("");
  const [sampleFormat, setSampleFormat] = useState<"csv" | "json">("csv");
  const [sampleContent, setSampleContent] = useState("");
  const [recommendation, setRecommendation] = useState<ChartOption[]>([]);
  const [selectedOptionId, setSelectedOptionId] = useState<string | null>(null);
  const [draft, setDraft] = useState<GeneratedDraft | null>(null);
  const [editableParameters, setEditableParameters] = useState<EditableParameter[]>([createEmptyParameter()]);
  const [safetyReport, setSafetyReport] = useState<SafetyReport | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isValidating, setIsValidating] = useState(false);
  const [isConfirming, setIsConfirming] = useState(false);
  const [acknowledgesWarnings, setAcknowledgesWarnings] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    dialogRef.current?.showModal();
    return () => validationAbortRef.current?.abort();
  }, []);

  const definitions = useMemo(() => toDefinitions(editableParameters), [editableParameters]);
  const selectedOption = recommendation.find((option) => option.id === selectedOptionId) ?? null;

  useEffect(() => {
    if (!draft) return;
    const controller = new AbortController();
    validationAbortRef.current?.abort();
    validationAbortRef.current = controller;
    const timer = window.setTimeout(() => {
      setIsValidating(true);
      void validateDraft(draft.code, definitions, controller.signal)
        .then((report) => setSafetyReport(report))
        .catch((validationError: unknown) => {
          if (!controller.signal.aborted) {
            setError(validationError instanceof Error ? validationError.message : "无法检查代码。");
          }
        })
        .finally(() => {
          if (!controller.signal.aborted) setIsValidating(false);
        });
    }, 280);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [definitions, draft]);

  async function requestRecommendations() {
    if (!fieldsDescription.trim() || !analysisGoal.trim()) {
      setError("请填写数据字段说明和分析目的。");
      return;
    }
    setError(null);
    setIsLoading(true);
    try {
      const result = await recommendCharts(buildBrief(fieldsDescription, analysisGoal, sampleFormat, sampleContent));
      setRecommendation(result.options);
      setSelectedOptionId(result.options.find((option) => option.is_recommended)?.id ?? result.options[0]?.id ?? null);
      setStep("options");
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "无法获取图表建议。");
    } finally {
      setIsLoading(false);
    }
  }

  async function requestDraft() {
    if (!selectedOption) return;
    setError(null);
    setIsLoading(true);
    try {
      const result = await generateDraft({
        ...buildBrief(fieldsDescription, analysisGoal, sampleFormat, sampleContent),
        selected_option_id: selectedOption.id,
      });
      setDraft(result);
      setEditableParameters(toEditableParameters(result.parameters));
      setSafetyReport(result.safety_report);
      setAcknowledgesWarnings(false);
      setStep("review");
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "无法生成审核草稿。");
    } finally {
      setIsLoading(false);
    }
  }

  async function confirmProject() {
    if (!draft || !selectedOption || !safetyReport || safetyReport.is_blocked) return;
    if (safetyReport.warnings.length > 0 && !acknowledgesWarnings) {
      setError("请先确认你已理解静态检查提示。");
      return;
    }
    setError(null);
    setIsConfirming(true);
    try {
      const created = await createAiProject({
        title: draft.title,
        code: draft.code,
        parameters: definitions,
        analysis_goal: analysisGoal.trim(),
        fields_description: fieldsDescription.trim(),
        data_mode: draft.data_mode,
        sample_rows: draft.data_rows,
        selected_option: selectedOption,
        prompt_version: "ai-viz-v1",
        model: draft.model_name,
        safety_warnings: safetyReport.warnings,
        review_token: draft.review_token,
      });
      onCreated(created);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "无法创建 AI 项目。");
    } finally {
      setIsConfirming(false);
    }
  }

  return (
    <dialog ref={dialogRef} className="import-dialog ai-dialog" aria-labelledby={headingId} onCancel={(event) => { event.preventDefault(); onClose(); }}>
      <header className="dialog-header">
        <div><p className="eyebrow">AI visualization</p><h2 id={headingId}>AI 创建可视化</h2></div>
        <button className="icon-button" type="button" onClick={onClose} aria-label="关闭 AI 创建" title="关闭"><X size={20} /></button>
      </header>
      <div className="ai-progress" aria-label={`当前步骤：${step}`}>
        <span className={step === "brief" ? "is-active" : ""} aria-current={step === "brief" ? "step" : undefined}>1. 描述数据</span><span className={step === "options" ? "is-active" : ""} aria-current={step === "options" ? "step" : undefined}>2. 选择图表</span><span className={step === "review" ? "is-active" : ""} aria-current={step === "review" ? "step" : undefined}>3. 审核运行</span>
      </div>
      {step === "brief" && <section className="ai-dialog__body">
        <div className="field"><label htmlFor="ai-fields">数据字段说明</label><textarea id="ai-fields" value={fieldsDescription} onChange={(event) => setFieldsDescription(event.target.value)} placeholder="例如：order_date 为日期，category 为商品类别，sales 为销售额" /></div>
        <div className="field"><label htmlFor="ai-goal">分析目的</label><textarea id="ai-goal" value={analysisGoal} onChange={(event) => setAnalysisGoal(event.target.value)} placeholder="例如：比较不同类别的销售趋势与利润差异" /></div>
        <div className="field"><label htmlFor="ai-sample">样例数据（可选）</label><div className="ai-format"><button type="button" className={sampleFormat === "csv" ? "button button--active" : "button button--secondary"} onClick={() => setSampleFormat("csv")}>CSV</button><button type="button" className={sampleFormat === "json" ? "button button--active" : "button button--secondary"} onClick={() => setSampleFormat("json")}>JSON</button></div><textarea id="ai-sample" className="code-input ai-sample" value={sampleContent} onChange={(event) => setSampleContent(event.target.value)} placeholder={sampleFormat === "csv" ? "date,category,sales\n2026-01,数码,12000" : '[{"date":"2026-01","sales":12000}]'} /><p className="field__helper">最多 50 行。样例会发送给模型；未提供时将使用明确标注的合成演示数据。</p></div>
      </section>}
      {step === "options" && <section className="ai-dialog__body"><p className="ai-review__muted">请选择一种分析视角；仅选中的方案会生成代码。</p><div className="ai-options">{recommendation.map((option) => <button type="button" key={option.id} className={["ai-option", selectedOptionId === option.id ? "ai-option--selected" : ""].join(" ")} onClick={() => setSelectedOptionId(option.id)}><div><strong>{option.title}</strong>{option.is_recommended && <span>首选</span>}</div><p>{option.why}</p><small>{option.chart_type} · {option.library} · {option.tradeoff}</small></button>)}</div></section>}
      {step === "review" && draft && <section className="ai-dialog__body ai-review"><div className="ai-review__grid"><div className="field"><label htmlFor="ai-code">Python 代码（尚未执行）</label><textarea id="ai-code" className="code-input ai-code" value={draft.code} spellCheck={false} onChange={(event) => setDraft({ ...draft, code: event.target.value })} /></div><div><h3>参数与安全审查</h3><SafetySummary report={safetyReport} />{isValidating && <p className="ai-review__muted"><SpinnerGap className="spin" size={15} /> 正在重新检查</p>}<ParameterEditor parameters={editableParameters} onChange={setEditableParameters} /><p className="ai-review__muted">{draft.review.summary}</p>{draft.data_mode === "synthetic_demo" && <p className="ai-synthetic">本图使用合成演示数据，不代表真实业务分析。</p>}</div></div>{safetyReport && safetyReport.warnings.length > 0 && !safetyReport.is_blocked && <label className="ai-acknowledgement"><input type="checkbox" checked={acknowledgesWarnings} onChange={(event) => setAcknowledgesWarnings(event.target.checked)} /> 我已审查代码并理解以上提示。</label>}</section>}
      {error && <p className="form-error" role="alert">{error}</p>}
      <footer className="dialog-actions"><button className="button button--secondary" type="button" onClick={() => step === "brief" ? onClose() : setStep(step === "review" ? "options" : "brief")} disabled={isLoading || isConfirming}>{step === "brief" ? "取消" : <><ArrowLeft size={17} /> 返回</>}</button>{step === "brief" && <button className="button button--primary" type="button" onClick={() => void requestRecommendations()} disabled={isLoading}>{isLoading ? <SpinnerGap className="spin" size={17} /> : <ArrowRight size={17} />} 获取图表建议</button>}{step === "options" && <button className="button button--primary" type="button" onClick={() => void requestDraft()} disabled={!selectedOption || isLoading}>{isLoading ? <SpinnerGap className="spin" size={17} /> : <ArrowRight size={17} />} 生成审核草稿</button>}{step === "review" && <button className="button button--primary" type="button" onClick={() => void confirmProject()} disabled={isConfirming || isValidating || !safetyReport || safetyReport.is_blocked || (safetyReport.warnings.length > 0 && !acknowledgesWarnings)}><Check size={17} weight="bold" />{isConfirming ? "正在创建" : "确认创建并运行"}</button>}</footer>
    </dialog>
  );
}
