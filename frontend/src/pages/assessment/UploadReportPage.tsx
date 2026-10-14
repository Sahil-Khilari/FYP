import { useCallback, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, FileEdit, FileText, Loader2, UploadCloud } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { paths } from "../../routes/paths";
import { cn } from "../../utils/cn";

type Step = "idle" | "uploaded" | "reading" | "extracting" | "validating" | "ready";

const STEP_LABELS: { key: Step; label: string }[] = [
  { key: "uploaded", label: "Report uploaded" },
  { key: "reading", label: "Reading report" },
  { key: "extracting", label: "Extracting medical parameters" },
  { key: "validating", label: "Validating extracted values" },
  { key: "ready", label: "Ready for review" },
];

export function UploadReportPage() {
  const [step, setStep] = useState<Step>("idle");
  const [fileName, setFileName] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  // Purely a visual sequence for this static UI pass -- no file is actually
  // read or sent anywhere.
  const playProcessingAnimation = useCallback((name: string) => {
    setFileName(name);
    setStep("uploaded");
    setTimeout(() => setStep("reading"), 500);
    setTimeout(() => setStep("extracting"), 1100);
    setTimeout(() => setStep("validating"), 1800);
    setTimeout(() => setStep("ready"), 2400);
  }, []);

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files?.[0];
    if (file) playProcessingAnimation(file.name);
  }

  function handleBrowse(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) playProcessingAnimation(file.name);
    else playProcessingAnimation("lab-report.pdf");
  }

  const isProcessing = step !== "idle" && step !== "ready";

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">New Assessment</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Upload your medical report</h1>
        <p className="mt-1 text-sm text-ink-500">
          We&apos;ll extract relevant kidney health values using OCR. You&apos;ll review and confirm everything before
          it&apos;s used for prediction.
        </p>
      </div>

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
            onDrop={handleDrop}
          >
            <div className="flex h-14 w-14 items-center justify-center rounded-full bg-forest-50 text-forest-600">
              <UploadCloud className="h-7 w-7" />
            </div>
            <p className="text-sm font-semibold text-ink-800">Drag and drop your report here</p>
            <p className="text-xs text-ink-400">Supported formats: JPG, PNG, PDF (max 15MB)</p>
            <Button variant="outline" className="mt-2" onClick={() => inputRef.current?.click()}>
              or Browse Files
            </Button>
            <input ref={inputRef} type="file" accept=".jpg,.jpeg,.png,.pdf" className="hidden" onChange={handleBrowse} />
          </div>
        )}

        {isProcessing && (
          <div className="py-6">
            <div className="mb-6 flex items-center gap-3">
              <FileText className="h-8 w-8 text-forest-600" />
              <div>
                <p className="text-sm font-semibold text-ink-800">{fileName}</p>
                <p className="text-xs text-ink-400">Processing your report...</p>
              </div>
            </div>
            <ol className="space-y-3">
              {STEP_LABELS.map((s, idx) => {
                const currentIdx = STEP_LABELS.findIndex((x) => x.key === step);
                const state = idx < currentIdx ? "done" : idx === currentIdx ? "active" : "pending";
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

        {step === "ready" && (
          <div className="soft-pop flex flex-col items-center py-8 text-center">
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-forest-50 text-forest-600">
              <CheckCircle2 className="h-6 w-6" />
            </div>
            <p className="text-sm font-semibold text-ink-800">Extraction complete</p>
            <p className="mt-1 text-sm text-ink-500">Review the extracted values before we run your assessment.</p>
            <Link to={paths.ocrReview}>
              <Button className="mt-5">Review Extracted Values</Button>
            </Link>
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
