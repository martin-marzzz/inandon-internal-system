import os
import requests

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

# An empty query = return recent orders
payload = {
    "search": {}
}

response = requests.post(url, headers=headers, json=payload)

print("Status Code:", response.status_code)

if response.status_code == 200:
    orders = response.json().get("orders", [])
    print("✅ Connection successful!")
    
else:
    print("❌ Failed")
    print(response.text)
