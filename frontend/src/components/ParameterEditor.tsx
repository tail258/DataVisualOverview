import { Plus, Trash } from "@phosphor-icons/react";
import {
  createEmptyParameter,
  type EditableParameter,
} from "../parameterEditorModel";
import type { ParameterDefinition } from "../types";

interface ParameterEditorProps {
  parameters: EditableParameter[];
  onChange: (parameters: EditableParameter[]) => void;
}

export function ParameterEditor({
  parameters,
  onChange,
}: ParameterEditorProps) {
  function updateParameter(
    rowId: string,
    key: keyof ParameterDefinition,
    value: string,
  ) {
    onChange(
      parameters.map((parameter) => {
        if (parameter.rowId !== rowId) {
          return parameter;
        }
        const parsedValue =
          key === "name" || key === "label" ? value : Number(value);
        return { ...parameter, [key]: parsedValue };
      }),
    );
  }

  return (
    <div className="parameter-editor">
      <div className="parameter-editor__heading">
        <div>
          <h3>可调参数</h3>
          <p>每个参数会生成一个滑块和一个数值输入框。</p>
        </div>
        <button
          className="button button--secondary button--small"
          type="button"
          onClick={() => onChange([...parameters, createEmptyParameter()])}
        >
          <Plus size={15} weight="bold" />
          添加参数
        </button>
      </div>

      <div className="parameter-editor__list">
        {parameters.map((parameter, index) => {
          const fieldPrefix = `parameter-${parameter.rowId}`;
          return (
            <fieldset className="parameter-row" key={parameter.rowId}>
              <legend>参数 {index + 1}</legend>
              <div className="parameter-row__grid">
                <div className="field">
                  <label htmlFor={`${fieldPrefix}-name`}>变量名</label>
                  <input
                    id={`${fieldPrefix}-name`}
                    value={parameter.name}
                    aria-label={`参数 ${index + 1} 的变量名`}
                    onChange={(event) =>
                      updateParameter(
                        parameter.rowId,
                        "name",
                        event.target.value,
                      )
                    }
                    placeholder="threshold"
                  />
                </div>
                <div className="field">
                  <label htmlFor={`${fieldPrefix}-label`}>显示名称</label>
                  <input
                    id={`${fieldPrefix}-label`}
                    value={parameter.label}
                    aria-label={`参数 ${index + 1} 的显示名称`}
                    onChange={(event) =>
                      updateParameter(
                        parameter.rowId,
                        "label",
                        event.target.value,
                      )
                    }
                    placeholder="筛选阈值"
                  />
                </div>
                <div className="field">
                  <label htmlFor={`${fieldPrefix}-min`}>最小值</label>
                  <input
                    id={`${fieldPrefix}-min`}
                    type="number"
                    value={parameter.min_value}
                    aria-label={`参数 ${index + 1} 的最小值`}
                    onChange={(event) =>
                      updateParameter(
                        parameter.rowId,
                        "min_value",
                        event.target.value,
                      )
                    }
                  />
                </div>
                <div className="field">
                  <label htmlFor={`${fieldPrefix}-max`}>最大值</label>
                  <input
                    id={`${fieldPrefix}-max`}
                    type="number"
                    value={parameter.max_value}
                    aria-label={`参数 ${index + 1} 的最大值`}
                    onChange={(event) =>
                      updateParameter(
                        parameter.rowId,
                        "max_value",
                        event.target.value,
                      )
                    }
                  />
                </div>
                <div className="field">
                  <label htmlFor={`${fieldPrefix}-step`}>步长</label>
                  <input
                    id={`${fieldPrefix}-step`}
                    type="number"
                    value={parameter.step}
                    aria-label={`参数 ${index + 1} 的步长`}
                    onChange={(event) =>
                      updateParameter(
                        parameter.rowId,
                        "step",
                        event.target.value,
                      )
                    }
                  />
                </div>
                <div className="field">
                  <label htmlFor={`${fieldPrefix}-default`}>初始值</label>
                  <input
                    id={`${fieldPrefix}-default`}
                    type="number"
                    value={parameter.default_value}
                    aria-label={`参数 ${index + 1} 的初始值`}
                    onChange={(event) =>
                      updateParameter(
                        parameter.rowId,
                        "default_value",
                        event.target.value,
                      )
                    }
                  />
                </div>
              </div>
              <button
                className="parameter-row__delete"
                type="button"
                onClick={() =>
                  onChange(
                    parameters.filter(
                      (item) => item.rowId !== parameter.rowId,
                    ),
                  )
                }
                disabled={parameters.length === 1}
                aria-label={`删除参数 ${index + 1}`}
                title="删除参数"
              >
                <Trash size={16} />
              </button>
            </fieldset>
          );
        })}
      </div>
    </div>
  );
}
