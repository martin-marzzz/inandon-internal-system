"""Print one database-ready order record. Usage: python3 get_by_order_num.py <order_number>"""

import json
import sys

from get_cus_info import get_order_by_number


if len(sys.argv) < 2:
    print("Usage: python3 get_by_order_num.py <order_number>")
    sys.exit(1)

record = get_order_by_number(sys.argv[1])
print(json.dumps(record, indent=2, ensure_ascii=False))
