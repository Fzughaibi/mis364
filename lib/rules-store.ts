import "server-only";
import { prisma } from "./db";
import { DEFAULT_RULES, type DecisionRules } from "./rules";

/** The latest rules version from the database (defaults if none saved yet). */
export async function getActiveRules(): Promise<DecisionRules> {
  const row = await prisma.decisionRules.findFirst({ orderBy: { version: "desc" } });
  if (!row) return DEFAULT_RULES;
  return { ...DEFAULT_RULES, ...JSON.parse(row.data), version: row.version };
}

export async function getRulesHistory() {
  return prisma.decisionRules.findMany({ orderBy: { version: "desc" }, take: 20 });
}
