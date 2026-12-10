// Arabic number formatting for the UI and the engine's messages (Arabic-Indic digits, "ريال" after the number).

const integer = new Intl.NumberFormat("ar-SA", { maximumFractionDigits: 0 });
const money = new Intl.NumberFormat("ar-SA", { minimumFractionDigits: 0, maximumFractionDigits: 2 });
const percent = new Intl.NumberFormat("ar-SA", { maximumFractionDigits: 2 });

export function formatNumber(value: number): string {
  return integer.format(value);
}

export function formatSar(value: number): string {
  return `${money.format(value)} ريال`;
}

/** A ratio (0.4123) as a percentage string ("٤١٫٢٣٪"). */
export function formatPercent(ratio: number): string {
  return `${percent.format(ratio * 100)}٪`;
}

export function formatMonths(months: number): string {
  return `${integer.format(months)} ${months >= 3 && months <= 10 ? "أشهر" : "شهرًا"}`;
}

/** Arabic-Indic and Persian digits, Arabic decimal/thousands marks -> plain ASCII number text. */
export function normalizeDigits(text: string): string {
  return text
    .replace(/[٠-٩]/g, (d) => String(d.charCodeAt(0) - 0x0660))
    .replace(/[۰-۹]/g, (d) => String(d.charCodeAt(0) - 0x06f0))
    .replace(/٫/g, ".")
    .replace(/[٬,\s]/g, "");
}

const dateFmt = new Intl.DateTimeFormat("ar-SA-u-ca-gregory", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Riyadh" });
export function formatDate(value: Date): string {
  return dateFmt.format(value);
}
