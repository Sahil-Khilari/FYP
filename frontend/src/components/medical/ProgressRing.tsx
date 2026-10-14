import { useEffect, useState } from "react";

export function ProgressRing({
  value,
  size = 128,
  strokeWidth = 10,
  color = "var(--color-forest-500)",
  trackColor = "var(--color-ink-200)",
  label,
  sublabel,
  inverted = false,
}: {
  value: number; // 0-1
  size?: number;
  strokeWidth?: number;
  color?: string;
  trackColor?: string;
  label?: string;
  sublabel?: string;
  /** Light text, for use on a dark background. */
  inverted?: boolean;
}) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(1, value));

  // Draw the ring in from zero on mount/prop change rather than starting
  // already-filled, so every reveal (page load, tab switch) reads as intentional.
  const [drawn, setDrawn] = useState(0);
  useEffect(() => {
    const raf = requestAnimationFrame(() => setDrawn(clamped));
    return () => cancelAnimationFrame(raf);
  }, [clamped]);

  const offset = circumference * (1 - drawn);

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke={trackColor} strokeWidth={strokeWidth} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: "stroke-dashoffset 1s cubic-bezier(0.16, 1, 0.3, 1)" }}
        />
      </svg>
      <div className="absolute flex flex-col items-center justify-center text-center">
        <span className={`font-display text-2xl font-semibold ${inverted ? "text-white" : "text-ink-900"}`}>{label ?? `${Math.round(clamped * 100)}%`}</span>
        {sublabel && <span className={`mt-0.5 max-w-[80px] text-[11px] leading-tight ${inverted ? "text-white/80" : "text-ink-500"}`}>{sublabel}</span>}
      </div>
    </div>
  );
}
