// Reads orders for the dashboard.
// Secrets, set in Cloudflare and not in the repo: SUPABASE_URL, SUPABASE_ANON_KEY.
// SUPABASE_ANON_KEY is the public key. Do not store the secret key here.

export async function onRequestGet(context) {
  const url = clean(context.env.SUPABASE_URL);
  const key = clean(context.env.SUPABASE_ANON_KEY);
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

function clean(value) {
  const trimmed = typeof value === "string" ? value.trim() : "";
  return trimmed || null;
}

function json(body, status) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}
