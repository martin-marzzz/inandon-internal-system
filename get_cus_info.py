"""
Turn one Wix order into a single record for the database.

get_newest_order() is the function to run when Wix reports a new order.
It loads the newest accepted order and returns one dict.

Missing values are None, never "".
Money fields are decimal strings such as "1299.00", for a numeric column.
order_date is a full UTC timestamp, for a timestamptz column.
line_items is a list. Each item's options object is ready for a jsonb column.
est_delivery_date, act_delivery_date, and sn_num stay None.
Wix does not have those yet. They are filled after shipping and serial entry.
delivery_window is the store's text estimate, such as "1 Week", not a date.
"""

import json

import requests

from wix_api import call_tracking_number, get_orders


def call_new_order():
    """
    Return the raw newest accepted Wix order.

    Search Orders sorts by createdDate descending and skips pending and
    rejected orders. The first page is checked again in Python so the
    returned order is the newest createdDate on that page.
    """
    payload = {
        "search": {
            "sort": [{"fieldName": "createdDate", "order": "DESC"}],
            "cursorPaging": {"limit": 5},
        }
    }

    orders = get_orders(payload)
    if not orders:
        raise LookupError("Wix returned no accepted orders")

    return max(
        orders,
        key=lambda order: (
            order.get("createdDate") or "",
            str(order.get("number") or ""),
        ),
    )


def call_order_by_number(order_num):
    """Return the raw Wix order for an order number, used when testing."""
    payload = {
        "search": {
            "filter": {
                "number": str(order_num)
            }
        }
    }

    orders = get_orders(payload)
    if not orders:
        raise LookupError(f"No order found for number {order_num}")

    return orders[0]


def get_newest_order():
    """One database-ready record for the newest accepted order."""
    return build_order_record(call_new_order())


def get_order_by_number(order_num):
    """One database-ready record for a specific order number."""
    return build_order_record(call_order_by_number(order_num))


def build_order_record(order):
    """Map a raw Wix order onto the fields the dashboard will store."""
    customer = extract_customer(order)
    address = extract_address(order)
    shipping = extract_shipping(order)
    shipments = extract_shipments(order.get("id"))
    first_shipment = shipments[0] if shipments else {}

    return {
        "order_number": text(order.get("number")),
        "order_guid": text(order.get("id")),
        "order_date": text(order.get("createdDate")),
        "updated_date": text(order.get("updatedDate")),
        "status": text(order.get("status")),
        "payment_status": text(order.get("paymentStatus")),
        "fulfillment_status": text(order.get("fulfillmentStatus")),
        "currency": text(order.get("currency")),
        "order_total": money_amount((order.get("priceSummary") or {}).get("total")),
        "shipping_cost": money_amount((order.get("priceSummary") or {}).get("shipping")),
        "tax_total": money_amount((order.get("priceSummary") or {}).get("tax")),
        "discount_total": money_amount((order.get("priceSummary") or {}).get("discount")),
        "customer_first_name": customer["first_name"],
        "customer_last_name": customer["last_name"],
        "customer_email": customer["email"],
        "customer_phone": customer["phone"],
        "address_line": address["address_line"],
        "address_line_2": address["address_line_2"],
        "city": address["city"],
        "state_code": address["state_code"],
        "state_name": address["state_name"],
        "postal_code": address["postal_code"],
        "country_code": address["country_code"],
        "country_name": address["country_name"],
        "delivery_address": address["delivery_address"],
        "shipping_method": shipping["shipping_method"],
        "shipping_region": shipping["shipping_region"],
        "delivery_window": shipping["delivery_window"],
        "est_delivery_date": None,
        "act_delivery_date": None,
        "tracking_number": first_shipment.get("tracking_number"),
        "shipping_provider": first_shipment.get("shipping_provider"),
        "tracking_link": first_shipment.get("tracking_link"),
        "shipments": shipments,
        "sn_num": None,
        "buyer_note": text(order.get("buyerNote")),
        "line_items": extract_line_items(order),
    }


def extract_customer(order):
    """Name and phone from the delivery contact, then billing. Email from the buyer."""
    destination = shipping_destination(order)
    recipient = order.get("recipientInfo") or {}
    billing = (order.get("billingInfo") or {}).get("contactDetails") or {}
    contact = first_contact(
        destination.get("contactDetails"),
        recipient.get("contactDetails"),
        billing,
    )
    buyer = order.get("buyerInfo") or {}

    return {
        "first_name": text(contact.get("firstName")),
        "last_name": text(contact.get("lastName")),
        "email": text(buyer.get("email")),
        "phone": text(contact.get("phone") or billing.get("phone")),
    }


def extract_address(order):
    """
    Delivery address as separate columns plus one formatted line.

    A shipped order stores the address on shippingInfo.
    Some orders only have recipientInfo, so that address is the fallback.
    """
    destination = shipping_destination(order)
    shipping_address = destination.get("address") or {}
    recipient_address = (order.get("recipientInfo") or {}).get("address") or {}
    address = shipping_address if has_address(shipping_address) else recipient_address

    state_raw = text(address.get("subdivision"))
    state_code = state_raw.split("-", 1)[1] if state_raw and "-" in state_raw else state_raw

    parts = {
        "address_line": text(address.get("addressLine")),
        "address_line_2": text(address.get("addressLine2")),
        "city": text(address.get("city")),
        "state_code": state_code,
        "state_name": text(address.get("subdivisionFullname")),
        "postal_code": text(address.get("postalCode")),
        "country_code": text(address.get("country")),
        "country_name": text(address.get("countryFullname")),
    }

    locality = " ".join(
        part for part in (parts["state_code"], parts["postal_code"]) if part
    )
    formatted = [
        parts["address_line"],
        parts["address_line_2"],
        parts["city"],
        locality or None,
        parts["country_name"],
    ]
    parts["delivery_address"] = ", ".join(part for part in formatted if part) or None

    return parts


def extract_shipping(order):
    """Shipping method and the store's text delivery window."""
    info = order.get("shippingInfo") or {}
    logistics = info.get("logistics") or {}
    region = info.get("region") or {}

    return {
        "shipping_method": text(info.get("title")),
        "shipping_region": text(region.get("name")) if isinstance(region, dict) else None,
        "delivery_window": text(logistics.get("deliveryTime")),
    }


def extract_line_items(order):
    """One dict per product. Options such as Storage stay in an object."""
    items = []

    for item in order.get("lineItems") or []:
        product_name = item.get("productName") or {}
        subscription = item.get("subscriptionInfo") or {}
        options = {}

        for line in item.get("descriptionLines") or []:
            name = text((line.get("name") or {}).get("original"))
            value = text((line.get("plainText") or {}).get("original"))
            if name and value and name not in options:
                options[name] = value

        quantity = item.get("quantity")
        cycle = subscription.get("cycleNumber")

        items.append({
            "line_item_id": text(item.get("id")),
            "product_name": text(product_name.get("original")),
            "quantity": quantity if isinstance(quantity, int) else None,
            "unit_price": money_amount(item.get("price")),
            "line_total": money_amount(item.get("totalPriceAfterTax")),
            "options": options,
            "is_subscription": bool(subscription),
            "subscription_id": text(subscription.get("id")),
            "subscription_cycle": cycle if isinstance(cycle, int) else None,
        })

    return items


def extract_shipments(order_guid):
    """
    Tracking rows for this order.

    A brand-new order has none. A failed fulfillment call also returns an
    empty list so the order record can still be stored.
    """
    if not order_guid:
        return []

    try:
        data = call_tracking_number(order_guid)
    except requests.RequestException:
        return []

    fulfillments = (data.get("orderWithFulfillments") or {}).get("fulfillments") or []
    shipments = []

    for fulfillment in fulfillments:
        tracking = fulfillment.get("trackingInfo") or {}
        shipments.append({
            "tracking_number": text(tracking.get("trackingNumber")),
            "shipping_provider": text(tracking.get("shippingProvider")),
            "tracking_link": text(tracking.get("trackingLink")),
            "status": text(fulfillment.get("status")),
        })

    return shipments


def shipping_destination(order):
    info = order.get("shippingInfo") or {}
    logistics = info.get("logistics") or {}
    destination = logistics.get("shippingDestination") or {}
    return destination if isinstance(destination, dict) else {}


def first_contact(*contacts):
    for contact in contacts:
        if isinstance(contact, dict) and (
            contact.get("firstName") or contact.get("lastName")
        ):
            return contact
    return {}


def has_address(address):
    if not isinstance(address, dict):
        return False
    return any(
        text(address.get(key))
        for key in ("addressLine", "city", "postalCode", "subdivision")
    )


def text(value):
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None


def money_amount(value):
    """Wix money objects store the amount as a decimal string."""
    if not isinstance(value, dict):
        return None
    return text(value.get("amount"))


def main():
    print(json.dumps(get_newest_order(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
