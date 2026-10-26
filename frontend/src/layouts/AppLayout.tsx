import { Suspense, useEffect } from "react";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { Sidebar } from "../components/layout/Sidebar";
import { Topbar } from "../components/layout/Topbar";
import { Button } from "../components/ui/Button";
import { Alert } from "../components/ui/Feedback";
import { PageLoader } from "../components/ui/PageLoader";
import { useAuth } from "../auth/session";
import { loadAssessments, useAssessmentsState } from "../data/assessmentStore";
import { paths } from "../routes/paths";

/** Pages for signed-in users: redirects to the login page otherwise, and loads the user's assessments first. */
export function AppLayout() {
  const { status } = useAuth();
  const assessments = useAssessmentsState();
  const location = useLocation();

  useEffect(() => {
    if (status === "signed_in" && assessments.status === "idle") void loadAssessments();
  }, [status, assessments.status]);

  if (status === "loading") return <PageLoader />;
  if (status === "signed_out") return <Navigate to={paths.login} replace state={{ from: location.pathname }} />;

  return (
    <div className="flex min-h-screen bg-surface print:block">
      <div className="print:hidden">
        <Sidebar />
      </div>
      <div className="flex min-w-0 flex-1 flex-col">
        <div className="print:hidden">
          <Topbar />
        </div>
        <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8 print:p-0">
          <div className="mx-auto w-full max-w-6xl">
            {assessments.status === "ready" ? (
              <Suspense fallback={<PageLoader inline />}>
                <Outlet />
              </Suspense>
            ) : assessments.status === "error" ? (
              <Alert title="Your assessments could not be loaded">
                <p>{assessments.error}</p>
                <Button size="sm" variant="outline" className="mt-3" onClick={() => void loadAssessments()}>
                  Try again
                </Button>
              </Alert>
            ) : (
              <PageLoader inline />
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
