import { NavLink } from "react-router-dom";
import { Activity, BarChart3, BookOpenText, HeartPulse, LogOut, Stethoscope } from "lucide-react";
import { cn } from "../../utils/cn";
import { paths } from "../../routes/paths";
import { primaryNavItems, accountNavItems } from "./navItems";
import { SAMPLE_PATIENT } from "../../data/sampleContent";
import { useLatestAssessment } from "../../data/assessmentStore";

function insightLinks(id: string) {
  return [
    { label: "Prediction", icon: Activity, to: paths.prediction(id) },
    { label: "Explanation", icon: BookOpenText, to: paths.explanation(id) },
    { label: "Risk Factors", icon: BarChart3, to: paths.riskFactors(id) },
    { label: "Outcome", icon: HeartPulse, to: paths.outcome(id) },
  ];
}

function NavItemLink({ to, label, icon: Icon, onClick }: { to: string; label: string; icon: typeof Activity; onClick?: () => void }) {
  return (
    <NavLink
      to={to}
      onClick={onClick}
      className={({ isActive }) =>
        cn(
          "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
          isActive ? "bg-forest-50 text-forest-700" : "text-ink-600 hover:bg-ink-100 hover:text-ink-900",
        )
      }
    >
      <Icon className="h-5 w-5" />
      {label}
    </NavLink>
  );
}

export function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const latest = useLatestAssessment();
  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center gap-2.5 px-2 pb-6 pt-1">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-forest-700 text-white dark:bg-forest-500">
          <Stethoscope className="h-5 w-5" />
        </div>
        <div>
          <p className="font-display text-sm font-bold leading-tight text-ink-900">CKD Assessment</p>
          <p className="text-[11px] leading-tight text-ink-400">Clinical Decision Support</p>
        </div>
      </div>

      <nav className="flex-1 space-y-6 overflow-y-auto">
        <div className="space-y-1">
          {primaryNavItems.map((item) => (
            <NavItemLink key={item.label} to={item.to} label={item.label} icon={item.icon} onClick={onNavigate} />
          ))}
        </div>

        <div>
          <p className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wide text-ink-400">Latest Assessment</p>
          <div className="space-y-1">
            {insightLinks(latest.assessment_id).map((item) => (
              <NavItemLink key={item.label} to={item.to} label={item.label} icon={item.icon} onClick={onNavigate} />
            ))}
          </div>
        </div>

        <div>
          <p className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wide text-ink-400">Account</p>
          <div className="space-y-1">
            {accountNavItems.map((item) => (
              <NavItemLink key={item.label} to={item.to} label={item.label} icon={item.icon} onClick={onNavigate} />
            ))}
          </div>
        </div>
      </nav>

      <div className="mt-4 border-t border-ink-200 pt-4">
        <div className="mb-3 flex items-center gap-2.5 rounded-lg bg-ink-50 px-3 py-2.5">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-forest-100 text-xs font-bold text-forest-700">
            {SAMPLE_PATIENT.name.slice(0, 1).toUpperCase()}
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-ink-800">{SAMPLE_PATIENT.name}</p>
            <p className="truncate text-xs text-ink-400">{SAMPLE_PATIENT.email}</p>
          </div>
        </div>
        <NavLink
          to={paths.landing}
          onClick={onNavigate}
          className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-ink-500 transition-colors hover:bg-[var(--color-risk-very_high-bg)] hover:text-[var(--color-risk-very_high)]"
        >
          <LogOut className="h-5 w-5" />
          Logout
        </NavLink>
      </div>
    </div>
  );
}

export function Sidebar() {
  return (
    <aside className="hidden w-72 shrink-0 border-r border-ink-200 bg-surface-raised px-4 py-5 lg:flex">
      <SidebarContent />
    </aside>
  );
}
