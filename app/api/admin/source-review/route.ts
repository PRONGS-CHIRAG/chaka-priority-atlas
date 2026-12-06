import { NextResponse } from "next/server";
import { readSourceQueue } from "@/lib/admin-data";
import { authorizeAdmin } from "@/lib/admin-auth";


export async function GET(request: Request) {
  const auth = authorize(request);
  if (auth) return auth;

  return NextResponse.json(await readSourceQueue());
}

function authorize(request: Request) {
  return authorizeAdmin(request);
}
