"""
Insert the newest Wix order into Supabase and read it back.

Uses the record from get_newest_order(). One orders row, plus one
order_items row per product. A second run finds the same order number
and only reads it. This script does not delete the order.

Usage:
    source venv/bin/activate
    source export.sh
    export DATABASE_URL='postgresql://...'
    python3 test_supa_db.py
"""

import os

import psycopg
from psycopg.types.json import Json

from get_cus_info import get_newest_order
from insert_order import item_rows, missing_required, order_row

database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise ValueError("DATABASE_URL is not set")

record = get_newest_order()
missing = missing_required(record)
if missing:
    raise ValueError(
        f"Wix order {record['order_id']} is missing {', '.join(missing)}"
    )

row = order_row(record)

with psycopg.connect(database_url) as conn:
    found = conn.execute(
        "SELECT id FROM orders WHERE order_id = %s",
        (row["order_id"],),
    ).fetchone()

    if found:
        order_row_id = found[0]
        print(f"order {row['order_id']} is already stored")
    else:
        order_row_id = conn.execute(
            """
            INSERT INTO orders (
                order_id, order_date, customer_first_name, customer_last_name,
                customer_email, customer_phone, delivery_address, state_postcode,
                est_delivery_date, act_delivery_date, est_delivery_days, act_delivery_days,
                ship_from, shipping_provider, tracking_number, sn_num
            ) VALUES (
                %(order_id)s, %(order_date)s, %(customer_first_name)s, %(customer_last_name)s,
                %(customer_email)s, %(customer_phone)s, %(delivery_address)s, %(state_postcode)s,
                %(est_delivery_date)s, %(act_delivery_date)s, %(est_delivery_days)s, %(act_delivery_days)s,
                %(ship_from)s, %(shipping_provider)s, %(tracking_number)s, %(sn_num)s
            )
            RETURNING id
            """,
            row,
        ).fetchone()[0]

        for item in item_rows(record):
            conn.execute(
                """
                INSERT INTO order_items (order_row_id, product_name, options)
                VALUES (%s, %s, %s)
                """,
                (order_row_id, item["product_name"], Json(item["options"])),
            )

        conn.commit()
        print(f"inserted order {row['order_id']}")

    saved = conn.execute(
        """
        SELECT o.order_id, o.customer_first_name, o.customer_last_name,
               o.state_postcode, i.product_name, i.options
        FROM orders o
        JOIN order_items i ON i.order_row_id = o.id
        WHERE o.id = %s
        """,
        (order_row_id,),
    ).fetchall()

    for saved_row in saved:
        print(saved_row)
