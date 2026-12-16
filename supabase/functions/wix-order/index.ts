// Wix sends the order UUID. This loads that order and writes it to Supabase.
// An order number already stored is updated. Staff fields are left as they are.
// Secrets: WIX_API_KEY, SITE_ID.
// Deploy with: supabase functions deploy wix-order --no-verify-jwt

import { createClient } from "jsr:@supabase/supabase-js@2";

const WIX_ORDER_URL = "https://www.wixapis.com/ecom/v1/orders";
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

type ProductRow = {
  product_name: string;
  options: Record<string, string>;
};

type StoredOrder = {
  order_id: string;
  order_date: string;
  customer_first_name: string;
  customer_last_name: string;
  customer_email: string | null;
  customer_phone: string | null;
  delivery_address: string;
  billing_address: string | null;
  state_postcode: string | null;
  shipping_provider: string | null;
  tracking_number: string | null;
  line_items: ProductRow[];
};

Deno.serve(async (req) => {
  try {
    const raw = await req.text();
    const orderGuid = readOrderId(raw, req.url);
    console.log("webhook received", {
      content_type: req.headers.get("content-type"),
      body_length: raw.length,
      has_order_id: Boolean(orderGuid),
    });

    if (!orderGuid) {
      return json({
        ok: false,
        error: "No order UUID in the request. The order number is not accepted.",
        content_type: req.headers.get("content-type"),
        body_length: raw.length,
        received: raw.slice(0, 180),
      }, 400);
    }

    console.log("using order", orderGuid);
    const order = await fetchWixOrder(orderGuid);
    const shipment = await fetchShipment(orderGuid);
    const row = formatOrder(order, shipment);
    console.log("formatted order", row.order_id, "items", row.line_items.length);

    const saved = await saveOrder(row);
    console.log(saved, row.order_id);

    return json({
      ok: true,
      saved,
      order_number: row.order_id,
      line_item_count: row.line_items.length,
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : "order save failed";
    console.error("wix-order failed", message);
    const status = message.startsWith("Wix ") ? 502 : 500;
    return json({ ok: false, error: message }, status);
  }
});

async function fetchWixOrder(orderGuid: string): Promise<Record<string, unknown>> {
  const response = await wixGet(`${WIX_ORDER_URL}/${encodeURIComponent(orderGuid)}`);
  if (!response.ok) {
    const detail = (await response.text()).replace(/\s+/g, " ").slice(0, 300);
    throw new Error(`Wix get order failed: ${response.status} ${detail}`);
  }
  const body = await response.json();
  const order = body.order ?? body;
  if (!order || typeof order !== "object") {
    throw new Error("Wix get order returned no order");
  }
  return order;
}

async function fetchShipment(orderGuid: string): Promise<Record<string, unknown>> {
  try {
    const response = await wixGet(
      `https://www.wixapis.com/ecom/v1/fulfillments/orders/${encodeURIComponent(orderGuid)}`,
    );
    if (!response.ok) {
      return {};
    }
    const body = await response.json();
    const fulfillments = record(body.orderWithFulfillments).fulfillments;
    const first = Array.isArray(fulfillments) ? record(fulfillments[0]) : {};
    return record(first.trackingInfo);
  } catch {
    return {};
  }
}

function wixGet(url: string): Promise<Response> {
  return fetch(url, {
    headers: {
      Authorization: requiredEnv("WIX_API_KEY"),
      "wix-site-id": requiredEnv("SITE_ID"),
    },
  });
}

function formatOrder(
  order: Record<string, unknown>,
  shipment: Record<string, unknown>,
): StoredOrder {
  const customer = extractCustomer(order);
  const delivery = extractAddress(order);
  const billing = formatAddress(record(record(order.billingInfo).address));
  const products = extractLineItems(order);
  const orderId = text(order.number);
  const orderDate = text(order.createdDate);

  if (!orderId || !orderDate || products.some((item) => !item.product_name)) {
    throw new Error("Order is missing an order number, date, or product name");
  }

  return {
    order_id: orderId,
    order_date: orderDate,
    customer_first_name: customer.firstName || "no name",
    customer_last_name: customer.lastName || "no name",
    customer_email: customer.email,
    customer_phone: customer.phone,
    delivery_address: delivery.line || "no address",
    billing_address: billing,
    state_postcode: statePostcode(delivery.stateCode, delivery.postalCode),
    shipping_provider: text(shipment.shippingProvider),
    tracking_number: text(shipment.trackingNumber),
    line_items: products,
  };
}

function extractCustomer(order: Record<string, unknown>) {
  const destination = shippingDestination(order);
  const recipient = record(order.recipientInfo);
  const billing = record(record(order.billingInfo).contactDetails);
  const contact = firstContact(
    record(destination.contactDetails),
    record(recipient.contactDetails),
    billing,
  );
  const buyer = record(order.buyerInfo);
  return {
    firstName: text(contact.firstName),
    lastName: text(contact.lastName),
    email: text(buyer.email),
    phone: text(contact.phone) || text(billing.phone),
  };
}

function extractAddress(order: Record<string, unknown>) {
  const destination = shippingDestination(order);
  const shippingAddress = record(destination.address);
  const recipientAddress = record(record(order.recipientInfo).address);
  const address = hasAddress(shippingAddress) ? shippingAddress : recipientAddress;
  const stateRaw = text(address.subdivision);
  const stateCode = stateRaw && stateRaw.includes("-") ? stateRaw.split("-")[1] : stateRaw;
  return {
    line: formatAddress(address),
    stateCode,
    postalCode: text(address.postalCode),
  };
}

function formatAddress(address: Record<string, unknown>): string | null {
  const street = text(address.addressLine) || text(address.addressLine1) || streetLine(address);
  const stateRaw = text(address.subdivision);
  const stateCode = stateRaw && stateRaw.includes("-") ? stateRaw.split("-")[1] : stateRaw;
  const postalCode = text(address.postalCode);
  const locality = [stateCode, postalCode].filter(Boolean).join(" ");
  const parts = [
    street,
    text(address.addressLine2),
    text(address.city),
    locality || null,
    text(address.countryFullname) || text(address.country),
  ].filter(Boolean);
  return parts.join(", ") || null;
}

function streetLine(address: Record<string, unknown>): string | null {
  const street = record(address.streetAddress);
  const parts = [text(street.number), text(street.name)].filter(Boolean);
  return parts.join(" ") || null;
}

function extractLineItems(order: Record<string, unknown>): ProductRow[] {
  const items = Array.isArray(order.lineItems) ? order.lineItems : [];
  return items.map((item) => {
    const row = record(item);
    const options: Record<string, string> = {};
    const lines = Array.isArray(row.descriptionLines) ? row.descriptionLines : [];
    for (const line of lines) {
      const entry = record(line);
      const name = text(record(entry.name).original);
      const value = text(record(entry.plainText).original);
      if (name && value && !(name in options)) {
        options[name] = value;
      }
    }
    return {
      product_name: text(record(row.productName).original) || "",
      options,
    };
  });
}

async function saveOrder(row: StoredOrder): Promise<string> {
  const supabase = createClient(
    requiredEnv("SUPABASE_URL"),
    requiredEnv("SUPABASE_SERVICE_ROLE_KEY"),
  );
  const products = row.line_items;
  const orderRow = {
    order_id: row.order_id,
    order_date: row.order_date,
    customer_first_name: row.customer_first_name,
    customer_last_name: row.customer_last_name,
    customer_email: row.customer_email,
    customer_phone: row.customer_phone,
    delivery_address: row.delivery_address,
    billing_address: row.billing_address,
    state_postcode: row.state_postcode,
    shipping_provider: row.shipping_provider,
    tracking_number: row.tracking_number,
  };

  const existing = await supabase
    .from("orders")
    .select("id")
    .eq("order_id", row.order_id)
    .maybeSingle();
  if (existing.error) {
    throw new Error(`Supabase read failed: ${existing.error.message}`);
  }

  const saved = await supabase
    .from("orders")
    .upsert(orderRow, { onConflict: "order_id" })
    .select("id")
    .single();
  if (saved.error) {
    throw new Error(`Supabase upsert failed: ${saved.error.message}`);
  }

  const orderRowId = saved.data.id;
  const removed = await supabase
    .from("order_items")
    .delete()
    .eq("order_row_id", orderRowId);
  if (removed.error) {
    throw new Error(`Supabase item delete failed: ${removed.error.message}`);
  }

  if (products.length > 0) {
    const inserted = await supabase.from("order_items").insert(
      products.map((item) => ({
        order_row_id: orderRowId,
        product_name: item.product_name,
        options: item.options,
      })),
    );
    if (inserted.error) {
      throw new Error(`Supabase item insert failed: ${inserted.error.message}`);
    }
  }

  return existing.data ? "updated" : "inserted";
}

function readOrderId(raw: string, requestUrl: string): string | null {
  try {
    const body = JSON.parse(raw);
    const named = clean(body?.order_id ?? body?.orderId ?? body?.id);
    if (named && UUID_PATTERN.test(named)) {
      return named;
    }
  } catch {
    // The body is not JSON. A bare UUID is still accepted below.
  }

  const foundInText = raw.match(
    /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i,
  );
  if (foundInText) {
    return foundInText[0];
  }

  const url = new URL(requestUrl);
  for (const key of ["order_id", "orderId", "id", "uuid"]) {
    const value = clean(url.searchParams.get(key));
    if (value && UUID_PATTERN.test(value)) {
      return value;
    }
  }
  return null;
}

function shippingDestination(order: Record<string, unknown>): Record<string, unknown> {
  return record(record(record(order.shippingInfo).logistics).shippingDestination);
}

function firstContact(...contacts: Record<string, unknown>[]): Record<string, unknown> {
  for (const contact of contacts) {
    if (text(contact.firstName) || text(contact.lastName)) {
      return contact;
    }
  }
  return {};
}

function hasAddress(address: Record<string, unknown>): boolean {
  return ["addressLine", "addressLine1", "city", "postalCode", "subdivision"].some((key) =>
    text(address[key])
  );
}

function statePostcode(stateCode: string | null, postalCode: string | null): string | null {
  const postal = postalCode?.replaceAll(" ", "") || null;
  if (!stateCode || !postal) {
    return null;
  }
  return `${stateCode}${postal}`;
}

function requiredEnv(name: string): string {
  const value = clean(Deno.env.get(name));
  if (!value) {
    throw new Error(`${name} is not set`);
  }
  return value;
}

function record(value: unknown): Record<string, unknown> {
  return value !== null && typeof value === "object"
    ? value as Record<string, unknown>
    : {};
}

function text(value: unknown): string | null {
  if (value === undefined || value === null) {
    return null;
  }
  const cleaned = String(value).trim();
  return cleaned || null;
}

function clean(value: unknown): string | null {
  return typeof value === "string" ? text(value) : null;
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}
