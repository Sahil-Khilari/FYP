import { Navigate, useParams } from "react-router-dom";
import { paths } from "../../routes/paths";

// A historical assessment is rendered by the exact same
// prediction/explanation/risk-factors/outcome/summary pages used right
// after creation — there is only one representation of an assessment's
// result, so opening it from history cannot drift from the original.
export function HistoryDetailPage() {
  const { assessmentId } = useParams<{ assessmentId: string }>();
  if (!assessmentId) return <Navigate to={paths.history} replace />;
  return <Navigate to={paths.summary(assessmentId)} replace />;
}
