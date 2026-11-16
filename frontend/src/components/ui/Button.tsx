import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Loader2 } from "lucide-react";
import { cn } from "../../utils/cn";

type Variant = "primary" | "secondary" | "outline" | "ghost" | "danger";
type Size = "sm" | "md" | "lg";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
  icon?: ReactNode;
  fullWidth?: boolean;
}

// "700/600" solid fills read fine on a light page but would blend into a
// dark-green one (that shade is repurposed as bright accent text in dark
// mode instead) — so solid-fill variants pin a dark:-specific "500" tone
// that stays readable with the same white label text in both themes.
const variantClasses: Record<Variant, string> = {
  primary: "bg-forest-700 text-white hover:bg-forest-800 shadow-sm shadow-forest-800/20 disabled:bg-forest-300 dark:bg-forest-500 dark:hover:bg-forest-400 dark:disabled:bg-forest-800",
  secondary: "bg-clay-600 text-white hover:bg-clay-700 shadow-sm shadow-clay-700/20 disabled:bg-clay-300 dark:bg-clay-500 dark:hover:bg-clay-400 dark:disabled:bg-clay-800",
  outline: "border border-ink-300 text-ink-700 bg-surface-field hover:border-ink-400 hover:bg-ink-50 disabled:text-ink-300 dark:bg-surface-raised",
  ghost: "text-ink-600 hover:bg-ink-100 disabled:text-ink-300",
  danger: "bg-[#9c3131] text-white hover:bg-[#832727] disabled:bg-[#c98f8f] dark:bg-[#c24747] dark:hover:bg-[#a83c3c] dark:disabled:bg-[#5c3535]",
};

const sizeClasses: Record<Size, string> = {
  sm: "text-xs px-3 py-1.5 gap-1.5 rounded-md",
  md: "text-sm px-4 py-2.5 gap-2 rounded-lg",
  lg: "text-base px-6 py-3 gap-2 rounded-lg",
};

export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  icon,
  fullWidth = false,
  className,
  children,
  disabled,
  ...rest
}: ButtonProps) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center font-medium transition-all duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-forest-500 focus-visible:ring-offset-2 focus-visible:ring-offset-surface active:scale-[0.98] disabled:cursor-not-allowed disabled:active:scale-100",
        variantClasses[variant],
        sizeClasses[size],
        fullWidth && "w-full",
        className,
      )}
      disabled={disabled || loading}
      {...rest}
    >
      {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : icon}
      {children}
    </button>
  );
}
