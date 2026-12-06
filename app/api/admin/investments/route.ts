import { NextResponse } from "next/server";
import { addInvestment, readInvestments, readRegionsAndSites } from "@/lib/admin-data";
import { authorizeAdmin } from "@/lib/admin-auth";


type InvestmentBody = {
  region?: string;
  intervention?: string;
  site_id?: string;
};

export async function GET(request: Request) {
  const auth = authorize(request);
  if (auth) return auth;

  return NextResponse.json({
    investments: await readInvestments(),
    options: await readRegionsAndSites(),
  });
}

export async function POST(request: Request) {
  const auth = authorize(request);
  if (auth) return auth;

  const body = (await request.json().catch(() => ({}))) as InvestmentBody;
  if (!body.region || !body.intervention?.trim()) {
    return NextResponse.json({ error: "Region and investment description are required." }, { status: 400 });
  }

  const investment = await addInvestment({
    region: body.region,
    intervention: body.intervention,
    site_id: body.site_id,
  });

  return NextResponse.json({
    investment,
    investments: await readInvestments(),
    options: await readRegionsAndSites(),
  });
}

function authorize(request: Request) {
  return authorizeAdmin(request);
}
