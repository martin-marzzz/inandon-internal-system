"""Map one Wix order record onto the orders and order_items tables."""


def state_postcode(state_code, postal_code):
    """Short state plus postal code, such as CA92145. Spaces in the postal code are removed."""
    state = _text(state_code)
    postal = _text(postal_code)
    if postal:
        postal = postal.replace(" ", "")
    if not state or not postal:
        return None
    return f"{state}{postal}"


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
    """Column values for one orders row. ship_from is chosen later, so it stays empty here."""
    row = {column: record[column] for column in ORDER_COLUMNS}
    if ship_from is not None:
        row["ship_from"] = ship_from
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
    """Required orders columns that this Wix record does not have."""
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


def _text(value):
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None
