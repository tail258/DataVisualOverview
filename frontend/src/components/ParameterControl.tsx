import type { ParameterDefinition } from "../types";

interface ParameterControlProps {
  definition: ParameterDefinition;
  value: number;
  disabled: boolean;
  onChange: (value: number) => void;
}

function clamp(value: number, minimum: number, maximum: number): number {
  return Math.min(maximum, Math.max(minimum, value));
}

export function ParameterControl({
  definition,
  value,
  disabled,
  onChange,
}: ParameterControlProps) {
  const inputId = `parameter-${definition.name}`;
  const percentage =
    ((value - definition.min_value) /
      (definition.max_value - definition.min_value)) *
    100;

  function update(rawValue: string) {
    const parsedValue = Number(rawValue);
    if (!Number.isFinite(parsedValue)) {
      return;
    }
    onChange(clamp(parsedValue, definition.min_value, definition.max_value));
  }

  return (
    <div className="parameter-control">
      <div className="parameter-control__header">
        <label htmlFor={`${inputId}-range`}>{definition.label}</label>
        <input
          id={`${inputId}-number`}
          className="parameter-control__number"
          type="number"
          min={definition.min_value}
          max={definition.max_value}
          step={definition.step}
          value={value}
          disabled={disabled}
          aria-label={`${definition.label}数值`}
          onChange={(event) => update(event.target.value)}
        />
      </div>
      <input
        id={`${inputId}-range`}
        className="parameter-control__range"
        type="range"
        min={definition.min_value}
        max={definition.max_value}
        step={definition.step}
        value={value}
        disabled={disabled}
        aria-label={`${definition.label}滑块`}
        aria-valuetext={`${value}`}
        style={{ "--range-progress": `${percentage}%` } as React.CSSProperties}
        onChange={(event) => update(event.target.value)}
      />
      <div className="parameter-control__bounds" aria-hidden="true">
        <span>{definition.min_value}</span>
        <span>{definition.max_value}</span>
      </div>
    </div>
  );
}
