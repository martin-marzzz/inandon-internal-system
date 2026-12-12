import os
import requests


def _headers():
    api_key = os.getenv("WIX_API_KEY")
    site_id = os.getenv("SITE_ID")

    if not api_key:
        raise ValueError("WIX_API_KEY is not set")
    if not site_id:
        raise ValueError("SITE_ID is not set")

    return {
        "Authorization": api_key,
        "wix-site-id": site_id,
        "Content-Type": "application/json",
    }


def get_orders(payload=None):
    """Search Wix orders. An empty search returns the newest accepted orders."""
    url = "https://www.wixapis.com/ecom/v1/orders/search"

    if payload is None:
        payload = {"search": {}}

    response = requests.post(url, headers=_headers(), json=payload)
    response.raise_for_status()

    return response.json().get("orders", [])


def call_tracking_number(order_guid):
    """
    Fulfillments for one order.

    order_guid is the Wix order id, not the order number.
    A new order usually has an empty fulfillments list.
    """
    url = f"https://www.wixapis.com/ecom/v1/fulfillments/orders/{order_guid}"

    response = requests.get(url, headers=_headers())
    response.raise_for_status()

    return response.json()
