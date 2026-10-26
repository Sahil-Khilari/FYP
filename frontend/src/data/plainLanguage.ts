import type { AssessmentInput, FeatureImportance, ValueStatus } from "../types";

// Plain-language descriptions of every value the models use, for patients without a
// medical background: what the test is, the usual adult range, what a result outside it
// can mean, and a question worth asking a doctor. Ranges are common adult reference
// ranges; laboratories differ slightly, so the range printed on a lab report wins.

export interface Reading {
  /** Number placed on the range bar. */
  value: number;
  status: ValueStatus;
  /** Usual range shown on the bar, and the bar's ends. */
  normal: [number, number];
  scale: [number, number];
  rangeText: string;
}

export interface PlainFactor {
  name: string;
  medicalName?: string;
  what: string;
  reading?: (input: AssessmentInput, egfr: number) => Reading | null;
  meaning: Partial<Record<ValueStatus | "yes" | "no" | "info", string>>;
  question?: string;
}

const has = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

function band(value: number, low: number, high: number): ValueStatus {
  return value < low ? "low" : value > high ? "high" : "normal";
}

function hemoglobinRange(gender: AssessmentInput["gender"]): [number, number] {
  if (gender === "female") return [12, 15.5];
  if (gender === "male") return [13.5, 17.5];
  return [12, 17.5];
}

export const PLAIN_FACTORS: Record<string, PlainFactor> = {
  egfr: {
    name: "Kidney filtering rate",
    medicalName: "eGFR",
    what:
      "eGFR (estimated glomerular filtration rate) estimates how much blood your kidneys clean every minute. It is worked out from creatinine, a waste product made by your muscles, together with your age and sex. Higher is better.",
    reading: (_i, egfr) => ({
      value: egfr,
      status: egfr >= 90 ? "normal" : egfr >= 60 ? "borderline" : "low",
      normal: [90, 120],
      scale: [0, 120],
      rangeText: "90 or more",
    }),
    meaning: {
      normal: "Your kidneys are filtering your blood at a normal rate.",
      borderline:
        "This is a little below the usual range. It is common as people get older and is not kidney disease on its own unless there are other signs of kidney damage.",
      low: "Your kidneys are filtering less blood than they should. If eGFR stays below 60 for three months or more, this meets the definition of chronic kidney disease.",
    },
    question: "Should my kidney function be tested again in about 3 months to confirm this result?",
  },
  bun: {
    name: "Urea (a waste product)",
    medicalName: "Blood urea nitrogen (BUN)",
    what: "Urea is a waste product made when your body breaks down protein. Healthy kidneys remove it from the blood into the urine.",
    reading: (i) => {
      const v = has(i.bloodUrea) ? i.bloodUrea : has(i.urea) ? i.urea / 2.14 : null;
      if (v === null) return null;
      return { value: v, status: band(v, 7, 20), normal: [7, 20], scale: [0, 80], rangeText: "7-20 mg/dL" };
    },
    meaning: {
      low: "A little lower than usual. This is rarely a concern and can come from a low-protein diet or drinking plenty of fluids.",
      normal: "Your urea level is in the usual range.",
      high: "Higher than usual. Urea can build up when the kidneys are not filtering well, but it also rises with dehydration, a high-protein diet, bleeding in the gut or some medicines.",
    },
    question: "Could my urea level be affected by how much I drink, my diet or my medicines?",
  },
  albumin: {
    name: "Blood protein",
    medicalName: "Albumin",
    what: "Albumin is the main protein in your blood. It helps keep fluid inside your blood vessels and carries vitamins and medicines around the body.",
    reading: (i) =>
      has(i.albumin) ? { value: i.albumin, status: band(i.albumin, 3.5, 5), normal: [3.5, 5], scale: [1.5, 6], rangeText: "3.5-5.0 g/dL" } : null,
    meaning: {
      low: "Lower than usual. Low albumin can happen when damaged kidneys leak protein into the urine, with poor nutrition, or during other illness.",
      normal: "Your blood protein level is in the usual range.",
      high: "Slightly higher than usual, which is most often caused by not drinking enough fluid.",
    },
    question: "Should my urine be checked for protein (a urine albumin-to-creatinine test)?",
  },
  sodium: {
    name: "Salt balance",
    medicalName: "Sodium",
    what: "Sodium is a salt in your blood. It controls how much water your body holds and helps your nerves and muscles work.",
    reading: (i) =>
      has(i.sodium) ? { value: i.sodium, status: band(i.sodium, 135, 145), normal: [135, 145], scale: [120, 160], rangeText: "135-145 mEq/L" } : null,
    meaning: {
      low: "Lower than usual. It can be caused by drinking a lot of water, some medicines (such as water tablets), or heart, liver or kidney problems.",
      normal: "Your sodium level is in the usual range.",
      high: "Higher than usual, most often because the body is short of water.",
    },
  },
  potassium: {
    name: "Potassium",
    medicalName: "Potassium",
    what: "Potassium is a mineral that your nerves and muscles, including your heart, need to work properly. The kidneys remove any extra.",
    reading: (i) =>
      has(i.potassium) ? { value: i.potassium, status: band(i.potassium, 3.5, 5), normal: [3.5, 5], scale: [2, 7], rangeText: "3.5-5.0 mEq/L" } : null,
    meaning: {
      low: "Lower than usual. It can be caused by some medicines, vomiting or diarrhoea. Very low levels can affect the heart.",
      normal: "Your potassium level is in the usual range.",
      high: "Higher than usual. Potassium can build up when the kidneys are not removing enough of it. Very high levels can upset the heart rhythm and need prompt medical advice.",
    },
    question: "Do I need to change my diet or medicines because of my potassium level?",
  },
  hemoglobin: {
    name: "Red blood cells",
    medicalName: "Hemoglobin",
    what: "Hemoglobin is the protein in red blood cells that carries oxygen around your body. Low levels (anaemia) can make you feel tired and short of breath.",
    reading: (i) => {
      if (!has(i.hemoglobin)) return null;
      const [lo, hi] = hemoglobinRange(i.gender);
      return { value: i.hemoglobin, status: band(i.hemoglobin, lo, hi), normal: [lo, hi], scale: [6, 20], rangeText: `${lo}-${hi} g/dL` };
    },
    meaning: {
      low: "Lower than usual (anaemia). Kidneys make a hormone that tells the body to produce red blood cells, so anaemia is common in kidney disease. It can also come from low iron or blood loss.",
      normal: "Your hemoglobin is in the usual range.",
      high: "Higher than usual. This can happen with dehydration, smoking or some lung conditions.",
    },
    question: "Could I have anaemia related to my kidneys, and should my iron levels be checked?",
  },
  bp: {
    name: "Blood pressure",
    medicalName: "Systolic / diastolic blood pressure",
    what: "Blood pressure is the force of blood pushing on your artery walls. The top number (systolic) is the pressure when your heart beats; the bottom number (diastolic) is the pressure between beats.",
    reading: (i) => {
      if (!has(i.systolicBP)) return null;
      const s = i.systolicBP;
      const d = has(i.diastolicBP) ? i.diastolicBP : null;
      const status: ValueStatus =
        s < 90 || (d !== null && d < 60) ? "low" : s >= 130 || (d !== null && d >= 80) ? "high" : s >= 120 ? "borderline" : "normal";
      return { value: s, status, normal: [90, 120], scale: [70, 200], rangeText: "below 120/80 mmHg" };
    },
    meaning: {
      low: "Lower than usual. This can make you feel dizzy or faint, especially when standing up.",
      normal: "Your blood pressure is in the healthy range.",
      borderline: "Slightly raised. It is worth keeping an eye on, as it can rise over time.",
      high: "High. Over the years, high blood pressure damages the small blood vessels in the kidneys. Keeping it below about 130/80 helps protect them.",
    },
    question: "What blood pressure target should I aim for to protect my kidneys?",
  },
  bmi: {
    name: "Body weight for height",
    medicalName: "Body mass index (BMI)",
    what: "BMI compares your weight with your height. It is a rough guide to whether your weight is in a healthy range.",
    reading: (i) => {
      if (!has(i.weight) || !has(i.height)) return null;
      const v = i.weight / (i.height / 100) ** 2;
      const status: ValueStatus = v < 18.5 ? "low" : v < 25 ? "normal" : v < 30 ? "borderline" : "high";
      return { value: v, status, normal: [18.5, 24.9], scale: [12, 45], rangeText: "18.5-24.9 kg/m²" };
    },
    meaning: {
      low: "Below the healthy range (underweight).",
      normal: "Your weight is in the healthy range for your height.",
      borderline: "Above the healthy range (overweight). Extra weight makes the kidneys work harder and raises the chance of diabetes and high blood pressure.",
      high: "Well above the healthy range (obesity). This raises the chance of diabetes and high blood pressure, the two most common causes of kidney disease.",
    },
  },
  age: {
    name: "Age",
    what: "Kidney function slowly declines as we get older, so the chance of kidney disease rises with age.",
    meaning: { info: "Age cannot be changed, but it helps the model judge what is expected for you." },
  },
  diabetes: {
    name: "Diabetes",
    what: "Diabetes means blood sugar runs too high. Over many years, high blood sugar damages the tiny filters in the kidneys; it is the most common cause of kidney disease.",
    meaning: {
      yes: "You have diabetes. Keeping blood sugar on target is one of the best ways to protect your kidneys.",
      no: "You reported no diabetes.",
    },
    question: "Is my blood sugar control good enough to protect my kidneys?",
  },
  hypertension: {
    name: "High blood pressure (diagnosed)",
    medicalName: "Hypertension",
    what: "A diagnosis of high blood pressure. It is the second most common cause of kidney disease, and kidney disease can also raise blood pressure.",
    meaning: {
      yes: "You have been diagnosed with high blood pressure. Taking treatment as prescribed and checking it regularly helps protect your kidneys.",
      no: "You reported no high blood pressure diagnosis.",
    },
    question: "Are my blood pressure medicines also helping to protect my kidneys?",
  },
  cvd: {
    name: "Heart or blood vessel disease",
    medicalName: "Cardiovascular disease",
    what: "Conditions such as heart attack, heart failure or stroke. Heart and kidney disease often occur together because they share causes like high blood pressure and diabetes.",
    meaning: {
      yes: "You have heart or blood vessel disease. Your doctor may want to check your kidneys more often.",
      no: "You reported no heart or blood vessel disease.",
    },
  },
};

export const STATUS_LABEL: Record<ValueStatus, string> = {
  low: "Low",
  borderline: "Borderline",
  normal: "Normal",
  high: "High",
};

export const GENERAL_QUESTION = "Which of my medicines and supplements are safe for my kidneys?";

/**
 * A factor whose push goes the "wrong" way for a patient: an out-of-range result that
 * lowered the estimate, or an age below the typical patient's that raised it (and the
 * reverse). SHAP shows what the model learned from hospital records, not cause and
 * effect, and these cases need saying so.
 */
export function surprisingNote(f: FeatureImportance, reading: Reading | null): string | null {
  const name = PLAIN_FACTORS[f.key ?? ""]?.name.toLowerCase() ?? f.feature;
  if (reading && reading.status !== "normal" && f.direction === "decreases_risk") {
    return `This may seem surprising, and it does not mean this ${name} result is good for you. The model learned patterns from hospital records, not cause and effect: people with this kind of result were often already being treated for it, and their kidney results then changed less than expected.`;
  }
  if (f.key === "age" && typeof f.value === "number" && typeof f.typical_value === "number") {
    const younger = f.value < f.typical_value;
    if ((younger && f.direction === "increases_risk") || (!younger && f.direction === "decreases_risk")) {
      return `This may seem surprising. In the hospital records, ${younger ? "younger" : "older"} patients with kidney results like yours more often saw the outcome than ${younger ? "older" : "younger"} patients with the same results. It reflects a pattern in the records, not cause and effect.`;
    }
  }
  return null;
}

/** One sentence on how a factor moved the estimate (its SHAP value). */
export function effectText(f: FeatureImportance): string {
  const c = f.contribution ?? 0;
  if (f.direction === "increases_risk") return `Raised your estimate by ${Math.abs(c * 100).toFixed(1)} percentage points compared with a typical patient (${f.typical_value}).`;
  if (f.direction === "decreases_risk") return `Lowered your estimate by ${Math.abs(c * 100).toFixed(1)} percentage points compared with a typical patient (${f.typical_value}).`;
  return `Made little difference to your estimate (a typical patient: ${f.typical_value}).`;
}
