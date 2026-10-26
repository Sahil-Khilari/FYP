import { Loader2 } from "lucide-react";
import { cn } from "../../utils/cn";

export function PageLoader({ inline = false, label = "Loading…" }: { inline?: boolean; label?: string }) {
  return (
    <div className={cn("flex items-center justify-center gap-2.5 text-sm text-ink-500", inline ? "py-24" : "min-h-screen bg-surface")}>
      <Loader2 className="h-5 w-5 animate-spin text-forest-600" />
      {label}
    </div>
  );
}
