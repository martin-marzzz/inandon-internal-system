import sys
from wix_api import get_orders

if len(sys.argv) < 2:
    print("Usage: python3 get_by_order_number.py <order_number>")
    sys.exit(1)

order_number = sys.argv[1]

payload = {
    "search": {
        "filter": {
            "number": order_number
        }
    }
}

orders = get_orders(payload)

if not orders:
    print("No order found.")

else:
    order = orders[0]

    order_id = order.get("number")
    order_date = order.get("createdDate")

    contact = order.get("billingInfo", {}).get("contactDetails", {})
    first_name = contact.get("firstName", "")
    last_name = contact.get("lastName", "")

    # Delivery address
    shipping = order.get("shippingInfo", {}).get("logistics", {}).get("shippingDestination", {}).get("address", {})
    address_line = shipping.get("addressLine", "")
    city = shipping.get("city", "")
    state_full = shipping.get("subdivisionFullname", "")               # California
    state_short = shipping.get("subdivision", "").replace("US-", "")   # CA
    postal = shipping.get("postalCode", "")
    country = shipping.get("countryFullname", shipping.get("country", ""))

    address = f"{address_line}, {city}, {state_full}, {state_short}{postal}, {country}".strip(", ")

    # One record per product (in case the order has multiple items)
    records = []
    for item in order.get("lineItems", []):
        product_name = item.get("productName", {}).get("original", "")

        # Full descriptionLines (keep the whole list)
        description_lines = item.get("descriptionLines", [])
        options = []
        for line in description_lines:
            name = line.get("name", {}.get("original", ""))
            value = line.get("plainText", {}.get("original", ""))

            if name or value:
                options.append({
                    "name": name,
                    "value": value
                })

        record = {
            "order_id": order_id,
            "product_name": product_name,
            "description_lines": options,
            "order_date": order_date,
            "customer_first_name": first_name,
            "customer_last_name": last_name,
            "delivery_address": address,
            "est_delivery_date": None,
            "act_delivery_date": None,
            "tracking_number": None,
            "sn_num": None
        }

    print(record["order_id"])    
    for item in description_lines:
        name = item.get("name", {}).get("original", "")
        value = item.get("plainText", {}).get("original", "")
        print(f"{name}: {value}")
