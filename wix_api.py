import os
import requests

def get_orders(payload=None):
    api_key = os.getenv("WIX_API_KEY")
    site_id = os.getenv("SITE_ID")

    if not api_key:
        raise ValueError("WIX_API_KEY is not set")
    if not site_id:
        raise ValueError("SITE_ID is not set")

# Set the Wix API Key
    API_KEY = api_key 
# Set the Site ID from 
    SITE_ID = site_id

    url = "https://www.wixapis.com/ecom/v1/orders/search"

    headers = {
        "Authorization": API_KEY,
        "wix-site-id": SITE_ID,
        "Content-Type": "application/json"
    }

    if payload is None:
        payload = {"search": {}}

    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()
    
    return response.json().get("orders", [])

def call_tracking_number(order_guid):
    api_key = os.getenv("WIX_API_KEY")
    site_id = os.getenv("SITE_ID")

    if not api_key:
        raise ValueError("WIX_API_KEY is not set")
    if not site_id:
        raise ValueError("SITE_ID is not set")

    # Set the Wix API Key
    API_KEY = api_key 
    # Set the Site ID from 
    SITE_ID = site_id
    
    url = f"https://www.wixapis.com/ecom/v1/fulfillments/orders/{order_guid}"

    headers = {
        "Authorization": API_KEY,
        "wix-site-id": SITE_ID,
        "Content-Type": "application/json"
    }

    return requests.get(url, headers=headers)

    #if response.status_code != 200:
    #    return None
    #data = response.json()
    #fulfillments = data.get("orderWithFulfillments", {}).get("fulfillments", []) 
    #tracking_numbers = []
    #for f in fulfillments:
     #   tracking = f.get("trackingInfo", {}).get("trackingNumber")
     #   if tracking:
      #          tracking_numbers.append(tracking)
    
    #return tracking_numbers
