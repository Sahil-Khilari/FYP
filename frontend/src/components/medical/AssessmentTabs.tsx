import { NavLink } from "react-router-dom";
import { paths } from "../../routes/paths";
import { cn } from "../../utils/cn";

export function AssessmentTabs({ assessmentId }: { assessmentId: string }) {
  const tabs = [
    { label: "Prediction", to: paths.prediction(assessmentId) },
    { label: "Understand My Results", to: paths.understand(assessmentId) },
    { label: "Explanation", to: paths.explanation(assessmentId) },
    { label: "Risk Factors", to: paths.riskFactors(assessmentId) },
    { label: "Outcome", to: paths.outcome(assessmentId) },
    { label: "Summary", to: paths.summary(assessmentId) },
  ];

  return (
    <div className="scrollbar-thin -mx-1 flex gap-1 overflow-x-auto overflow-y-hidden border-b border-ink-200 px-1">
      {tabs.map((tab) => (
        <NavLink
          key={tab.label}
          to={tab.to}
          end
          className={({ isActive }) =>
            cn(
              "relative shrink-0 whitespace-nowrap px-3.5 py-2.5 text-sm font-medium transition-colors",
              isActive ? "nav-underline text-forest-700" : "text-ink-500 hover:text-ink-800",
            )
          }
        >
          {tab.label}
        </NavLink>
      ))}
    </div>
  );
}
