import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, FileEdit, FileScan, GitCompareArrows } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { RiskBadge } from "../../components/medical/RiskBadge";
import { EgfrTrendChart } from "../../components/charts/EgfrTrendChart";
import { ExampleBadge } from "../../components/medical/ModelCards";
import { useAssessments } from "../../data/assessmentStore";
import { paths } from "../../routes/paths";
import { formatDate } from "../../utils/format";

export function HistoryPage() {
  const assessments = useAssessments();
  const [selected, setSelected] = useState<string[]>([]);
  const navigate = useNavigate();

  function toggleSelected(id: string) {
    setSelected((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length < 2) return [...prev, id];
      return [prev[1], id]; // keep it to the 2 most recently clicked
    });
  }

  return (
    <div className="space-y-6">
      <div className="rise-in flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Assessment History</p>
          <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Your Assessment History</h1>
          <p className="mt-1 text-sm text-ink-500">Every assessment saved in this browser, newest first, followed by the built-in example patients.</p>
        </div>
        {assessments.length > 1 && (
          <Button
            variant="outline"
            icon={<GitCompareArrows className="h-4 w-4" />}
            disabled={selected.length !== 2}
            onClick={() => selected.length === 2 && navigate(paths.compare(selected[0], selected[1]))}
          >
            Compare Selected {selected.length > 0 && `(${selected.length}/2)`}
          </Button>
        )}
      </div>

      <Card className="rise-in">
        <CardHeader title="eGFR Trend" subtitle="Tracked across all of your assessments over time." />
        <EgfrTrendChart assessments={assessments} />
      </Card>

      <Card padded={false} className="rise-in">
        {assessments.length > 1 && (
          <p className="border-b border-ink-100 px-5 py-2.5 text-xs text-ink-400 sm:px-6">
            Select two assessments below to compare them side by side.
          </p>
        )}
        <div className="overflow-x-auto">
          <table className="w-full min-w-[880px] text-left text-sm">
            <thead>
              <tr className="border-b border-ink-100 text-xs font-semibold uppercase tracking-wide text-ink-400">
                {assessments.length > 1 && <th className="px-5 py-3 sm:px-6" />}
                <th className={assessments.length > 1 ? "px-3 py-3" : "px-5 py-3 sm:px-6"}>Date</th>
                <th className="px-3 py-3">Assessment ID</th>
                <th className="px-3 py-3">Input Source</th>
                <th className="px-3 py-3">CKD Stage</th>
                <th className="px-3 py-3">eGFR</th>
                <th className="px-3 py-3">Creatinine</th>
                <th className="px-3 py-3">Risk Level</th>
                <th className="px-3 py-3">1-Year Risk</th>
                <th className="px-3 py-3 text-right sm:pr-6">View</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-ink-100">
              {assessments.map((a) => {
                const isSelected = selected.includes(a.assessment_id);
                return (
                  <tr key={a.assessment_id} className={isSelected ? "bg-forest-50/50" : "hover:bg-ink-50"}>
                    {assessments.length > 1 && (
                      <td className="px-5 py-3.5 sm:px-6">
                        <input
                          type="checkbox"
                          checked={isSelected}
                          onChange={() => toggleSelected(a.assessment_id)}
                          aria-label={`Select assessment from ${formatDate(a.created_at)} to compare`}
                          className="h-4 w-4 rounded border-ink-300 accent-forest-600"
                        />
                      </td>
                    )}
                    <td className={`whitespace-nowrap py-3.5 text-ink-700 ${assessments.length > 1 ? "px-3" : "px-5 sm:px-6"}`}>
                      {formatDate(a.created_at)}
                    </td>
                    <td className="whitespace-nowrap px-3 py-3.5 font-mono text-xs text-ink-400">
                      <span className="inline-flex items-center gap-2">
                        {a.assessment_id}
                        {a.is_example && <ExampleBadge />}
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3.5">
                      <span className="inline-flex items-center gap-1.5 text-xs font-medium text-ink-600">
                        {a.input_source === "manual" ? <FileEdit className="h-3.5 w-3.5" /> : <FileScan className="h-3.5 w-3.5" />}
                        {a.input_source === "manual" ? "Manual" : "OCR"}
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3.5 font-semibold text-ink-800">Stage {a.prediction.stage}</td>
                    <td className="whitespace-nowrap px-3 py-3.5 text-ink-600">{a.prediction.egfr ?? "--"}</td>
                    <td className="whitespace-nowrap px-3 py-3.5 text-ink-600">{a.prediction.creatinine ?? "--"}</td>
                    <td className="whitespace-nowrap px-3 py-3.5">{a.prediction.risk_level ? <RiskBadge level={a.prediction.risk_level} /> : "--"}</td>
                    <td className="whitespace-nowrap px-3 py-3.5 text-ink-600">
                      {a.prediction.risk ? `${(a.prediction.risk.probability * 100).toFixed(1)}%` : "--"}
                    </td>
                    <td className="whitespace-nowrap px-3 py-3.5 text-right sm:pr-6">
                      <Link
                        to={paths.historyDetail(a.assessment_id)}
                        className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-forest-600 hover:bg-forest-50"
                      >
                        <Eye className="h-3.5 w-3.5" /> View
                      </Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
