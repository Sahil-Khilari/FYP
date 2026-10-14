import { Outlet } from "react-router-dom";
import { ShieldCheck, Stethoscope } from "lucide-react";
import { DarkModeToggle } from "../components/ui/DarkModeToggle";

export function AuthLayout() {
  return (
    <div className="relative flex min-h-screen bg-surface">
      <div className="absolute right-4 top-4 z-10 sm:right-6 sm:top-6">
        <DarkModeToggle />
      </div>
      {/* Fixed literal colors, not the forest-* utilities: this panel must stay
          the same deep green in both themes, unlike the rest of the site
          where those tokens flip to bright accents in dark mode. */}
      <div
        className="relative hidden w-1/2 flex-col justify-between overflow-hidden p-12 text-white lg:flex"
        style={{ background: "linear-gradient(to bottom right, #184031, #1c503c, #21654a)" }}
      >
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-white/15">
            <Stethoscope className="h-5 w-5" />
          </div>
          <span className="font-display text-lg font-bold">CKD Assessment</span>
        </div>

        <div className="max-w-md">
          <h1 className="font-display text-3xl font-semibold leading-tight">
            AI-assisted kidney health insight, built for patients.
          </h1>
          <p className="mt-4 text-sm leading-relaxed text-white/90">
            Enter your lab values or upload a medical report, and get a model-estimated CKD stage, plain-language
            explanation, and the factors driving your result — all saved securely to your own assessment history.
          </p>
          <div className="mt-8 flex items-center gap-2 rounded-lg bg-white/10 px-4 py-3 text-sm">
            <ShieldCheck className="h-4 w-4 shrink-0" />
            Your medical data is only ever visible to you.
          </div>
        </div>

        <p className="text-xs text-white/70">
          AI-assisted assessment only. This tool does not replace professional medical evaluation.
        </p>

        <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-white/10" />
        <div className="pointer-events-none absolute -bottom-32 -left-10 h-72 w-72 rounded-full bg-white/10" />
      </div>

      <div className="flex flex-1 items-center justify-center px-4 py-10 sm:px-8">
        <div className="rise-in w-full max-w-sm">
          <div className="mb-8 flex items-center gap-2.5 lg:hidden">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-forest-700 text-white dark:bg-forest-500">
              <Stethoscope className="h-5 w-5" />
            </div>
            <span className="font-display text-lg font-bold text-ink-900">CKD Assessment</span>
          </div>
          <Outlet />
        </div>
      </div>
    </div>
  );
}
