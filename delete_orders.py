"""Drop the orders and order_items tables.

Use this when load_wix_orders.py stored the wrong rows.
Create the tables again from create_inandon_table.sql before the next load.
"""

import sys

from store_order import build_conn


def row_counts(conn):
    """Return the number of orders rows and order_items rows.

    Used by:
    delete_orders()
    """
    with conn.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM orders")
        orders = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM order_items")
        items = cursor.fetchone()[0]
    return orders, items


def delete_orders(remove):
    """Print the stored row counts. Drop both tables when remove is true.

    Used by:
    main()
    """
    with build_conn() as conn:
        orders, items = row_counts(conn)
        print("orders", orders)
        print("order_items", items)
        if not remove:
            return
        with conn.cursor() as cursor:
            cursor.execute("DROP TABLE IF EXISTS order_items, orders")
        conn.commit()
        print("dropped order_items and orders")


def main():
    """Print the row counts. Drop the tables when the command is delete."""
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "delete"):
        raise SystemExit("Usage: python3 delete_orders.py delete")
    delete_orders(remove=len(sys.argv) == 2)


if __name__ == "__main__":
    main()
