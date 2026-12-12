"""
Insert real Wix orders into the orders and order_items tables.

Usage:
    source export.sh
    DATABASE_URL=postgresql://... python3 test_insert_orders.py

DATABASE_URL points at an empty Postgres database. The script creates the
tables from create_inandon_table.sql, then inserts the newest accepted orders.
An order that is missing a required column is rolled back, and the script
reports which column blocked it.
"""

import os
import sys
from collections import Counter
from pathlib import Path

import requests

import get_cus_info
from insert_order import item_rows, missing_required, order_row


SCHEMA_PATH = Path(__file__).with_name("create_inandon_table.sql")
ORDER_SEARCH_URL = "https://www.wixapis.com/ecom/v1/orders/search"


def main():
    get_cus_info.call_tracking_number = lambda order_guid: {
        "orderWithFulfillments": {"fulfillments": []}
    }

    orders = fetch_orders()
    failures = []

    with connect() as conn:
        apply_schema(conn)
        inserted = []
        rejected = []

        for raw in orders:
            record = get_cus_info.build_order_record(raw)
            missing = missing_required(record)
            try:
                with conn.transaction():
                    insert_record(conn, record)
            except Exception as exc:
                if not missing:
                    failures.append(
                        f"{record['order_id']} was rejected unexpectedly: {exc.__class__.__name__}"
                    )
                rejected.append((record["order_id"], missing))
                continue

            if missing:
                failures.append(
                    f"{record['order_id']} was stored even though it is missing {', '.join(missing)}"
                )
            inserted.append(record)

        by_number = {record["order_id"]: record for record in inserted}
        failures.extend(check_saved_orders(conn, by_number))
        failures.extend(check_constraints(conn))

    print(f"Wix orders read: {len(orders)}")
    print(f"Inserted: {len(inserted)}")
    print(f"Rejected: {len(rejected)}")
    reasons = Counter(column for _, missing in rejected for column in missing)
    for column, count in reasons.most_common():
        print(f"  missing {column}: {count}")

    no_address = [number for number, missing in rejected if "delivery_address" in missing]
    no_last = [number for number, missing in rejected if "customer_last_name" in missing]
    no_first = [number for number, missing in rejected if "customer_first_name" in missing]
    print(f"Rejected with no delivery address, first numbers: {', '.join(no_address[:8])}")
    print(f"Rejected with no last name: {', '.join(no_last)}")
    print(f"Rejected with no first name: {', '.join(no_first)}")

    with_postcode = sum(1 for record in inserted if order_row(record)["state_postcode"])
    print(f"Inserted with state_postcode: {with_postcode}")
    print(f"Inserted without state_postcode: {len(inserted) - with_postcode}")

    if failures:
        print("FAILED")
        for failure in failures:
            print(f"  {failure}")
        sys.exit(1)

    print("PASSED")


def connect():
    try:
        import psycopg
    except ImportError as exc:
        raise SystemExit("psycopg is required to run this insert test") from exc

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise SystemExit("DATABASE_URL is not set")
    return psycopg.connect(database_url)


def apply_schema(conn):
    conn.execute("DROP TABLE IF EXISTS order_items")
    conn.execute("DROP TABLE IF EXISTS orders")
    script = SCHEMA_PATH.read_text()
    for statement in script.split(";"):
        statement = statement.strip()
        if statement:
            conn.execute(statement)
    conn.commit()


def fetch_orders():
    api_key = os.getenv("WIX_API_KEY")
    site_id = os.getenv("SITE_ID")
    if not api_key or not site_id:
        raise SystemExit("WIX_API_KEY and SITE_ID must be set. Run: source export.sh")

    headers = {
        "Authorization": api_key,
        "wix-site-id": site_id,
        "Content-Type": "application/json",
    }
    orders = []
    cursor = None
    for _ in range(3):
        paging = {"limit": 100}
        if cursor:
            paging["cursor"] = cursor
        response = requests.post(
            ORDER_SEARCH_URL,
            headers=headers,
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
        orders.extend(body.get("orders") or [])
        metadata = body.get("metadata") or {}
        cursor = (metadata.get("cursors") or {}).get("next")
        if not metadata.get("hasNext") or not cursor:
            break
    return orders


def insert_record(conn, record):
    row = order_row(record)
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


def check_saved_orders(conn, by_number):
    failures = []
    for number, require_several, expect_option in (
        ("12282", False, "Storage"),
        ("12266", True, None),
        ("12283", False, None),
    ):
        record = by_number.get(number)
        if record is None:
            failures.append(f"{number} was not inserted")
            continue
        if require_several and len(record["line_items"]) < 2:
            failures.append(f"{number} has only {len(record['line_items'])} product in the Wix order")
        saved = conn.execute(
            """
            SELECT o.state_postcode, o.customer_email,
                   o.delivery_address, COUNT(i.id)
            FROM orders o
            LEFT JOIN order_items i ON i.order_row_id = o.id
            WHERE o.order_id = %s
            GROUP BY o.id
            """,
            (number,),
        ).fetchone()
        state_postcode, email, address, item_count = saved
        expected_count = len(record["line_items"])
        if item_count != expected_count:
            failures.append(f"{number} stored {item_count} products, expected {expected_count}")
        if not address:
            failures.append(f"{number} stored an empty delivery address")
        if not email:
            failures.append(f"{number} stored no email")
        built = order_row(record)["state_postcode"]
        if state_postcode != built:
            failures.append(f"{number} state_postcode is {state_postcode}, expected {built}")
        if expect_option:
            options = conn.execute(
                """
                SELECT i.options
                FROM order_items i
                JOIN orders o ON o.id = i.order_row_id
                WHERE o.order_id = %s
                """,
                (number,),
            ).fetchall()
            found = False
            for (value,) in options:
                parsed = value if isinstance(value, dict) else __import__("json").loads(value)
                if expect_option in parsed:
                    found = True
            if not found:
                failures.append(f"{number} options did not include {expect_option}")

    for number in ("12269", "12153"):
        if number in by_number:
            failures.append(f"{number} should have been rejected")
        found = conn.execute(
            "SELECT 1 FROM orders WHERE order_id = %s",
            (number,),
        ).fetchone()
        if found:
            failures.append(f"{number} is in the orders table")

    sample = by_number.get("12282")
    if sample:
        postcode = order_row(sample)["state_postcode"]
        print(f"Order 12282 state_postcode: {postcode}")
        print(f"Order 12282 products: {len(sample['line_items'])}")
        print(f"Order 12266 products: {len(by_number['12266']['line_items'])}")
        print(f"Order 12283 state_postcode: {order_row(by_number['12283'])['state_postcode']}")
    return failures


def check_constraints(conn):
    import psycopg

    failures = []
    for origin in ("GA", "CA", "CN"):
        with conn.transaction():
            conn.execute(
                "UPDATE orders SET ship_from = %s WHERE order_id = '12282'",
                (origin,),
            )
            saved = conn.execute(
                "SELECT ship_from FROM orders WHERE order_id = '12282'"
            ).fetchone()[0]
            if saved != origin:
                failures.append(f"ship_from {origin} was not stored")
            raise psycopg.Rollback()

    try:
        with conn.transaction():
            conn.execute(
                "UPDATE orders SET ship_from = 'TX' WHERE order_id = '12282'"
            )
        failures.append("ship_from TX was accepted")
    except psycopg.errors.CheckViolation:
        pass

    try:
        with conn.transaction():
            record = conn.execute(
                "SELECT order_date, customer_first_name, customer_last_name, delivery_address FROM orders WHERE order_id = '12282'"
            ).fetchone()
            conn.execute(
                """
                INSERT INTO orders (
                    order_id, order_date, customer_first_name, customer_last_name, delivery_address
                ) VALUES (%s, %s, %s, %s, %s)
                """,
                ("12282", record[0], record[1], record[2], record[3]),
            )
        failures.append("duplicate order 12282 was accepted")
    except psycopg.errors.UniqueViolation:
        pass

    try:
        with conn.transaction():
            conn.execute(
                "INSERT INTO order_items (order_row_id, product_name) VALUES (999999999, 'Extra')"
            )
        failures.append("a product with no order was accepted")
    except psycopg.errors.ForeignKeyViolation:
        pass

    with conn.transaction():
        conn.execute(
            """
            UPDATE orders
            SET customer_email = NULL, customer_phone = NULL, shipping_provider = 'UPS'
            WHERE order_id = '12282'
            """
        )
        email, phone, provider = conn.execute(
            """
            SELECT customer_email, customer_phone, shipping_provider
            FROM orders WHERE order_id = '12282'
            """
        ).fetchone()
        if email is not None or phone is not None:
            failures.append("email or phone could not be left empty")
        if provider != "UPS":
            failures.append(f"shipping_provider stored {provider}")
        raise psycopg.Rollback()

    order_row_id, item_count = conn.execute(
        """
        SELECT o.id, COUNT(i.id)
        FROM orders o
        JOIN order_items i ON i.order_row_id = o.id
        WHERE o.order_id = '12266'
        GROUP BY o.id
        """
    ).fetchone()
    conn.execute("DELETE FROM orders WHERE id = %s", (order_row_id,))
    conn.commit()
    left = conn.execute(
        "SELECT COUNT(*) FROM order_items WHERE order_row_id = %s",
        (order_row_id,),
    ).fetchone()[0]
    if left != 0:
        failures.append(f"deleting order 12266 left {left} products")
    else:
        print(f"Deleting order 12266 removed its {item_count} products")

    return failures


_PsycopgJson = None


def Json(value):
    global _PsycopgJson
    if _PsycopgJson is None:
        from psycopg.types.json import Json as PsycopgJson

        _PsycopgJson = PsycopgJson
    return _PsycopgJson(value)


if __name__ == "__main__":
    main()
