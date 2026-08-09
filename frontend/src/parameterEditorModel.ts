import type { ParameterDefinition } from "./types";

export interface EditableParameter extends ParameterDefinition {
  rowId: string;
}

export function createEmptyParameter(): EditableParameter {
  return {
    rowId: crypto.randomUUID(),
    name: "",
    label: "",
    min_value: 0,
    max_value: 100,
    step: 1,
    default_value: 50,
  };
}

