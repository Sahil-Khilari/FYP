import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { CheckCircle2, FileEdit, FileText, Loader2, UploadCloud } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Alert } from "../../components/ui/Feedback";
import { api, errorMessage } from "../../api/client";
import { saveDraft } from "../../data/reportDraft";
import type { ReportExtraction } from "../../types";
import { paths } from "../../routes/paths";
import { cn } from "../../utils/cn";

type Step = "idle" | "uploading" | "reading" | "ready";
const MAX_BYTES = 15 * 1024 * 1024;
const ACCEPTED = /\.(pdf|png|jpe?g|webp)$/i;

const STEPS: { key: Exclude<Step, "idle">; label: string }[] = [
  { key: "uploading", label: "Uploading report" },
  { key: "reading", label: "Reading the report and finding test results" },
  { key: "ready", label: "Ready for review" },
];

export function UploadReportPage() {
  const [step, setStep] = useState<Step>("idle");
  const [fileName, setFileName] = useState<string | null>(null);
  const [result, setResult] = useState<ReportExtraction | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  async function upload(file: File) {
    setError(null);
    if (!ACCEPTED.test(file.name)) return setError("Upload a PDF, JPG or PNG file.");
    if (file.size > MAX_BYTES) return setError("The file is larger than 15 MB.");
    setFileName(file.name);
    setStep("uploading");
    const form = new FormData();
    form.append("file", file);
    // The request is sent at once; "reading" is shown as soon as the upload is under way.
    const timer = window.setTimeout(() => setStep("reading"), 400);
    try {
      const extraction = await api<ReportExtraction>("/reports/extract", { form });
      window.clearTimeout(timer);
      saveDraft({ fileName: file.name, extraction });
      setResult(extraction);
      setStep("ready");
    } catch (e) {
      window.clearTimeout(timer);
      setError(errorMessage(e));
      setStep("idle");
    }
  }

  const busy = step === "uploading" || step === "reading";
  const current = STEPS.findIndex((s) => s.key === step);

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">New Assessment</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Upload your medical report</h1>
        <p className="mt-1 text-sm text-ink-500">
          RenalSense reads the kidney-related results from your lab report (text PDFs directly, photos and scans with OCR). You
          review and confirm every value before it is used. The file itself is not stored.
        </p>
      </div>

      {error && <Alert title="The report could not be read">{error}</Alert>}

      <Card className="rise-in">
        {step === "idle" && (
          <div
            className={cn(
              "flex flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed px-6 py-16 text-center transition-colors",
              dragActive ? "border-forest-400 bg-forest-50/50 dark:bg-forest-500/10" : "border-ink-300",
            )}
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragActive(false);
              const file = e.dataTransfer.files?.[0];
              if (file) void upload(file);
            }}
          >
            <div className="flex h-14 w-14 items-center justify-center rounded-full bg-forest-50 text-forest-600">
              <UploadCloud className="h-7 w-7" />
            </div>
            <p className="text-sm font-semibold text-ink-800">Drag and drop your report here</p>
            <p className="text-xs text-ink-400">PDF, JPG or PNG, up to 15 MB</p>
            <Button variant="outline" className="mt-2" onClick={() => inputRef.current?.click()}>
              or Browse Files
            </Button>
            <input
              ref={inputRef}
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp"
              className="hidden"
              data-testid="report-file"
              onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = "";
                if (file) void upload(file);
              }}
            />
          </div>
        )}

        {busy && (
          <div className="py-6">
            <div className="mb-6 flex items-center gap-3">
              <FileText className="h-8 w-8 text-forest-600" />
              <div>
                <p className="text-sm font-semibold text-ink-800">{fileName}</p>
                <p className="text-xs text-ink-400">Photos can take a few seconds to read.</p>
              </div>
            </div>
            <ol className="space-y-3">
              {STEPS.map((s, idx) => {
                const state = idx < current ? "done" : idx === current ? "active" : "pending";
                return (
                  <li key={s.key} className="flex items-center gap-3 text-sm">
                    {state === "done" && <CheckCircle2 className="h-4 w-4 text-forest-600" />}
                    {state === "active" && <Loader2 className="h-4 w-4 animate-spin text-forest-600" />}
                    {state === "pending" && <span className="h-4 w-4 rounded-full border-2 border-ink-200" />}
                    <span className={state === "pending" ? "text-ink-400" : "font-medium text-ink-700"}>{s.label}</span>
                  </li>
                );
              })}
            </ol>
          </div>
        )}

        {step === "ready" && result && (
          <div className="soft-pop flex flex-col items-center py-8 text-center">
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-forest-50 text-forest-600">
              <CheckCircle2 className="h-6 w-6" />
            </div>
            <p className="text-sm font-semibold text-ink-800">
              {result.fields.length > 0
                ? `Found ${result.fields.length} value${result.fields.length > 1 ? "s" : ""} in ${fileName}`
                : `No test results were recognised in ${fileName}`}
            </p>
            <p className="mt-1 max-w-md text-sm text-ink-500">
              {result.fields.length > 0
                ? "Check each value against your report before running the assessment."
                : "You can still add the values yourself on the next page, or enter them manually."}
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-2">
              <Button onClick={() => navigate(paths.ocrReview)}>Review Extracted Values</Button>
              <Button variant="outline" onClick={() => setStep("idle")}>
                Upload a different file
              </Button>
            </div>
          </div>
        )}
      </Card>

      {step === "idle" && (
        <Link to={paths.manualEntry} className="flex items-center justify-center gap-1.5 text-sm font-medium text-ink-500 hover:text-ink-700">
          <FileEdit className="h-4 w-4" /> Enter Values Manually Instead
        </Link>
      )}
    </div>
  );
}
