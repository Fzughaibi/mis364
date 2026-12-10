import "server-only";
import { prisma } from "./db";

export async function audit(entry: {
  userId?: number | null; action: string; entity: string; entityId?: string | number | null; before?: unknown; after?: unknown;
}): Promise<void> {
  await prisma.auditLog.create({
    data: {
      userId: entry.userId ?? null,
      action: entry.action,
      entity: entry.entity,
      entityId: entry.entityId == null ? null : String(entry.entityId),
      before: entry.before === undefined ? null : JSON.stringify(entry.before),
      after: entry.after === undefined ? null : JSON.stringify(entry.after),
    },
  });
}
