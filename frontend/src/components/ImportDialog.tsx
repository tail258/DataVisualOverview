import { Check, Code, X } from "@phosphor-icons/react";
import { useEffect, useId, useRef, useState } from "react";
import {
  createEmptyParameter,
  type EditableParameter,
} from "../parameterEditorModel";
import type { ProjectCreate } from "../types";
import { ParameterEditor } from "./ParameterEditor";

interface ImportDialogProps {
  isSubmitting: boolean;
  onClose: () => void;
  onSubmit: (payload: ProjectCreate) => Promise<void>;
}

export function ImportDialog({
  isSubmitting,
  onClose,
  onSubmit,
}: ImportDialogProps) {
  const headingId = useId();
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [title, setTitle] = useState("");
  const [code, setCode] = useState("");
  const [parameters, setParameters] = useState<EditableParameter[]>(() => [
    createEmptyParameter(),
  ]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    dialogRef.current?.showModal();
  }, []);

  function validate(): string | null {
    if (!title.trim()) {
      return "请填写项目名称。";
    }
    if (!code.trim()) {
      return "请粘贴 Python 可视化代码。";
    }
    if (parameters.length === 0) {
      return "请至少添加一个可调参数。";
    }
    const names = new Set<string>();
    for (const parameter of parameters) {
      if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(parameter.name)) {
        return `变量名“${parameter.name || "空"}”不是合法的 Python 变量名。`;
      }
      if (!parameter.label.trim()) {
        return `请为参数“${parameter.name}”填写显示名称。`;
      }
      if (names.has(parameter.name)) {
        return `变量名“${parameter.name}”重复了。`;
      }
      names.add(parameter.name);
      if (parameter.max_value <= parameter.min_value) {
        return `参数“${parameter.label}”的最大值必须大于最小值。`;
      }
      if (parameter.step <= 0) {
        return `参数“${parameter.label}”的步长必须大于 0。`;
      }
      if (
        parameter.default_value < parameter.min_value ||
        parameter.default_value > parameter.max_value
      ) {
        return `参数“${parameter.label}”的初始值必须位于范围内。`;
      }
    }
    return null;
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }
    setError(null);
    try {
      await onSubmit({
        title: title.trim(),
        code,
        parameters: parameters.map((parameter) => ({
          name: parameter.name,
          label: parameter.label.trim(),
          min_value: parameter.min_value,
          max_value: parameter.max_value,
          step: parameter.step,
          default_value: parameter.default_value,
        })),
      });
    } catch (submissionError) {
      setError(
        submissionError instanceof Error
          ? submissionError.message
          : "导入失败，请检查输入。",
      );
    }
  }

  return (
    <dialog
      ref={dialogRef}
      className="import-dialog"
      aria-labelledby={headingId}
      onCancel={(event) => {
        event.preventDefault();
        if (!isSubmitting) {
          onClose();
        }
      }}
    >
      <header className="dialog-header">
        <div>
          <p className="eyebrow">IMPORT / PYTHON</p>
          <h2 id={headingId}>导入 Python 可视化</h2>
        </div>
        <button
          className="icon-button"
          type="button"
          onClick={onClose}
          aria-label="关闭"
          title="关闭"
          disabled={isSubmitting}
        >
          <X size={20} />
        </button>
      </header>

      <form className="import-form" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="project-title">项目名称</label>
          <input
            id="project-title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="例如：物种丰度分布"
          />
        </div>

        <div className="field">
          <div className="field__label-row">
            <label htmlFor="project-code">Python 代码</label>
            <span>UTF-8</span>
          </div>
          <textarea
            id="project-code"
            className="code-input"
            value={code}
            onChange={(event) => setCode(event.target.value)}
            spellCheck={false}
            placeholder={`import matplotlib.pyplot as plt

def render(params):
    figure, axis = plt.subplots()
    axis.plot([0, 1], [0, params["height"]])
    return figure`}
          />
          <p className="field__helper">
            <Code size={15} />
            推荐定义 render(params)，从 params 读取变量并返回图形或 HTML。
          </p>
        </div>

        <ParameterEditor parameters={parameters} onChange={setParameters} />

        {error && (
          <div className="form-error" role="alert">
            {error}
          </div>
        )}

        <footer className="dialog-actions">
          <button
            className="button button--secondary"
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
          >
            取消
          </button>
          <button
            className="button button--primary"
            type="submit"
            disabled={isSubmitting}
          >
            <Check size={17} weight="bold" />
            {isSubmitting ? "正在导入" : "创建可视化"}
          </button>
        </footer>
      </form>
    </dialog>
  );
}
