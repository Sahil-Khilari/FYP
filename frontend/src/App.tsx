import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppLayout } from "./layouts/AppLayout";
import { AuthLayout } from "./layouts/AuthLayout";
import { paths } from "./routes/paths";

import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/auth/LoginPage";
import { SignupPage } from "./pages/auth/SignupPage";
import { ForgotPasswordPage } from "./pages/auth/ForgotPasswordPage";

import { DashboardPage } from "./pages/dashboard/DashboardPage";
import { ChooseInputMethodPage } from "./pages/assessment/ChooseInputMethodPage";
import { ManualEntryPage } from "./pages/assessment/ManualEntryPage";
import { UploadReportPage } from "./pages/assessment/UploadReportPage";
import { ReviewConfirmPage } from "./pages/assessment/ReviewConfirmPage";
import { PredictionPage } from "./pages/assessment/PredictionPage";
import { ExplanationPage } from "./pages/assessment/ExplanationPage";
import { RiskFactorsPage } from "./pages/assessment/RiskFactorsPage";
import { OutcomePage } from "./pages/assessment/OutcomePage";
import { SummaryPage } from "./pages/assessment/SummaryPage";
import { HistoryPage } from "./pages/history/HistoryPage";
import { HistoryDetailPage } from "./pages/history/HistoryDetailPage";
import { ComparePage } from "./pages/history/ComparePage";
import { ProfilePage } from "./pages/profile/ProfilePage";
import { SettingsPage } from "./pages/settings/SettingsPage";
import { ModelPerformancePage } from "./pages/performance/ModelPerformancePage";
import { NotFoundPage } from "./pages/NotFoundPage";

// Every route below is publicly reachable; there is no login or server.
// Assessments are computed in the browser by the trained models (src/model)
// and saved in this browser's storage (src/data/assessmentStore.ts).
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path={paths.landing} element={<LandingPage />} />

        <Route element={<AuthLayout />}>
          <Route path={paths.login} element={<LoginPage />} />
          <Route path={paths.signup} element={<SignupPage />} />
          <Route path={paths.forgotPassword} element={<ForgotPasswordPage />} />
        </Route>

        <Route element={<AppLayout />}>
          <Route path={paths.dashboard} element={<DashboardPage />} />

          <Route path={paths.newAssessment} element={<ChooseInputMethodPage />} />
          <Route path={paths.manualEntry} element={<ManualEntryPage />} />
          <Route path={paths.uploadReport} element={<UploadReportPage />} />
          <Route path={paths.ocrReview} element={<ReviewConfirmPage />} />

          <Route path="/assessments/:assessmentId/prediction" element={<PredictionPage />} />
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
    </BrowserRouter>
  );
}
