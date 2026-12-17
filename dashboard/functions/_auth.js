// Shared sign-in check for the dashboard functions.
// Secret, set in Cloudflare and not in the repo: dashboardPassword.

const COOKIE_NAME = "inandon_session";

export function clean(value) {
  const trimmed = typeof value === "string" ? value.trim() : "";
  return trimmed || null;
}

export async function sessionToken(secret) {
  const encoder = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    encoder.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const signature = await crypto.subtle.sign(
    "HMAC",
    key,
    encoder.encode("inandon-dashboard"),
  );
  return [...new Uint8Array(signature)]
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");
}

export async function isSignedIn(request, env) {
  const secret = clean(env.dashboardPassword);
  if (!secret) {
    return false;
  }
  const token = await sessionToken(secret);
  return readCookie(request, COOKIE_NAME) === token;
}

export function sessionCookie(token) {
  return `${COOKIE_NAME}=${token}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=43200`;
}

export function clearCookie() {
  return `${COOKIE_NAME}=; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=0`;
}

function readCookie(request, name) {
  const header = request.headers.get("Cookie") || "";
  const parts = header.split(";").map((part) => part.trim());
  const found = parts.find((part) => part.startsWith(`${name}=`));
  return found ? found.slice(name.length + 1) : "";
}
