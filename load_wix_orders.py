"""Load every existing Wix order into Supabase once.

Run this for the orders already in Wix. New orders after that go
through save_new_order.py.
"""

import requests

from get_cus_info import build_order_record
from store_order import build_conn, insert_order
from wix_api import _headers

WIX_SEARCH_URL = "https://www.wixapis.com/ecom/v1/orders/search"
PAGE_SIZE = 100


def fetch_wix_order():
    """Return every accepted Wix order, one page of 100 at a time.

    Used by:
    load_wix_orders()
    """
    orders = []
    cursor = None

    while True:
        paging = {"limit": PAGE_SIZE}
        if cursor:
            paging["cursor"] = cursor

        response = requests.post(
            WIX_SEARCH_URL,
            headers=_headers(),
            json={
                "search": {
                    "sort": [{"fieldName": "createdDate", "order": "DESC"}],
                    "cursorPaging": paging,
                }
            },
            timeout=60,
        )
        response.raise_for_status()
        body = response.json()
        page = body.get("orders") or []
        orders.extend(page)

        metadata = body.get("metadata") or {}
        cursor = (metadata.get("cursors") or {}).get("next")
        if not metadata.get("hasNext") or not cursor or not page:
            break

    return orders


def load_wix_orders():
    """Insert each existing Wix order. An order already stored is skipped.

    Used by:
    main()
    """
    orders = fetch_wix_order()
    with build_conn() as conn:
        for order in orders:
            record = build_order_record(order)
            insert_order(conn, record)


def main():
    """Run the one-time load."""
    load_wix_orders()


if __name__ == "__main__":
    main()
