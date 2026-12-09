from wix_api import get_orders

payload = {
    "search": {
        "sort": [{"fieldName": "createdDate", "order": "DESC"}],
        "cursorPaging": {"limit": 1}
    }
}

orders = get_orders(payload)

if not orders:
    print("No orders found")
else:
    # Get the first item from list
    order = orders[0]

    # Get the order id and date
    order_id = order.get("number")
    order_date = order.get("createdDate")

    # Get the customer contact 
    contact = order.get("billingInfo", {}).get("contactDetails", {})
    first_name = contact.get("firstName", "")
    last_name = contact.get("lastName", "")

    # Delivery address
    # Format the delivery address
    shipping = order.get("shippingInfo", {}).get("logistics", {}).get("shippingDestination", {}).get("address", {})
    address_line = shipping.get("addressLine", "")
    city = shipping.get("city", "")
    state_full = shipping.get("subdivisionFullname", "")               # California
    state_short = shipping.get("subdivision", "").replace("US-", "")   # CA
    postal = shipping.get("postalCode", "")
    country = shipping.get("countryFullname", shipping.get("country", ""))
    
    # Form the address into one line
    address = f"{address_line}, {city}, {state_full}, {state_short}{postal}, {country}".strip(", ")

    # One record per product (in case the order has multiple items)
    records = []
    for item in order.get("lineItems", []):
        # Customer might have more than one items
        # Get each item to form a list
        product_name = item.get("productName", {}).get("original", "")

        # Get the whole line of the product decsription
        description_lines = item.get("descriptionLines", [])

        # There are multiple details duplicated
        # The option is getting info once
        options = []
        for line in description_lines:
            name = line.get("name", {}.get("original", ""))
            value = line.get("plainText", {}.get("original", ""))
            if name and value:
                options.append(f"{name}: {value}")

        # Form the main output as dict
        record = {
            "order_id": order_id,
            "product_name": product_name,
            "description_lines": options,
            "order_date": order_date,
            "customer_first_name": first_name,
            "customer_last_name": last_name,
            "delivery_address": address,
        }
    
    print(record.get("order_id"))
    print(record.get("product_name"))

    # The use of the description
    # It needs to be in for loop to getting all the deatils
    for item in description_lines:
        name = item.get("name", {}).get("original", "")
        value = item.get("plainText", {}).get("original", "")
        print(f"{name}: {value}")

    print(record.get("customer_first_name"))
    print(record.get("customer_last_name"))
    print(record.get("delivery_address"))



