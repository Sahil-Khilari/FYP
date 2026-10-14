import { ShieldAlert } from "lucide-react";
import { cn } from "../../utils/cn";

export function Disclaimer({ compact = false, className }: { compact?: boolean; className?: string }) {
  return (
    <div
      className={cn(
        "flex items-start gap-2.5 rounded-xl border border-ink-200 bg-ink-50 text-ink-600",
        compact ? "px-3 py-2 text-xs" : "px-4 py-3 text-sm",
        className,
      )}
    >
      <ShieldAlert className={cn("shrink-0 text-ink-400", compact ? "h-3.5 w-3.5 mt-0.5" : "h-4 w-4 mt-0.5")} />
      <p>
        <span className="font-medium text-ink-700">AI-assisted assessment only.</span> This tool does not replace
        professional medical evaluation. Discuss any concerning results with a qualified healthcare professional.
      </p>
    </div>
  );
}
