"""Print one database-ready Wix order.

Pass the order number on the command line.
"""

import json
import sys

from get_cus_info import get_order_by_number


def main():
    """Print the order named on the command line."""
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 get_by_order_num.py <order_number>")

    record = get_order_by_number(sys.argv[1])
    print(json.dumps(record, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
