import os
import requests

api_key = os.getenv("WIX_API_KEY")

if not api_key:
    raise ValueError("WIX_API_KEY is not set")

print("API key loaded successfully")
