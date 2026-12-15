"""Save the newest Wix order into Supabase.

Run this when Wix reports a new order. It finds the newest accepted
order and writes that order to orders and order_items.
"""

from get_cus_info import get_newest_order
from store_order import build_conn, insert_order


def save_new_order():
    """Insert the newest Wix order and its products.

    A second run for the same order leaves the stored row in place.

    Used by:
    main()
    """
    record = get_newest_order()
    with build_conn() as conn:
        insert_order(conn, record)


def main():
    """Save the newest Wix order."""
    save_new_order()


if __name__ == "__main__":
    main()
