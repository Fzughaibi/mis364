import { describe, expect, it } from "vitest";
import { type ApplicationInput, computeMeasures, decide } from "@/lib/decision-engine";
import { findRule, fullTable, RULES, TREE, whatIf } from "@/lib/decision-model";
import { DEFAULT_RULES as R } from "@/lib/rules";
import { applicationSchema } from "@/lib/validation";

// 60 months at 5% flat: factor 1.25, installment = amount / 48
const BASE: ApplicationInput = { income: 15_000, obligations: 1_000, serviceMonths: 36, sector: "gov", amount: 96_000, termMonths: 60 };
const run = (patch: Partial<ApplicationInput> = {}) => decide({ ...BASE, ...patch }, R);

describe("calculations", () => {
  it("computes factor, installment and dbr", () => {
    const m = computeMeasures(BASE, R);
    expect(m.factor).toBe(1.25);
    expect(m.installment).toBe(2_000);
    expect(m.dbr).toBe(0.2);
  });
  it("computes the maximum installment and amount", () => {
    const m = computeMeasures(BASE, R);
    expect(m.maxInstallment).toBeCloseTo(0.3333 * 15_000 - 1_000, 2);
    expect(m.maxAmount).toBe(Math.floor((m.maxInstallment * 60) / 1.25 / 100) * 100);
  });
  it("handles zero income without dividing by zero", () => {
    const r = run({ income: 0 });
    expect(r.dbr).toBeNull();
    expect(r.status).toBe("rejected");
    expect(r.reasonCode).toBe("LOW_INCOME");
    expect(r.maxAmount).toBe(0);
  });
});

describe("one case per rule", () => {
  it("rule 1: low income is rejected", () => {
    expect(run({ income: 2_999 }).reasonCode).toBe("LOW_INCOME");
  });
  it("rule 2: short service is rejected (private needs 6 months, gov 3)", () => {
    expect(run({ sector: "private", serviceMonths: 5 }).reasonCode).toBe("SHORT_SERVICE");
    expect(run({ sector: "gov", serviceMonths: 2 }).reasonCode).toBe("SHORT_SERVICE");
    expect(run({ sector: "gov", serviceMonths: 3 }).reasonCode).not.toBe("SHORT_SERVICE");
  });
  it("rule 3: debt burden above the limit is rejected with the max amount", () => {
    const r = run({ amount: 300_000 });
    expect(r.status).toBe("rejected");
    expect(r.reasonCode).toBe("DBR_EXCEEDED");
    expect(r.message).toContain("أقصى مبلغ");
    expect(decide({ ...BASE, amount: r.maxAmount }, R).conditions.C3).toBe(true);
  });
  it("rule 4: debt burden in the last 3 points is reviewed", () => {
    const r = run({ amount: 180_000 }); // (1000 + 3750) / 15000 = 31.67%
    expect(r.status).toBe("review");
    expect(r.reasonCode).toBe("DBR_NEAR_LIMIT");
  });
  it("rule 5: service under 12 months is reviewed", () => {
    const r = run({ serviceMonths: 8 });
    expect(r.status).toBe("review");
    expect(r.reasonCode).toBe("SERVICE_UNDER_12");
  });
  it("rule 6: otherwise approved", () => {
    const r = run();
    expect(r.status).toBe("approved");
    expect(r.rule).toBe(6);
    expect(r.checks.every((c) => c.status === "pass")).toBe(true);
  });
});

describe("exact boundaries", () => {
  it("income exactly at the minimum passes", () => {
    expect(run({ income: 3_000, obligations: 0, amount: 10_000 }).conditions.C1).toBe(true);
  });
  it("dbr exactly 33.33% is within the limit", () => {
    // installment = amount / 48; (0 + 3333) / 10000 = 0.3333
    const r = run({ income: 10_000, obligations: 0, amount: 3_333 * 48 });
    expect(r.dbr).toBe(0.3333);
    expect(r.conditions.C3).toBe(true);
    expect(r.status).toBe("review");
    expect(run({ income: 10_000, obligations: 0, amount: 3_334 * 48 }).conditions.C3).toBe(false);
  });
  it("dbr exactly at limit minus margin is approved", () => {
    const r = run({ income: 10_000, obligations: 0, amount: 3_033 * 48 }); // 30.33%
    expect(r.conditions.C4).toBe(true);
    expect(r.status).toBe("approved");
  });
  it("service exactly 12 months is not reviewed", () => {
    expect(run({ serviceMonths: 12 }).status).toBe("approved");
  });
});

describe("retirees", () => {
  it("use the 25% limit and skip the service rules", () => {
    const r = run({ sector: "retired", serviceMonths: 0, amount: 96_000 }); // 20%
    expect(r.limit).toBe(0.25);
    expect(r.status).toBe("approved");
    const over = run({ sector: "retired", serviceMonths: 0, amount: 160_000 }); // (1000+3333)/15000 = 28.9%
    expect(over.reasonCode).toBe("DBR_EXCEEDED");
  });
});

describe("first-match order", () => {
  it("low income wins over every other failure", () => {
    const r = run({ income: 2_000, serviceMonths: 0, amount: 500_000 });
    expect(r.reasonCode).toBe("LOW_INCOME");
    expect(r.checks.filter((c) => c.status === "skipped")).toHaveLength(4);
  });
});

describe("decision table and tree", () => {
  it("full table has 32 columns and each matches exactly one rule", () => {
    const cols = fullTable();
    expect(cols).toHaveLength(32);
    cols.forEach((c) => expect(RULES.filter((r) => r.pattern.every((p, i) => p === "-" || (p === "Y") === Object.values(c.values)[i]))).toHaveLength(1));
  });
  it("engine rule equals table rule for every possible combination", () => {
    for (const c of fullTable().filter((x) => !x.impossible)) {
      const firstNo = TREE.find((t) => !c.values[t.cond]);
      expect(c.rule.number).toBe(firstNo ? firstNo.noRule : 6);
    }
  });
  it("findRule agrees with the engine", () => {
    for (const patch of [{ income: 1 }, { serviceMonths: 1 }, { amount: 400_000 }, { amount: 180_000 }, { serviceMonths: 7 }, {}]) {
      const r = run(patch);
      expect(findRule(r.conditions).number).toBe(r.rule);
    }
  });
  it("what-if gives an approval amount for near-limit cases", () => {
    const input = { ...BASE, amount: 180_000 };
    const r = decide(input, R);
    const [line] = whatIf(input, r, R);
    expect(line).toContain("يُقبل");
  });
});

describe("input validation", () => {
  it("rejects negative numbers and impossible terms", () => {
    expect(applicationSchema.safeParse({ ...BASE, obligations: -1 }).success).toBe(false);
    expect(applicationSchema.safeParse({ ...BASE, termMonths: 72 }).success).toBe(false);
    expect(applicationSchema.safeParse({ ...BASE, amount: 0 }).success).toBe(false);
    expect(applicationSchema.safeParse(BASE).success).toBe(true);
  });
});
