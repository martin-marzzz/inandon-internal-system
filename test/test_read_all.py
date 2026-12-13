"""Read every accepted Wix order. Usage: source export.sh && python3 test_read_all.py"""

import time

import requests

from wix_api import _headers

URL = "https://www.wixapis.com/ecom/v1/orders/search"
PAGE_SIZE = 100


def read_all_orders():
    """Follow Wix's next-page cursor until the store has no more orders."""
    orders = []
    cursor = None
    pages = 0
    started = time.perf_counter()

    while True:
        paging = {"limit": PAGE_SIZE}
        if cursor:
            paging["cursor"] = cursor

        response = requests.post(
            URL,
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
        pages += 1

        metadata = body.get("metadata") or {}
        cursor = (metadata.get("cursors") or {}).get("next")
        if not metadata.get("hasNext") or not cursor or not page:
            break

    seconds = time.perf_counter() - started
    return orders, pages, seconds


def main():
    orders, pages, seconds = read_all_orders()
    newest = orders[0].get("number") if orders else None
    oldest = orders[-1].get("number") if orders else None

    print(f"pages: {pages}")
    print(f"orders: {len(orders)}")
    print(f"newest: {newest}")
    print(f"oldest: {oldest}")
    print(f"seconds: {seconds:.1f}")


if __name__ == "__main__":
    main()
