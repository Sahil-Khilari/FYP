import { Card, CardHeader } from "../../components/ui/Card";
import { Alert } from "../../components/ui/Feedback";
import { METRICS, type MetricRow, type TaskMetrics } from "../../model/modelData";

const TASKS: { key: keyof typeof METRICS.tasks; title: string; question: string; figure: string }[] = [
  { key: "A_stage", title: "Task A: CKD Stage", question: "Which stage group is the patient in (mild G1–G2, moderate G3, severe G4–G5)?", figure: "A_stage" },
  { key: "B_onset", title: "Task B: CKD Onset", question: "Will a patient with eGFR of 60 or more develop CKD within one year?", figure: "B_onset" },
  { key: "C_progression", title: "Task C: CKD Progression", question: "Will a CKD patient's eGFR fall by 40% or more, or reach kidney failure, within one year?", figure: "C_progression" },
];

const MODEL_NAME: Record<string, string> = {
  majority_dummy: "Majority baseline",
  naive_bayes: "Gaussian Naive Bayes",
  xgboost: "XGBoost",
  relu_mlp: "ReLU neural network",
};

const VERSION_NAME: Record<MetricRow["version"], string> = {
  default: "Research, default",
  tuned: "Research, tuned",
  app: "App (form inputs)",
};

const fmt = (v: number | undefined) => (v === undefined || Number.isNaN(v) ? "--" : v.toFixed(3));
/** Decision threshold as a percentage; for the app models on the calibrated scale the website shows. */
const threshold = (r: MetricRow) => `${((r.cutoff_calibrated ?? r.cutoff) * 100).toFixed(1)}%`;

function ResultsTable({ task, multiclass }: { task: TaskMetrics; multiclass: boolean }) {
  const best = Math.max(...task.results.filter((r) => r.version !== "app").map((r) => r.f1));
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[640px] text-left text-[13px]">
        <thead>
          <tr className="border-b border-ink-100 text-xs font-semibold uppercase tracking-wide text-ink-400">
            <th className="px-2 py-2.5">Model</th>
            <th className="px-2 py-2.5">Version</th>
            <th className="px-2 py-2.5">Acc.</th>
            <th className="px-2 py-2.5">Prec.</th>
            <th className="px-2 py-2.5">Recall</th>
            <th className="px-2 py-2.5">F1</th>
            <th className="px-2 py-2.5">ROC-AUC</th>
            <th className="px-2 py-2.5">PR-AUC</th>
            {multiclass ? <th className="px-2 py-2.5">QWK</th> : <th className="px-2 py-2.5">Thresh.</th>}
          </tr>
        </thead>
        <tbody className="divide-y divide-ink-100">
          {task.results.map((r) => (
            <tr key={`${r.model}-${r.version}`} className={r.version === "app" ? "bg-forest-50/50" : undefined}>
              <td className="whitespace-nowrap px-2 py-2.5 font-medium text-ink-800">{MODEL_NAME[r.model] ?? r.model}</td>
              <td className="whitespace-nowrap px-2 py-2.5 text-ink-500">{VERSION_NAME[r.version]}</td>
              <td className="px-2 py-2.5 text-ink-700">{fmt(r.accuracy)}</td>
              <td className="px-2 py-2.5 text-ink-700">{fmt(r.precision)}</td>
              <td className="px-2 py-2.5 text-ink-700">{fmt(r.recall)}</td>
              <td className={r.f1 === best && r.version !== "app" ? "px-2 py-2.5 font-bold text-ink-900" : "px-2 py-2.5 text-ink-700"}>{fmt(r.f1)}</td>
              <td className="px-2 py-2.5 text-ink-700">{fmt(r.roc_auc)}</td>
              <td className="px-2 py-2.5 text-ink-700">{fmt(r.pr_auc)}</td>
              <td className="px-2 py-2.5 text-ink-700">{multiclass ? fmt(r.quadratic_kappa) : threshold(r)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Figure({ src, caption, className }: { src: string; caption: string; className?: string }) {
  return (
    <figure className={`rounded-lg border border-ink-100 bg-surface-field p-3 dark:bg-white ${className ?? ""}`}>
      {/* multiply blends the plots' white background into the cream card (light mode only) */}
      <img src={src} alt={caption} loading="lazy" className="mx-auto w-full mix-blend-multiply dark:mix-blend-normal" />
      <figcaption className="mt-2 text-center text-xs text-ink-500">{caption}</figcaption>
    </figure>
  );
}

const featureCounts = Object.values(METRICS.tasks).map((t) => t.features);
const FEATURE_RANGE =
  Math.min(...featureCounts) === Math.max(...featureCounts)
    ? `${Math.min(...featureCounts)}`
    : `${Math.min(...featureCounts)}–${Math.max(...featureCounts)}`;

export function ModelPerformancePage() {
  return (
    <div className="space-y-6">
      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Model Performance</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">How Well the Models Perform</h1>
        <p className="mt-1 text-sm text-ink-500">
          Scores of every model on held-out test patients: 20% of each task&apos;s patients, set aside before any training or tuning
          and used once.
        </p>
      </div>

      <Alert tone="info" title="Data">
        {METRICS.cohort.description}. {METRICS.cohort.patients.toLocaleString()} patients in total; each task uses the patients it
        applies to.
      </Alert>

      <Card className="rise-in">
        <CardHeader title="Reading the tables" />
        <ul className="list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-ink-600">
          <li>
            <strong>Version</strong>: &ldquo;Research, default&rdquo; and &ldquo;Research, tuned&rdquo; are the models of the project report, with
            first-guess settings and with settings and decision rule optimised for F1 (Optuna): a probability threshold for two classes,
            class weights for the three stage classes. &ldquo;App&rdquo; is the model this website runs.
          </li>
          <li>
            <strong>Research models</strong> are the models of the project report, trained on {FEATURE_RANGE} features summarising each patient&apos;s
            hospital history (first, last, lowest, highest and mean value, number of tests and trend for each laboratory test).
          </li>
          <li>
            <strong>App models</strong> (highlighted) are the ReLU networks used by this website. They are trained on the same patients and
            split, but only on the values the assessment form collects, since a single form submission has no test history.
          </li>
          <li>
            <strong>F1</strong> balances precision and recall; the highest research F1 per task is in bold. <strong>ROC-AUC</strong> measures how well
            patients are ranked by risk (0.5 is chance, 1.0 perfect). For the stage task, metrics are averaged over the three classes and
            QWK (quadratic weighted kappa) rewards predictions close to the true stage.
          </li>
        </ul>
      </Card>

      {TASKS.map(({ key, title, question, figure }) => {
        const task = METRICS.tasks[key];
        const multiclass = key === "A_stage";
        return (
          <Card key={key} className="rise-in">
            <CardHeader
              title={title}
              subtitle={`${question} ${task.patients.toLocaleString()} patients (${task.development.toLocaleString()} development, ${task.test.toLocaleString()} test).`}
            />
            <p className="mb-4 text-xs text-ink-500">
              Classes:{" "}
              {Object.entries(task.class_counts)
                .map(([cls, n]) => `${cls} ${n.toLocaleString()}`)
                .join(" · ")}
            </p>
            <ResultsTable task={task} multiclass={multiclass} />
            <div className="mt-5 grid gap-4 lg:grid-cols-2">
              <Figure className="lg:col-span-2" src={`/figures/${figure}_confusion.png`} caption="Confusion matrices of the research models (out-of-fold, development set)" />
              <Figure src={`/figures/${figure}_loss.png`} caption="ReLU network training and validation loss per fold" />
              <Figure src={`/figures/${figure}_calibration.png`} caption="Calibration of predicted probabilities" />
            </div>
          </Card>
        );
      })}
    </div>
  );
}
