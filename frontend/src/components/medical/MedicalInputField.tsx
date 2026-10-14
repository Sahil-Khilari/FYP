import type { FieldDefinition } from "../../data/clinicalReference";
import type { AssessmentInput } from "../../types";
import { FormField, Select, TextInput, ToggleGroup } from "../ui/FormField";

export function MedicalInputField({
  def,
  value,
  error,
  onChange,
}: {
  def: FieldDefinition;
  value: AssessmentInput[keyof AssessmentInput];
  error?: string;
  onChange: (value: AssessmentInput[keyof AssessmentInput]) => void;
}) {
  return (
    <FormField
      label={def.label}
      htmlFor={def.key}
      unit={def.unit || undefined}
      tooltip={`${def.tooltip}${def.referenceRange ? ` Normal range: ${def.referenceRange}.` : ""}`}
      error={error}
      required={def.required}
    >
      {def.type === "number" && (
        <TextInput
          id={def.key}
          type="number"
          inputMode="decimal"
          step={def.step ?? 1}
          min={def.min}
          max={def.max}
          invalid={!!error}
          placeholder={def.referenceRange ? `Normal: ${def.referenceRange}` : "Enter value"}
          value={value === null || value === undefined ? "" : String(value)}
          onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value))}
        />
      )}

      {def.type === "select" && (
        <Select
          id={def.key}
          invalid={!!error}
          value={(value as string) ?? ""}
          onChange={(e) => onChange((e.target.value || null) as AssessmentInput[keyof AssessmentInput])}
        >
          <option value="" disabled>
            Select {def.label.toLowerCase()}
          </option>
          {def.options?.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </Select>
      )}

      {def.type === "boolean" && (
        <ToggleGroup value={(value as boolean | null) ?? null} onChange={(v) => onChange(v)} />
      )}

      {def.referenceRange && def.type === "number" && (
        <p className="mt-1 text-[11px] text-ink-400">Normal range: {def.referenceRange}</p>
      )}
    </FormField>
  );
}
