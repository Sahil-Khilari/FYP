import { Link } from "react-router-dom";
import { FileEdit, ScanLine, ArrowRight } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { paths } from "../../routes/paths";

export function ChooseInputMethodPage() {
  return (
    <div className="mx-auto max-w-3xl">
      <div className="rise-in mb-8 text-center">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">New Assessment</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">How would you like to provide your medical information?</h1>
        <p className="mt-2 text-sm text-ink-500">
          Uploaded values will be extracted automatically and always reviewed by you before prediction.
        </p>
      </div>

      <div className="stagger grid gap-5 sm:grid-cols-2">
        <Link to={paths.manualEntry} className="text-left">
          <Card className="hover-lift h-full">
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-forest-50 text-forest-600">
              <FileEdit className="h-5 w-5" />
            </div>
            <h3 className="font-display mt-4 text-base font-semibold text-ink-900">Enter Values Manually</h3>
            <p className="mt-1.5 text-sm leading-relaxed text-ink-500">
              Enter laboratory and clinical values yourself using a structured form with guidance for every field.
            </p>
            <span className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-forest-600">
              Continue <ArrowRight className="h-4 w-4" />
            </span>
          </Card>
        </Link>

        <Link to={paths.uploadReport} className="text-left">
          <Card className="hover-lift h-full">
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-clay-50 text-clay-600">
              <ScanLine className="h-5 w-5" />
            </div>
            <h3 className="font-display mt-4 text-base font-semibold text-ink-900">Upload Medical Report</h3>
            <p className="mt-1.5 text-sm leading-relaxed text-ink-500">
              Upload an image or PDF of your lab report and extract values automatically using OCR.
            </p>
            <span className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-clay-600">
              Continue <ArrowRight className="h-4 w-4" />
            </span>
          </Card>
        </Link>
      </div>
    </div>
  );
}
