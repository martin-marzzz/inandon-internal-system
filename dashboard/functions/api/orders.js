// Reads orders for the dashboard.
// Secrets, set in Cloudflare and not in the repo: supabaseUrl, supabaseKey, dashboardPassword.
// supabaseKey is the public key. Do not store the secret key here.

import { clean, isSignedIn } from "../_auth.js";

export async function onRequestGet(context) {
  if (!(await isSignedIn(context.request, context.env))) {
    return json({ message: "Sign in required." }, 401);
  }

  const url = clean(context.env.supabaseUrl);
  const key = clean(context.env.supabaseKey);
  if (!url || !key) {
    return json({ message: "Supabase URL or public key is not set in Cloudflare." }, 500);
  }

  const endpoint = new URL("/rest/v1/orders", url);
  endpoint.searchParams.set(
    "select",
    [
      "order_id",
      "order_date",
      "customer_first_name",
      "customer_last_name",
      "delivery_address",
      "ship_from",
      "tracking_number",
      "est_delivery_date",
      "comments",
      "done",
      "order_items(product_name)",
    ].join(","),
  );
  endpoint.searchParams.set("order", "order_date.desc");

  const response = await fetch(endpoint, {
    headers: {
      apikey: key,
      Authorization: `Bearer ${key}`,
    },
  });
  const body = await response.text();
  return new Response(body, {
    status: response.status,
    headers: { "Content-Type": "application/json" },
  });
}

function json(body, status) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}
