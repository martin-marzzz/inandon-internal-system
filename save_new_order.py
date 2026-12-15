"""Save the newest Wix order into Supabase.

Run this when Wix reports a new order. It finds the newest accepted
order and writes that order to orders and order_items.
"""

from psycopg.types.json import Json

from get_cus_info import get_newest_order
from load_wix_orders import build_conn, item_rows, order_row


def save_new_order():
    """Insert the newest Wix order and its products.

    A second run for the same order leaves the stored row in place.

    Used by:
    main()
    """
    record = get_newest_order()
    row = order_row(record)
    products = item_rows(record)

    with build_conn() as conn:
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


def main():
    """Save the newest Wix order."""
    save_new_order()


if __name__ == "__main__":
    main()
