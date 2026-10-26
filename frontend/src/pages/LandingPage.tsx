import { Link } from "react-router-dom";
import { Activity, FileScan, ShieldCheck, Stethoscope, TrendingUp } from "lucide-react";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { DarkModeToggle } from "../components/ui/DarkModeToggle";
import { CKDStageIndicator } from "../components/medical/CKDStageIndicator";
import { paths } from "../routes/paths";
import { useAuth } from "../auth/session";

const features = [
  {
    icon: FileScan,
    title: "Manual entry or OCR upload",
    description: "Enter lab values yourself, or upload a report and let OCR extract them for your review.",
  },
  {
    icon: Activity,
    title: "AI-assisted CKD staging",
    description: "Get a model-estimated CKD stage (mild, moderate or severe) with a plain-language explanation of the result.",
  },
  {
    icon: TrendingUp,
    title: "Track kidney health over time",
    description: "Every assessment is saved to your history so you can see how your kidney health trends.",
  },
  {
    icon: ShieldCheck,
    title: "Private by design",
    description: "Your assessments and results are stored in your own account; uploaded reports are not kept.",
  },
];

export function LandingPage() {
  const { status } = useAuth();
  const signedIn = status === "signed_in";
  return (
    <div className="min-h-screen bg-surface">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-6 sm:px-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-forest-700 text-white dark:bg-forest-500">
            <Stethoscope className="h-5 w-5" />
          </div>
          <span className="font-display text-lg font-bold text-ink-900">RenalSense</span>
        </div>
        <div className="flex items-center gap-3">
          <DarkModeToggle />
          {signedIn ? (
            <Link to={paths.dashboard}>
              <Button size="sm">Open dashboard</Button>
            </Link>
          ) : (
            <>
              <Link to={paths.login} className="text-sm font-medium text-ink-600 hover:text-ink-900">
                Log in
              </Link>
              <Link to={paths.signup} className="hidden sm:inline-flex">
                <Button size="sm">Create account</Button>
              </Link>
            </>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 pb-20 pt-10 sm:px-6 sm:pt-16">
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <div className="rise-in">
            <span className="inline-flex items-center rounded-full bg-forest-50 px-3 py-1 text-xs font-semibold text-forest-700 ring-1 ring-inset ring-forest-200">
              AI/ML-assisted clinical decision support
            </span>
            <h1 className="font-display mt-4 text-4xl font-semibold leading-[1.1] text-ink-900 sm:text-5xl">
              Understand your kidney health, backed by your own data.
            </h1>
            <p className="mt-4 text-base leading-relaxed text-ink-600">
              Create a secure account, enter your kidney-related health parameters or upload a medical report, and
              receive a model-estimated CKD stage with an explanation of the factors behind it — all saved to your
              own private assessment history.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              {signedIn ? (
                <>
                  <Link to={paths.dashboard}>
                    <Button size="lg">Open Dashboard</Button>
                  </Link>
                  <Link to={paths.newAssessment}>
                    <Button size="lg" variant="outline">
                      New Assessment
                    </Button>
                  </Link>
                </>
              ) : (
                <>
                  <Link to={paths.signup}>
                    <Button size="lg">Get Started</Button>
                  </Link>
                  <Link to={paths.login}>
                    <Button size="lg" variant="outline">
                      Log In
                    </Button>
                  </Link>
                </>
              )}
            </div>
            <p className="mt-6 text-xs text-ink-400">
              AI-assisted assessment only. This tool does not replace professional medical evaluation.
            </p>
          </div>

          <Card className="hover-lift soft-pop hidden lg:block" padded accent>
            <div className="flex items-center justify-between">
              <p className="font-display text-sm font-semibold text-ink-800">Predicted CKD Stage</p>
              <span className="rounded-full bg-clay-50 px-2.5 py-1 text-xs font-semibold text-clay-700 ring-1 ring-inset ring-clay-200">
                Moderate Risk
              </span>
            </div>
            <div className="mt-6">
              <CKDStageIndicator stage={3} compact />
            </div>
            <div className="mt-6 grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-lg bg-ink-50 p-3">
                <p className="text-xs text-ink-400">eGFR</p>
                <p className="font-semibold text-ink-800">42 mL/min/1.73m²</p>
              </div>
              <div className="rounded-lg bg-ink-50 p-3">
                <p className="text-xs text-ink-400">Stage model agreement</p>
                <p className="font-semibold text-ink-800">87%</p>
              </div>
            </div>
            <p className="mt-4 text-center text-[11px] text-ink-400">Illustrative preview — not real patient data.</p>
          </Card>
        </div>

        <div className="stagger mt-24 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((f) => (
            <Card key={f.title} className="hover-lift">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-forest-50 text-forest-600">
                <f.icon className="h-5 w-5" />
              </div>
              <h3 className="font-display mt-4 text-sm font-semibold text-ink-900">{f.title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-ink-500">{f.description}</p>
            </Card>
          ))}
        </div>
      </main>
    </div>
  );
}
