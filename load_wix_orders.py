"""
Load Wix orders into the Supabase orders and order_items tables.

order_row() copies one formatted order into the orders columns. A missing
first or last name is stored as "no name", and a missing delivery address
as "no address". item_rows() builds one order_items row per product.
"""
import os
import requests

import psycopg
from psycopg.types.json import Json

from get_cus_info import build_order_record, get_newest_order
from wix_api import _headers

WIX_SEARCH_URL = "https://www.wixapis.com/ecom/v1/orders/search"
PAGE_SIZE = 100

ORDER_COLUMNS = (
    "order_id",
    "order_date",
    "customer_first_name",
    "customer_last_name",
    "customer_email",
    "customer_phone",
    "delivery_address",
    "state_postcode",
    "est_delivery_date",
    "act_delivery_date",
    "est_delivery_days",
    "act_delivery_days",
    "ship_from",
    "shipping_provider",
    "tracking_number",
    "sn_num",
)


def order_row(record, ship_from=None):
    """Column values for one orders row.

    A missing first or last name becomes "no name". A missing delivery
    address becomes "no address". ship_from stays empty until it is chosen.
    """
    row = {column: record[column] for column in ORDER_COLUMNS}
    if ship_from is not None:
        row["ship_from"] = ship_from
    if not row["customer_first_name"]:
        row["customer_first_name"] = "no name"
    if not row["customer_last_name"]:
        row["customer_last_name"] = "no name"
    if not row["delivery_address"]:
        row["delivery_address"] = "no address"
    return row


def item_rows(record):
    """One order_items row per product. Options are stored as a JSON object."""
    return [
        {
            "product_name": item["product_name"],
            "options": item["options"] or {},
        }
        for item in record["line_items"]
    ]


def missing_required(record):
    """Required values that are still empty after order_row() fills the placeholders."""
    row = order_row(record)
    missing = []
    for column in (
        "order_id",
        "order_date",
        "customer_first_name",
        "customer_last_name",
        "delivery_address",
    ):
        if not row[column]:
            missing.append(column)
    for item in item_rows(record):
        if not item["product_name"]:
            missing.append("product_name")
            break
    return missing

def build_conn():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL is not set")
    return psycopg.connect(database_url)

def fetch_wix_order():
    orders = []
    cursor = None

    while True:
        paging = {"limit": PAGE_SIZE}
        if cursor:
            paging["cursor"] = cursor

        response = requests.post(
            WIX_SEARCH_URL,
            headers = _headers(),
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
    record = get_newest_order()
    if not record:
        print("No orders found")
        return
    
    with build_conn() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM orders")
            print(cursor.fetchall())

if __name__ == "__main__":
    orders = fetch_wix_order()
    with build_conn() as conn:
        for order in orders:
            record = build_order_record(order)
            row = order_row(record)
            products = item_rows(record)
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO orders (
                        order_id, order_date, 
                        customer_first_name, customer_last_name, 
                        customer_email, customer_phone, 
                        delivery_address, state_postcode, 
                        est_delivery_date, act_delivery_date, 
                        est_delivery_days, act_delivery_days, 
                        ship_from, shipping_provider, tracking_number, 
                        sn_num
                    ) VALUES (
                        %(order_id)s, %(order_date)s, 
                        %(customer_first_name)s, %(customer_last_name)s,
                        %(customer_email)s, %(customer_phone)s, 
                        %(delivery_address)s, %(state_postcode)s,
                        %(est_delivery_date)s, %(act_delivery_date)s, 
                        %(est_delivery_days)s, %(act_delivery_days)s,
                        %(ship_from)s, %(shipping_provider)s, %(tracking_number)s, 
                        %(sn_num)s
                    )
                    RETURNING id
                    """,
                    row,
                )
                order_row_id = cursor.fetchone()[0]

                for product in products:
                    cursor.execute(
                        """
                        INSERT INTO order_items (
                            order_row_id, product_name, options
                        ) VALUES (%s, %s, %s)
                        """,
                        (order_row_id, product["product_name"], Json(product["options"])),
                    )
                
            conn.commit()
            print("inserted", row["order_id"])


    