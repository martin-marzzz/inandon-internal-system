"""
get_cus_info.py 

This function read the API Key and Site ID to get the customer information.
Targetting on either the new order or search by order number.
The output is not formulated, but it is in string, dict and list.
It is used for getting the data from Wix, then inserting to own database.
"""

from wix_api import get_orders
from datetime import datetime

def call_new_order():
    """
    Set the payload for searching the lastest order.
    It is used for triggering when a new order comes.
    """
    payload = {
        "search": {
            "sort": [{"fieldName": "createdDate", "order": "DESC"}],
            "cursorPaging": {"limit": 1}
        }
    }

    return get_orders(payload)[0]

def call_order_by_number(order_num):
    """
    Get order number input to retrieve the data of the order.
    """
    payload = {
        "search": {
            "filter": {
                "number": order_num
            }
        }
    }
    return get_orders(payload)[0]
    
def extract_customer_info(order):
    """
    To formulate the customer basic info.
    Order ID, name, date of the order
    """
    order_id = order.get("number")
    order_uid = order.get("id")

    order_date_raw = order.get("createdDate")
    order_date = order_date_raw.split("T")[0]

    # Extract customer name
    contact = order.get("billingInfo", {}).get("contactDetails", {})
    first_name = contact.get("firstName", "")
    last_name = contact.get("lastName", "")

    return {
        "order_id": order_id,
        "order_uid": order_uid,
        "order_date": order_date,
        "first_name": first_name,
        "last_name": last_name,
    }

def extract_customer_address(order):
    """
    Getting the delivery address into a dict.
    """
    shipping = order.get("shippingInfo", {}).get("logistics", {}).get("shippingDestination", {}).get("address", {})
    address_line = shipping.get("addressLine", "")
    city = shipping.get("city", "")
    state_full = shipping.get("subdivisionFullname", "")               # California
    state_short = shipping.get("subdivision", "").replace("US-", "")   # CA
    postal = shipping.get("postalCode", "")
    country = shipping.get("countryFullname", shipping.get("country", ""))
    
    address = {
        "complete_address": f"{address_line}, {city}, {state_full}, {state_short}{postal}, {country}".strip(", "),
        "state_short": f"{state_short}{postal}"
    }

    return address

def extract_product(order):
    """
    Get the products details
    For one order, there might be more than one product.
    Therefore, each product in a dict with decsription.
    And it stores in a list.
    """
    products = []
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
            name = line.get("name", {}).get("original", "")
            value = line.get("plainText", {}).get("original", "")
            if name and value:
                options.append({
                    "name": name,
                    "value": value
                })
        product = {
            "product_name": product_name,
            "description": options
        }
        products.append(product)

    return products

if __name__ == "__main__":
    print(extract_customer_info(call_order_by_number(12266)))
    print(extract_customer_address(call_order_by_number(12266)))
    print(extract_product(call_order_by_number(12266)))
