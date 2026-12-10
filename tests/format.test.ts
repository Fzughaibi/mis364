import { describe, expect, it } from "vitest";
import { describeChange } from "@/lib/audit-format";
import { formatPercent, formatSar, normalizeDigits } from "@/lib/format";

describe("formatting", () => {
  it("uses Arabic-Indic digits and puts ريال after the number", () => {
    expect(formatSar(12000)).toBe("١٢٬٠٠٠ ريال");
    expect(formatPercent(0.3333)).toContain("٣٣٫٣٣");
  });
  it("normalizes Arabic-Indic digits typed in the form", () => {
    expect(normalizeDigits("١٢٬٥٠٠")).toBe("12500");
    expect(normalizeDigits("۳۰۰۰")).toBe("3000");
    expect(normalizeDigits("33٫5")).toBe("33.5");
  });
  it("describes an audited rules change in Arabic", () => {
    const lines = describeChange(JSON.stringify({ minIncome: 3000 }), JSON.stringify({ minIncome: 3500 }));
    expect(lines).toEqual(["الحد الأدنى للراتب (ريال): ٣٬٠٠٠ ريال ← ٣٬٥٠٠ ريال"]);
  });
});
