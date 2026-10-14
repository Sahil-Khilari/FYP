export const paths = {
  landing: "/",
  login: "/login",
  signup: "/signup",
  forgotPassword: "/forgot-password",

  dashboard: "/dashboard",
  newAssessment: "/assessment/new",
  manualEntry: "/assessment/new/manual",
  uploadReport: "/assessment/new/upload",
  ocrReview: "/assessment/new/review",

  prediction: (id: string) => `/assessments/${id}/prediction`,
  explanation: (id: string) => `/assessments/${id}/explanation`,
  riskFactors: (id: string) => `/assessments/${id}/risk-factors`,
  outcome: (id: string) => `/assessments/${id}/outcome`,
  summary: (id: string) => `/assessments/${id}/summary`,

  modelPerformance: "/model-performance",

  history: "/history",
  historyDetail: (id: string) => `/history/${id}`,
  compare: (idA: string, idB: string) => `/history/compare/${idA}/${idB}`,

  profile: "/profile",
  settings: "/settings",
} as const;
