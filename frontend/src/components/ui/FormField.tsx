import type { ReactNode } from "react";
import { Info } from "lucide-react";
import { cn } from "../../utils/cn";

export function FormField({
  label,
  htmlFor,
  unit,
  tooltip,
  error,
  required,
  children,
}: {
  label: string;
  htmlFor?: string;
  unit?: string;
  tooltip?: string;
  error?: string;
  required?: boolean;
  children: ReactNode;
}) {
  return (
    <div>
      <div className="mb-1.5 flex items-center gap-1.5">
        <label htmlFor={htmlFor} className="text-sm font-medium text-ink-700">
          {label}
          {required && <span className="text-clay-600"> *</span>}
        </label>
        {unit && <span className="text-xs text-ink-400">({unit})</span>}
        {tooltip && (
          <span className="group relative inline-flex">
            <Info className="h-3.5 w-3.5 cursor-help text-ink-400" />
            <span className="pointer-events-none absolute bottom-full left-1/2 z-20 mb-2 w-56 -translate-x-1/2 rounded-lg bg-ink-900 px-3 py-2 text-xs leading-snug text-ink-50 opacity-0 shadow-lg transition-opacity group-hover:opacity-100">
              {tooltip}
            </span>
          </span>
        )}
      </div>
      {children}
      {error && (
        <p id={htmlFor ? `${htmlFor}-error` : undefined} className="mt-1.5 text-xs font-medium text-clay-700">
          {error}
        </p>
      )}
    </div>
  );
}

export function TextInput({
  className,
  invalid,
  ...rest
}: React.InputHTMLAttributes<HTMLInputElement> & { invalid?: boolean }) {
  return (
    <input
      className={cn(
        "w-full rounded-lg border bg-surface-field dark:bg-surface-raised px-3.5 py-2.5 text-sm text-ink-900 placeholder:text-ink-400 transition-colors focus:outline-none focus:ring-2 focus:ring-forest-500/30",
        invalid ? "border-clay-400 focus:border-clay-500" : "border-ink-300 focus:border-forest-500",
        className,
      )}
      {...rest}
    />
  );
}

export function Select({
  className,
  invalid,
  children,
  ...rest
}: React.SelectHTMLAttributes<HTMLSelectElement> & { invalid?: boolean }) {
  return (
    <select
      className={cn(
        "w-full rounded-lg border bg-surface-field dark:bg-surface-raised px-3.5 py-2.5 text-sm text-ink-900 transition-colors focus:outline-none focus:ring-2 focus:ring-forest-500/30",
        invalid ? "border-clay-400 focus:border-clay-500" : "border-ink-300 focus:border-forest-500",
        className,
      )}
      {...rest}
    >
      {children}
    </select>
  );
}

export function ToggleGroup({
  value,
  onChange,
  options,
  id,
  label,
}: {
  value: boolean | null;
  onChange: (value: boolean) => void;
  options?: [string, string];
  id?: string;
  label?: string;
}) {
  const [noLabel, yesLabel] = options ?? ["No", "Yes"];
  return (
    <div id={id} role="radiogroup" aria-label={label} className="inline-flex rounded-lg border border-ink-300 bg-ink-50 p-1">
      {[
        { label: noLabel, val: false },
        { label: yesLabel, val: true },
      ].map((opt) => (
        <button
          type="button"
          role="radio"
          aria-checked={value === opt.val}
          key={opt.label}
          onClick={() => onChange(opt.val)}
          className={cn(
            "rounded-md px-4 py-1.5 text-sm font-medium transition-colors",
            value === opt.val ? "bg-surface-field dark:bg-surface-raised text-forest-700 shadow-sm" : "text-ink-500 hover:text-ink-700",
          )}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
}
