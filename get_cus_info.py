"""Turn one Wix order into the record stored in orders and order_items.

Missing values are None. Delivery dates, ship_from, and sn_num stay empty.
"""

import json

import requests

from wix_api import call_tracking_number, get_orders


def call_new_order():
    """Return the raw newest accepted Wix order.

    Reads 5 orders and keeps the latest createdDate.

    Used by:
    get_newest_order()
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
    """Return the raw Wix order for one order number.

    Used by:
    get_order_by_number()
    """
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
    """Return one database-ready record for the newest accepted order.

    Used by:
    load_wix_orders.load_wix_orders()
    save_new_order.save_new_order()
    main()
    """
    return build_order_record(call_new_order())


def get_order_by_number(order_num):
    """Return one database-ready record for an order number.

    Used by:
    get_by_order_num.py
    """
    return build_order_record(call_order_by_number(order_num))

def shipping_destination(order):
    """Return the shipping destination dict, or an empty dict when it is missing.

    Used by:
    extract_customer()
    extract_address()
    """
    info = order.get("shippingInfo") or {}
    logistics = info.get("logistics") or {}
    destination = logistics.get("shippingDestination") or {}
    return destination if isinstance(destination, dict) else {}

def first_contact(*contacts):
    """Return the first contact that has a first or last name.

    Used by:
    extract_customer()
    """
    for contact in contacts:
        if isinstance(contact, dict) and (
            contact.get("firstName") or contact.get("lastName")
        ):
            return contact
    return {}

def text(value):
    """Return stripped text, or None when the value is missing or blank.

    Used by:
    state_postcode()
    extract_customer()
    has_address()
    extract_address()
    extract_line_items()
    extract_shipments()
    build_order_record()
    """
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None

def state_postcode(state_code, postal_code):
    """Return the state code plus postal code, such as CA92145.

    Used by:
    build_order_record()
    """
    state = text(state_code)
    postal = text(postal_code)
    if postal:
        postal = postal.replace(" ", "")
    if not state or not postal:
        return None
    return f"{state}{postal}"

def extract_customer(order):
    """Return the name, email, and phone.

    Name and phone come from the delivery contact, then billing. Email comes from the buyer.

    Used by:
    build_order_record()
    """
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

def has_address(address):
    """Return True when the address has a street, city, postal code, or state.

    Used by:
    extract_address()
    """
    if not isinstance(address, dict):
        return False
    return any(
        text(address.get(key))
        for key in ("addressLine", "city", "postalCode", "subdivision")
    )

def extract_address(order):
    """Return the delivery line, state code, and postal code.

    A shipped order stores the address on shippingInfo.
    Some orders only have recipientInfo, so that address is the fallback.

    Used by:
    build_order_record()
    """
    destination = shipping_destination(order)
    shipping_address = destination.get("address") or {}
    recipient_address = (order.get("recipientInfo") or {}).get("address") or {}
    address = shipping_address if has_address(shipping_address) else recipient_address

    state_raw = text(address.get("subdivision"))
    state_code = state_raw.split("-", 1)[1] if state_raw and "-" in state_raw else state_raw
    postal_code = text(address.get("postalCode"))
    locality = " ".join(part for part in (state_code, postal_code) if part)
    formatted = [
        text(address.get("addressLine")),
        text(address.get("addressLine2")),
        text(address.get("city")),
        locality or None,
        text(address.get("countryFullname")),
    ]

    return {
        "state_code": state_code,
        "postal_code": postal_code,
        "delivery_address": ", ".join(part for part in formatted if part) or None,
    }

def extract_line_items(order):
    """Return one dict per product. Options such as Storage stay in an object.

    Used by:
    build_order_record()
    """
    items = []

    for item in order.get("lineItems") or []:
        product_name = item.get("productName") or {}
        options = {}

        for line in item.get("descriptionLines") or []:
            name = text((line.get("name") or {}).get("original"))
            value = text((line.get("plainText") or {}).get("original"))
            if name and value and name not in options:
                options[name] = value

        items.append({
            "product_name": text(product_name.get("original")),
            "options": options,
        })

    return items

def extract_shipments(order_guid):
    """Return the tracking number and shipping provider for one order.

    A brand-new order has none. A failed fulfillment call also returns an empty list.

    Used by:
    build_order_record()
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
        })

    return shipments

def build_order_record(order):
    """Map one raw Wix order onto the orders columns, plus its product rows.

    Used by:
    get_newest_order()
    get_order_by_number()
    load_wix_orders.py
    """
    customer = extract_customer(order)
    address = extract_address(order)
    shipments = extract_shipments(order.get("id"))
    first_shipment = shipments[0] if shipments else {}

    return {
        "order_id": text(order.get("number")),
        "order_date": text(order.get("createdDate")),
        "customer_first_name": customer["first_name"],
        "customer_last_name": customer["last_name"],
        "customer_email": customer["email"],
        "customer_phone": customer["phone"],
        "delivery_address": address["delivery_address"],
        "state_postcode": state_postcode(address["state_code"], address["postal_code"]),
        "est_delivery_date": None,
        "act_delivery_date": None,
        "est_delivery_days": None,
        "act_delivery_days": None,
        "ship_from": None,
        "shipping_provider": first_shipment.get("shipping_provider"),
        "tracking_number": first_shipment.get("tracking_number"),
        "sn_num": None,
        "line_items": extract_line_items(order),
    }

def main():
    """Print the newest order as JSON."""
    print(json.dumps(get_newest_order(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
