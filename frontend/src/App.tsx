import { lazy, Suspense, useLayoutEffect } from "react";
import { BrowserRouter, Route, Routes, useLocation, useNavigationType } from "react-router-dom";
import { PageLoader } from "./components/ui/PageLoader";
import { AppLayout } from "./layouts/AppLayout";
import { AuthLayout } from "./layouts/AuthLayout";
import { paths } from "./routes/paths";

// Pages are loaded when first opened, so the first visit downloads only what it shows.
const LandingPage = lazy(() => import("./pages/LandingPage").then((m) => ({ default: m.LandingPage })));
const LoginPage = lazy(() => import("./pages/auth/LoginPage").then((m) => ({ default: m.LoginPage })));
const SignupPage = lazy(() => import("./pages/auth/SignupPage").then((m) => ({ default: m.SignupPage })));
const ForgotPasswordPage = lazy(() => import("./pages/auth/ForgotPasswordPage").then((m) => ({ default: m.ForgotPasswordPage })));
const ResetPasswordPage = lazy(() => import("./pages/auth/ResetPasswordPage").then((m) => ({ default: m.ResetPasswordPage })));
const DashboardPage = lazy(() => import("./pages/dashboard/DashboardPage").then((m) => ({ default: m.DashboardPage })));
const ChooseInputMethodPage = lazy(() => import("./pages/assessment/ChooseInputMethodPage").then((m) => ({ default: m.ChooseInputMethodPage })));
const ManualEntryPage = lazy(() => import("./pages/assessment/ManualEntryPage").then((m) => ({ default: m.ManualEntryPage })));
const UploadReportPage = lazy(() => import("./pages/assessment/UploadReportPage").then((m) => ({ default: m.UploadReportPage })));
const ReviewConfirmPage = lazy(() => import("./pages/assessment/ReviewConfirmPage").then((m) => ({ default: m.ReviewConfirmPage })));
const PredictionPage = lazy(() => import("./pages/assessment/PredictionPage").then((m) => ({ default: m.PredictionPage })));
const ExplanationPage = lazy(() => import("./pages/assessment/ExplanationPage").then((m) => ({ default: m.ExplanationPage })));
const UnderstandPage = lazy(() => import("./pages/assessment/UnderstandPage").then((m) => ({ default: m.UnderstandPage })));
const RiskFactorsPage = lazy(() => import("./pages/assessment/RiskFactorsPage").then((m) => ({ default: m.RiskFactorsPage })));
const OutcomePage = lazy(() => import("./pages/assessment/OutcomePage").then((m) => ({ default: m.OutcomePage })));
const SummaryPage = lazy(() => import("./pages/assessment/SummaryPage").then((m) => ({ default: m.SummaryPage })));
const HistoryPage = lazy(() => import("./pages/history/HistoryPage").then((m) => ({ default: m.HistoryPage })));
const HistoryDetailPage = lazy(() => import("./pages/history/HistoryDetailPage").then((m) => ({ default: m.HistoryDetailPage })));
const ComparePage = lazy(() => import("./pages/history/ComparePage").then((m) => ({ default: m.ComparePage })));
const ProfilePage = lazy(() => import("./pages/profile/ProfilePage").then((m) => ({ default: m.ProfilePage })));
const SettingsPage = lazy(() => import("./pages/settings/SettingsPage").then((m) => ({ default: m.SettingsPage })));
const ModelPerformancePage = lazy(() => import("./pages/performance/ModelPerformancePage").then((m) => ({ default: m.ModelPerformancePage })));
const NotFoundPage = lazy(() => import("./pages/NotFoundPage").then((m) => ({ default: m.NotFoundPage })));

/** Opens each new page at the top; Back and Forward keep the browser's own scroll position. */
function ScrollToTop() {
  const { pathname } = useLocation();
  const navigationType = useNavigationType();
  useLayoutEffect(() => {
    if (navigationType !== "POP") window.scrollTo(0, 0);
  }, [pathname, navigationType]);
  return null;
}

// The landing and account pages are public; every page inside AppLayout needs a signed-in
// user. Accounts, assessments and the model results come from the RenalSense server
// (backend/), which runs the trained models and keeps everything in its database.
export default function App() {
  return (
    <BrowserRouter>
      <ScrollToTop />
      <Suspense fallback={<PageLoader />}>
      <Routes>
        <Route path={paths.landing} element={<LandingPage />} />

        <Route element={<AuthLayout />}>
          <Route path={paths.login} element={<LoginPage />} />
          <Route path={paths.signup} element={<SignupPage />} />
          <Route path={paths.forgotPassword} element={<ForgotPasswordPage />} />
          <Route path={paths.resetPassword} element={<ResetPasswordPage />} />
        </Route>

        <Route element={<AppLayout />}>
          <Route path={paths.dashboard} element={<DashboardPage />} />

          <Route path={paths.newAssessment} element={<ChooseInputMethodPage />} />
          <Route path={paths.manualEntry} element={<ManualEntryPage />} />
          <Route path={paths.uploadReport} element={<UploadReportPage />} />
          <Route path={paths.ocrReview} element={<ReviewConfirmPage />} />

          <Route path="/assessments/:assessmentId/prediction" element={<PredictionPage />} />
          <Route path="/assessments/:assessmentId/understand" element={<UnderstandPage />} />
          <Route path="/assessments/:assessmentId/explanation" element={<ExplanationPage />} />
          <Route path="/assessments/:assessmentId/risk-factors" element={<RiskFactorsPage />} />
          <Route path="/assessments/:assessmentId/outcome" element={<OutcomePage />} />
          <Route path="/assessments/:assessmentId/summary" element={<SummaryPage />} />

          <Route path={paths.modelPerformance} element={<ModelPerformancePage />} />

          <Route path={paths.history} element={<HistoryPage />} />
          <Route path="/history/compare/:idA/:idB" element={<ComparePage />} />
          <Route path="/history/:assessmentId" element={<HistoryDetailPage />} />

          <Route path={paths.profile} element={<ProfilePage />} />
          <Route path={paths.settings} element={<SettingsPage />} />
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
