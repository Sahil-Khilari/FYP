import { useParams } from "react-router-dom";
import { ArrowDownRight, ArrowUpRight, HelpCircle, Lightbulb, MessageCircleQuestion, Minus } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Accordion, AccordionItem } from "../../components/ui/Accordion";
import { AssessmentTabs } from "../../components/medical/AssessmentTabs";
import { Disclaimer } from "../../components/medical/Disclaimer";
import { RiskBadge } from "../../components/medical/RiskBadge";
import { AssessmentMissing, MissingInputsNote } from "../../components/medical/ModelCards";
import { PeopleGrid, RangeBar, ShapWaterfall, StatusChip } from "../../components/medical/PlainResults";
import { useAssessment } from "../../data/assessmentStore";
import { GENERAL_QUESTION, PLAIN_FACTORS, effectText, surprisingNote } from "../../data/plainLanguage";
import { METRICS } from "../../model/modelData";
import type { FeatureImportance, RiskTask } from "../../types";
import { cn } from "../../utils/cn";
import { formatRisk } from "../../utils/format";
import { Alert } from "../../components/ui/Feedback";

const EVENT_PLAIN: Record<RiskTask, { title: string; sentence: string; people: string }> = {
  onset: {
    title: "Your chance of developing kidney disease in the next year",
    sentence: "develop chronic kidney disease within a year",
    people: "people develop kidney disease within a year",
  },
  progression: {
    title: "Your chance of kidney disease getting worse in the next year",
    sentence: "see their kidney disease get worse within a year (a large drop in kidney function, or kidney failure)",
    people: "people see their kidney disease get worse within a year",
  },
};

const inHundred = (p: number) => {
  const n = Math.round(p * 100);
  return n < 1 ? "fewer than 1" : `about ${n}`;
};

function listNames(fs: FeatureImportance[]) {
  const names = fs.map((f) => (PLAIN_FACTORS[f.key ?? ""]?.name ?? f.feature).toLowerCase());
  return names.length <= 1 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}

export function UnderstandPage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const assessment = useAssessment(assessmentId);
  if (!assessment) return <AssessmentMissing />;

  const { prediction, input_data: input } = assessment;
  const risk = prediction.risk;
  const factors = prediction.feature_importance ?? [];
  const explained = risk?.typical_probability !== undefined && factors.every((f) => f.contribution !== undefined);
  const egfr = prediction.egfr ?? 0;
  const raising = factors.filter((f) => f.direction === "increases_risk").sort((a, b) => (b.contribution ?? 0) - (a.contribution ?? 0));
  const lowering = factors.filter((f) => f.direction === "decreases_risk").sort((a, b) => (a.contribution ?? 0) - (b.contribution ?? 0));

  const readingOf = (f: FeatureImportance) => PLAIN_FACTORS[f.key ?? ""]?.reading?.(input, egfr) ?? null;
  const anySurprise = [...raising.slice(0, 2), ...lowering.slice(0, 2)].some((f) => surprisingNote(f, readingOf(f)) !== null);
  const cards = [...factors].sort((a, b) => Math.abs(b.contribution ?? 0) - Math.abs(a.contribution ?? 0));
  const questions = Array.from(
    new Set(
      cards
        .filter((f) => {
          const reading = PLAIN_FACTORS[f.key ?? ""]?.reading?.(input, egfr);
          return f.direction === "increases_risk" || f.value === "Yes" || (reading && reading.status !== "normal");
        })
        .map((f) => PLAIN_FACTORS[f.key ?? ""]?.question)
        .filter((q): q is string => !!q),
    ),
  ).slice(0, 5);

  return (
    <div className="space-y-6">
      <AssessmentTabs assessmentId={assessment.assessment_id} />

      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Understand my results</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Your results in plain language</h1>
        <p className="mt-1 text-sm text-ink-500">
          What your numbers mean, what is in the usual range, and which values moved the model&apos;s estimate up or down.
        </p>
      </div>

      <MissingInputsNote prediction={prediction} />

      {risk?.note && <Alert title="Kidney failure range">{risk.note}</Alert>}

      {risk && (
        <Card className="rise-in">
          <CardHeader title={EVENT_PLAIN[risk.task].title} action={prediction.risk_level ? <RiskBadge level={prediction.risk_level} /> : undefined} />
          <div className="flex flex-col items-start gap-6 sm:flex-row sm:items-center">
            <PeopleGrid probability={risk.probability} label={EVENT_PLAIN[risk.task].people} />
            <div className="space-y-3 text-sm leading-relaxed text-ink-700">
              <p className="font-display text-3xl font-semibold text-ink-900">{formatRisk(risk.probability)}</p>
              <p>
                If 100 people had results like yours, <strong>{inHundred(risk.probability)}</strong> of them would{" "}
                {EVENT_PLAIN[risk.task].sentence}, according to the model.
              </p>
              {risk.typical_probability !== undefined && (
                <p className="text-ink-500">
                  For a typical patient the model learned from, it is {inHundred(risk.typical_probability)} in 100 (
                  {formatRisk(risk.typical_probability)}).
                </p>
              )}
              {explained && (raising.length > 0 || lowering.length > 0) && (
                <p className="flex items-start gap-2 rounded-lg bg-forest-50/60 p-3">
                  <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-forest-600" />
                  <span>
                    {raising.length > 0 && <>Your estimate was raised most by your <strong>{listNames(raising.slice(0, 2))}</strong>. </>}
                    {lowering.length > 0 && <>It was lowered most by your <strong>{listNames(lowering.slice(0, 2))}</strong>. </>}
                    {anySurprise && <>Some of these may seem surprising; the note on each value below explains why.</>}
                  </span>
                </p>
              )}
            </div>
          </div>
        </Card>
      )}

      {risk && explained && (
        <Card className="rise-in">
          <CardHeader
            title="What moved your estimate"
            subtitle="Starting from a typical patient, each of your values pushes the estimate up or down (SHAP explanation)."
          />
          <ShapWaterfall factors={factors} typical={risk.typical_probability as number} final={risk.probability} />
        </Card>
      )}

      <div className="rise-in">
        <h2 className="font-display text-lg font-semibold text-ink-900">Your values, explained</h2>
        <p className="mt-0.5 text-sm text-ink-500">Ordered by how much each one affected your estimate.</p>
      </div>
      <div className="stagger grid gap-4 lg:grid-cols-2">
        {cards.map((f) => {
          const plain = PLAIN_FACTORS[f.key ?? ""];
          if (!plain) return null;
          const reading = readingOf(f);
          const surprise = explained ? surprisingNote(f, reading) : null;
          const meaning = reading
            ? plain.meaning[reading.status]
            : f.value === "Yes"
              ? plain.meaning.yes
              : f.value === "No"
                ? plain.meaning.no
                : plain.meaning.info;
          const Icon = f.direction === "increases_risk" ? ArrowUpRight : f.direction === "decreases_risk" ? ArrowDownRight : Minus;
          return (
            <Card key={f.feature} padded className="p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-sm font-semibold text-ink-800">{plain.name}</p>
                  {plain.medicalName && <p className="text-xs text-ink-400">{plain.medicalName}</p>}
                </div>
                <div className="text-right">
                  <p className="text-lg font-bold text-ink-900">
                    {f.value}
                    {f.unit && typeof f.value === "number" && <span className="ml-1 text-xs font-medium text-ink-400">{f.unit}</span>}
                  </p>
                  {reading && <StatusChip status={reading.status} />}
                </div>
              </div>
              {reading && <RangeBar reading={reading} />}
              <p className="mt-3 text-sm leading-relaxed text-ink-600">{plain.what}</p>
              {meaning && (
                <p className="mt-2 text-sm leading-relaxed text-ink-800">
                  <strong>Your result: </strong>
                  {meaning}
                </p>
              )}
              {explained && (
                <p
                  className={cn(
                    "mt-3 flex items-start gap-2 rounded-lg p-2.5 text-xs leading-relaxed",
                    f.direction === "increases_risk" ? "bg-clay-50 text-clay-700" : f.direction === "decreases_risk" ? "bg-forest-50 text-forest-700" : "bg-ink-50 text-ink-600",
                  )}
                >
                  <Icon className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  {effectText(f)}
                </p>
              )}
              {surprise && (
                <p className="mt-2 flex items-start gap-2 rounded-lg bg-amber-50 p-2.5 text-xs leading-relaxed text-amber-800 dark:bg-amber-900/30 dark:text-amber-200">
                  <HelpCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  {surprise}
                </p>
              )}
            </Card>
          );
        })}
      </div>

      <Card className="rise-in">
        <CardHeader title="Questions you could ask your doctor" />
        <ul className="space-y-2.5">
          {[...questions, GENERAL_QUESTION].map((q) => (
            <li key={q} className="flex items-start gap-2.5 text-sm text-ink-700">
              <MessageCircleQuestion className="mt-0.5 h-4 w-4 shrink-0 text-forest-600" />
              {q}
            </li>
          ))}
        </ul>
      </Card>

      <Card className="rise-in">
        <CardHeader title="About this explanation" />
        <Accordion>
          <AccordionItem title="How does the explanation work?" defaultOpen>
            It uses a method called SHAP (SHapley Additive exPlanations). The starting point is the estimated chance for a typical
            patient the model learned from (the middle value of each test, and no diabetes, high blood pressure or heart disease).
            Your values are then swapped in, in every possible order, and the model is rerun each time. Each value&apos;s push is its
            average effect across all of those orders, so the pushes add up exactly to the difference between the typical patient
            and you.
          </AccordionItem>
          <AccordionItem title="Does a value that raises my estimate cause kidney disease?">
            Not necessarily. The model learned patterns from hospital records: values that often came before kidney problems in other
            patients. A value can raise the estimate because it is a warning sign rather than a cause. Only a doctor can judge what it
            means for you.
          </AccordionItem>
          <AccordionItem title="Where did the model learn this from?">
            From {METRICS.cohort.description.charAt(0).toLowerCase() + METRICS.cohort.description.slice(1)} ({METRICS.cohort.patients.toLocaleString()} patients). The patients were hospital
            patients, so the estimate may be less accurate for people who are generally healthy.
          </AccordionItem>
          <AccordionItem title="What are the usual ranges based on?">
            They are common adult reference ranges. Every laboratory uses slightly different ranges, so the range printed on your
            own lab report is the one to go by.
          </AccordionItem>
        </Accordion>
        <p className="mt-3 flex items-start gap-2 text-xs text-ink-400">
          <HelpCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          Values you did not enter (listed above, if any) are left out of the explanation.
        </p>
      </Card>

      <Disclaimer />
    </div>
  );
}
