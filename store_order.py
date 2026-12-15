"""Shape one Wix order and write it to Supabase.

Both the one-time load and the new-order run use this file.
"""

import os

import psycopg
from psycopg.types.json import Json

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
    """Return the orders-table columns for one record.

    A missing first or last name becomes "no name". A missing delivery
    address becomes "no address".

    Used by:
    missing_required()
    insert_order()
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
    """Return one order_items row per product.

    Used by:
    missing_required()
    insert_order()
    """
    return [
        {
            "product_name": item["product_name"],
            "options": item["options"] or {},
        }
        for item in record["line_items"]
    ]


def missing_required(record):
    """Return required values that are still empty after the placeholders are filled.

    Used by:
    insert_order()
    """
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
    """Open the Supabase connection named by DATABASE_URL.

    Used by:
    load_wix_orders.load_wix_orders()
    save_new_order.save_new_order()
    """
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL is not set")
    return psycopg.connect(database_url)


def insert_order(conn, record):
    """Insert one order and its products.

    An order number already stored is left in place. An order still missing
    an order number, date, or product name is skipped.

    Used by:
    load_wix_orders.load_wix_orders()
    save_new_order.save_new_order()
    """
    missing = missing_required(record)
    if missing:
        print("skipped", record.get("order_id"), ", ".join(missing))
        return

    row = order_row(record)
    products = item_rows(record)
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM orders WHERE order_id = %s",
            (row["order_id"],),
        )
        if cursor.fetchone():
            print("already stored", row["order_id"])
            return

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
