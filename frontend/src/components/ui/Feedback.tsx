import type { ReactNode } from "react";
import { AlertCircle, AlertTriangle, Inbox } from "lucide-react";
import { cn } from "../../utils/cn";

export function Alert({
  tone = "error",
  title,
  children,
}: {
  tone?: "error" | "warning" | "info";
  title?: string;
  children: ReactNode;
}) {
  const toneClasses = {
    error: "bg-[var(--color-risk-very_high-bg)] border-[var(--color-risk-very_high)]/30 text-[var(--color-risk-very_high)]",
    warning: "bg-clay-50 border-clay-200 text-clay-800",
    info: "bg-forest-50 border-forest-200 text-forest-800",
  }[tone];
  const Icon = tone === "info" ? AlertCircle : AlertTriangle;

  return (
    <div className={cn("flex items-start gap-3 rounded-lg border px-4 py-3 text-sm", toneClasses)}>
      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
      <div>
        {title && <p className="font-semibold">{title}</p>}
        <div className={title ? "mt-0.5" : undefined}>{children}</div>
      </div>
    </div>
  );
}

export function LoadingState({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-16 text-ink-500">
      <span className="h-6 w-6 animate-spin rounded-full border-2 border-forest-200 border-t-forest-600" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
  icon,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
  icon?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-ink-300 bg-ink-50/60 px-6 py-14 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-surface-field dark:bg-surface-raised text-ink-400 shadow-sm">
        {icon ?? <Inbox className="h-5 w-5" />}
      </div>
      <p className="font-display text-sm font-semibold text-ink-700">{title}</p>
      {description && <p className="max-w-sm text-sm text-ink-500">{description}</p>}
      {action}
    </div>
  );
}
