import { NextResponse } from "next/server";
import { readInvestment } from "@/lib/admin-data";
import { authorizeAdmin } from "@/lib/admin-auth";


type RouteContext = {
  params: Promise<{
    investment_id: string;
  }>;
};

export async function GET(request: Request, context: RouteContext) {
  const auth = authorize(request);
  if (auth) return auth;

  const { investment_id } = await context.params;
  const investment = await readInvestment(decodeURIComponent(investment_id));
  if (!investment) {
    return NextResponse.json({ error: "Investment not found." }, { status: 404 });
  }

  return NextResponse.json({ investment });
}

function authorize(request: Request) {
  return authorizeAdmin(request);
}
