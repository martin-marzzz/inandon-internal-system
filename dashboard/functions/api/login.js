// Checks the dashboard password stored in Cloudflare.
// Secret name: dashboardPassword.

import { clean, sessionCookie, sessionToken } from "../_auth.js";

export async function onRequestPost(context) {
  const secret = clean(context.env.dashboardPassword);
  if (!secret) {
    return json({ message: "dashboardPassword is not set in Cloudflare." }, 500);
  }

  let password = "";
  try {
    const body = await context.request.json();
    password = typeof body.password === "string" ? body.password : "";
  } catch {
    password = "";
  }

  if (password !== secret) {
    return json({ message: "Wrong password." }, 401);
  }

  const token = await sessionToken(secret);
  return json({ ok: true }, 200, { "Set-Cookie": sessionCookie(token) });
}

function json(body, status, extraHeaders = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", ...extraHeaders },
  });
}
