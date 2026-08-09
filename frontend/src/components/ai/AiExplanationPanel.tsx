import { SpinnerGap, X } from "@phosphor-icons/react";
import type { ExplanationResponse } from "../../ai/types";

interface AiExplanationPanelProps {
  result: ExplanationResponse | null;
  error: string | null;
  isLoading: boolean;
  onClose: () => void;
}

export function AiExplanationPanel({
  result,
  error,
  isLoading,
  onClose,
}: AiExplanationPanelProps) {
  return (
    <aside className="ai-explanation" aria-label="AI 解读">
      <header className="ai-explanation__header">
        <div><p className="eyebrow">AI insight</p><h3>AI 解读</h3></div>
        <button className="icon-button" type="button" onClick={onClose} aria-label="关闭 AI 解读"><X size={18} /></button>
      </header>
      {isLoading && <p className="ai-review__muted"><SpinnerGap className="spin" size={16} /> 正在比较参数变化</p>}
      {error && <p className="form-error" role="alert">{error}</p>}
      {result && <div className="ai-explanation__body">
        <p className="ai-explanation__headline">{result.headline}</p>
        {result.changes.map((change) => <div className="ai-explanation__change" key={change.parameter}><strong>{change.parameter}</strong><span>{change.from} → {change.to}</span><p>{change.effect}</p></div>)}
        {result.interpretation.length > 0 && <section><h4>可以观察到</h4><ul>{result.interpretation.map((item) => <li key={item}>{item}</li>)}</ul></section>}
        {result.next_actions.length > 0 && <section><h4>下一步建议</h4><ul>{result.next_actions.map((item) => <li key={item}>{item}</li>)}</ul></section>}
        <p className="ai-explanation__caveat">{result.caveat}</p>
      </div>}
    </aside>
  );
}
