// Demo data: fictional people only. Safe to rerun: it clears the tables first.
import { PrismaClient } from "@prisma/client";
import bcrypt from "bcryptjs";
import { decide } from "../lib/decision-engine";
import { applicationData } from "../lib/applications";
import { DEFAULT_RULES } from "../lib/rules";
import { APPLICANTS, CASES } from "./demo-data";

const prisma = new PrismaClient();

const REVIEW_NOTE = "يُرجى رفع كشف حساب آخر ٣ أشهر.";

async function main() {
  // On deploy (vercel-build) seed only a fresh database, so real use is never wiped.
  if (process.argv.includes("--if-empty") && (await prisma.user.count()) > 0) {
    console.log("Database already has data; seed skipped.");
    return;
  }
  await prisma.auditLog.deleteMany();
  await prisma.decision.deleteMany();
  await prisma.application.deleteMany();
  await prisma.decisionRules.deleteMany();
  await prisma.user.deleteMany();
  // restart ids at 1 so the demo data always has the same numbers
  if ((process.env.DATABASE_URL ?? "").startsWith("postgres")) {
    await prisma.$executeRawUnsafe('TRUNCATE "AuditLog", "Decision", "Application", "DecisionRules", "User" RESTART IDENTITY CASCADE');
  } else {
    await prisma.$executeRawUnsafe("DELETE FROM sqlite_sequence");
  }

  const hash = await bcrypt.hash("Wafi@1234", 10);
  const officer = await prisma.user.create({ data: { name: "محلل الائتمان (تجريبي)", email: "officer@wafi.demo", passwordHash: hash, role: "officer" } });
  const users = [];
  for (const a of APPLICANTS) users.push(await prisma.user.create({ data: { ...a, passwordHash: hash, role: "applicant" } }));

  const { version, ...data } = DEFAULT_RULES;
  await prisma.decisionRules.create({ data: { version, data: JSON.stringify(data), createdById: officer.id } });
  await prisma.auditLog.create({ data: { userId: officer.id, action: "rules.create", entity: "rules", entityId: String(version), after: JSON.stringify({ version }) } });

  for (const [i, input] of CASES) {
    const r = decide(input, DEFAULT_RULES);
    const app = await prisma.application.create({ data: { ...applicationData(input, r, DEFAULT_RULES), applicantId: users[i].id } });
    await prisma.decision.create({ data: { applicationId: app.id, kind: "auto", outcome: r.status, note: r.message } });
    await prisma.auditLog.create({ data: { userId: users[i].id, action: "application.submit", entity: "application", entityId: String(app.id), after: JSON.stringify({ status: r.status, rule: r.rule, rulesVersion: version }) } });
  }

  // one manual decision so the officer pages and the audit log are not empty
  const reviewed = await prisma.application.findFirst({ where: { reasonCode: "SERVICE_UNDER_12" }, orderBy: { id: "asc" } });
  if (reviewed) {
    await prisma.decision.create({ data: { applicationId: reviewed.id, kind: "manual", outcome: "documents", decidedById: officer.id, note: REVIEW_NOTE } });
    await prisma.application.update({ where: { id: reviewed.id }, data: { finalStatus: "documents" } });
    await prisma.auditLog.create({ data: { userId: officer.id, action: "decision.manual", entity: "application", entityId: String(reviewed.id), before: JSON.stringify({ finalStatus: null }), after: JSON.stringify({ finalStatus: "documents", note: REVIEW_NOTE }) } });
  }
  console.log(`Seeded: 1 officer, ${users.length} applicants, ${CASES.length} applications.`);
}

main().finally(() => prisma.$disconnect());
