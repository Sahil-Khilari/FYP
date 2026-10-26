import type { FieldDefinition } from "../../data/clinicalReference";
import type { AssessmentInput } from "../../types";
import { FormField, Select, TextInput, ToggleGroup } from "../ui/FormField";
import { todayIso } from "../../utils/format";

export function MedicalInputField({
  def,
  value,
  error,
  onChange,
  calculated,
}: {
  def: FieldDefinition;
  value: AssessmentInput[keyof AssessmentInput];
  error?: string;
  onChange: (value: AssessmentInput[keyof AssessmentInput]) => void;
  /** Value derived from other fields, shown while this field is left empty. */
  calculated?: number | null;
}) {
  const empty = value === null || value === undefined;
  const showCalculated = empty && calculated !== null && calculated !== undefined;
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
          placeholder={showCalculated ? `${calculated} (calculated)` : def.referenceRange ? `Normal: ${def.referenceRange}` : def.unit ? `In ${def.unit}` : undefined}
          aria-describedby={error ? `${def.key}-error` : undefined}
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

      {def.type === "date" && (
        <TextInput
          id={def.key}
          type="date"
          max={todayIso()}
          invalid={!!error}
          aria-describedby={error ? `${def.key}-error` : undefined}
          value={(value as string | null) ?? ""}
          onChange={(e) => onChange(e.target.value || null)}
        />
      )}

      {def.type === "boolean" && (
        <ToggleGroup id={def.key} label={def.label} value={(value as boolean | null) ?? null} onChange={(v) => onChange(v)} />
      )}

      {showCalculated && (
        <p className="mt-1 text-xs font-medium text-forest-700">
          Calculated: {calculated} {def.unit} (from creatinine, age and sex)
        </p>
      )}

      {def.referenceRange && def.type === "number" && (
        <p className="mt-1 text-[11px] text-ink-400">Normal range: {def.referenceRange}</p>
      )}
    </FormField>
  );
}
