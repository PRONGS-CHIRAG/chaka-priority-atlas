import { createHash, timingSafeEqual } from "node:crypto";
import { NextResponse } from "next/server";

/**
 * Server-side admin check for /api/admin/* routes.
 * The password lives only in the CHAKA_ADMIN_PASSWORD environment variable (never in code).
 * If the variable is unset, every admin request is rejected (fail closed).
 */
export function authorizeAdmin(request: Request): NextResponse | null {
  const expected = process.env.CHAKA_ADMIN_PASSWORD;
  if (!expected) {
    return NextResponse.json({ error: "Admin access is not configured." }, { status: 503 });
  }
  const provided = request.headers.get("x-admin-password") ?? "";
  const a = createHash("sha256").update(provided).digest();
  const b = createHash("sha256").update(expected).digest();
  if (timingSafeEqual(a, b)) return null;
  return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
}
