// Fictional demo applicants and applications (used by the seed and the case-study report).
import type { ApplicationInput } from "../lib/decision-engine";

export const APPLICANTS = [
  { name: "عبدالرحمن (تجريبي)", email: "applicant@wafi.demo" },
  { name: "نوف (تجريبية)", email: "nouf@wafi.demo" },
  { name: "سلطان (تجريبي)", email: "sultan@wafi.demo" },
];

// [applicant index, input] — covers every rule of the decision table
export const CASES: [number, ApplicationInput][] = [
  [0, { income: 15_000, obligations: 1_000, serviceMonths: 36, sector: "gov", amount: 96_000, termMonths: 60 }], // approved
  [1, { income: 22_000, obligations: 2_500, serviceMonths: 50, sector: "private", amount: 150_000, termMonths: 60 }], // approved
  [2, { income: 9_000, obligations: 0, serviceMonths: 0, sector: "retired", amount: 72_000, termMonths: 48 }], // approved (retired)
  [0, { income: 2_800, obligations: 0, serviceMonths: 24, sector: "private", amount: 20_000, termMonths: 36 }], // rule 1
  [1, { income: 11_000, obligations: 500, serviceMonths: 4, sector: "private", amount: 60_000, termMonths: 48 }], // rule 2
  [2, { income: 9_000, obligations: 1_800, serviceMonths: 30, sector: "gov", amount: 120_000, termMonths: 60 }], // rule 3
  [0, { income: 15_000, obligations: 1_000, serviceMonths: 40, sector: "gov", amount: 180_000, termMonths: 60 }], // rule 4
  [1, { income: 18_000, obligations: 1_200, serviceMonths: 8, sector: "private", amount: 100_000, termMonths: 60 }], // rule 5
  [2, { income: 7_000, obligations: 300, serviceMonths: 0, sector: "retired", amount: 70_000, termMonths: 60 }], // rule 3 (retired)
  [0, { income: 12_500, obligations: 900, serviceMonths: 9, sector: "gov", amount: 80_000, termMonths: 48 }], // rule 5
];

