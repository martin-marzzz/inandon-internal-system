// Test the Wix connection. Reads the newest orders and does not write to the database.
// Secrets: WIX_API_KEY, SITE_ID. Use the InAndOn key, the same one export.sh loads.

const ORDER_SEARCH_URL = "https://www.wixapis.com/ecom/v1/orders/search";

Deno.serve(async () => {
  const apiKey = clean(Deno.env.get("WIX_API_KEY"));
  const siteId = clean(Deno.env.get("SITE_ID"));

  if (!apiKey) {
    return json({ ok: false, error: "WIX_API_KEY is not set" }, 500);
  }
  if (!siteId) {
    return json({ ok: false, error: "SITE_ID is not set" }, 500);
  }

  const response = await fetch(ORDER_SEARCH_URL, {
    method: "POST",
    headers: {
      Authorization: apiKey,
      "wix-site-id": siteId,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      search: {
        sort: [{ fieldName: "createdDate", order: "DESC" }],
        cursorPaging: { limit: 5 },
      },
    }),
  });

  if (!response.ok) {
    const detail = (await response.text()).replace(/\s+/g, " ").slice(0, 400);
    return json({
      ok: false,
      status: response.status,
      key_length: apiKey.length,
      site_id_length: siteId.length,
      wix: detail,
    }, response.status);
  }

  const body = await response.json();
  const orders = body.orders ?? [];
  const newest = orders[0] ?? {};

  return json({
    ok: true,
    count: orders.length,
    newest_order_number: newest.number ?? null,
    newest_created: newest.createdDate ?? null,
  });
});

function clean(value: string | undefined): string | null {
  const trimmed = value?.trim() ?? "";
  return trimmed || null;
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}
