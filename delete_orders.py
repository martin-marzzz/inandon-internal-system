"""Delete every order stored in Supabase.

Use this when load_wix_orders.py stored the wrong rows.
order_items are removed with those orders. The tables stay.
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
    """Print the stored row counts. Remove those rows when remove is true.

    Used by:
    main()
    """
    with build_conn() as conn:
        orders, items = row_counts(conn)
        print("orders", orders)
        print("order_items", items)
        if not remove:
            return
        if orders == 0 and items == 0:
            print("nothing to delete")
            return
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM orders")
        conn.commit()
        orders, items = row_counts(conn)
        print("orders left", orders)
        print("order_items left", items)


def main():
    """Print the row counts. Delete them when the command is delete."""
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "delete"):
        raise SystemExit("Usage: python3 delete_orders.py delete")
    delete_orders(remove=len(sys.argv) == 2)


if __name__ == "__main__":
    main()
