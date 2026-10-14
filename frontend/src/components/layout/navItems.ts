import {
  LayoutDashboard,
  FilePlus2,
  Upload,
  Activity,
  BookOpenText,
  BarChart3,
  HeartPulse,
  History,
  UserRound,
  Settings,
  Gauge,
  type LucideIcon,
} from "lucide-react";
import { paths } from "../../routes/paths";

export interface NavItem {
  label: string;
  to: string;
  icon: LucideIcon;
}

export const primaryNavItems: NavItem[] = [
  { label: "Dashboard", to: paths.dashboard, icon: LayoutDashboard },
  { label: "New Assessment", to: paths.newAssessment, icon: FilePlus2 },
  { label: "Upload Report", to: paths.uploadReport, icon: Upload },
  { label: "Assessment History", to: paths.history, icon: History },
  { label: "Model Performance", to: paths.modelPerformance, icon: Gauge },
];

export const insightsNavHint: NavItem[] = [
  { label: "Prediction", to: "", icon: Activity },
  { label: "Explanation", to: "", icon: BookOpenText },
  { label: "Risk Factors", to: "", icon: BarChart3 },
  { label: "Outcome", to: "", icon: HeartPulse },
];

export const accountNavItems: NavItem[] = [
  { label: "Profile", to: paths.profile, icon: UserRound },
  { label: "Settings", to: paths.settings, icon: Settings },
];
