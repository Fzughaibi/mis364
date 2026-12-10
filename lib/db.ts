import "server-only";
import { PrismaClient } from "@prisma/client";

// One Prisma client per server process (avoids too many connections during `next dev` reloads).
const globalForPrisma = globalThis as unknown as { prisma?: PrismaClient };

export const prisma = globalForPrisma.prisma ?? new PrismaClient();
if (process.env.NODE_ENV !== "production") globalForPrisma.prisma = prisma;
