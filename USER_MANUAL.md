# How to run the order scripts

Run these from the project folder, in one terminal. A new terminal does not keep the keys, so repeat the setup there before the next command.

The scripts print customer names, email, phone, and address. Do not paste that output into chat or a shared log.

## 0. Setup

Create the virtual environment once, then install the two libraries the scripts import.

```bash
python3 -m venv venv
source venv/bin/activate
pip install requests psycopg
```

On a later run, only the activate line is needed:

```bash
source venv/bin/activate
```

Three values have to be in the environment. They stay outside the repo.

| Name | What it is |
| --- | --- |
| `WIX_API_KEY` | Wix API key that can read orders |
| `SITE_ID` | Wix site id |
| `DATABASE_URL` | Supabase session-pooler URI |

`DATABASE_URL` comes from the Supabase dashboard: Project → Connect → Session pooler. The user is `postgres.<project-ref>`, not `postgres`. The password is the database password. If that password contains `@`, `#`, `%`, or `:`, encode those characters in the URI.

In the same terminal, set the three names. Replace each placeholder with the real value. Do not commit these lines.

```bash
export WIX_API_KEY="<your Wix API key>"
export SITE_ID="<your Wix site id>"
export DATABASE_URL="<your Supabase session-pooler URI>"
```

Step 1 needs the two Wix names. Steps 2 and 3 also need `DATABASE_URL`.

The tables have to exist before an insert. They are created once, in the Supabase SQL Editor, from `create_inandon_table.sql`. A second run of that file fails because the tables are already there.

## 1. Search by order number

This reads one order from Wix and prints it as JSON. It does not write to the database.

```bash
python3 get_by_order_num.py 12284
```

Replace `12284` with the order number. The script also asks Wix for that order's tracking number.

If the number is missing, the command stops with:

```text
Usage: python3 get_by_order_num.py <order_number>
```

If Wix has no order with that number, it raises `LookupError`.

## 2. Test the database connection

This only checks that `DATABASE_URL` can open Supabase. It does not insert a row.

```bash
python3 -c "import os, psycopg
with psycopg.connect(os.environ['DATABASE_URL']) as conn:
    print(conn.execute('select 1').fetchone())"
```

A working connection prints `(1,)`.

If `DATABASE_URL` is missing, Python raises `KeyError`. If the user or password is wrong, Postgres reports `password authentication failed`. On the session pooler the user must be `postgres.<project-ref>`.

## 3. Insert orders

Both commands use the same insert. A missing first or last name is stored as `no name`. A missing delivery address is stored as `no address`. An order number already stored is left in place. An order with no number, no date, or no product name is skipped.

Each order prints one of these lines:

```text
inserted 12284
already stored 12284
skipped 12284 order_id, order_date
```

### One newest order

```bash
python3 save_new_order.py
```

This takes the newest accepted Wix order. No order number is passed in. Run it again for the same order and the line is `already stored`.

### Every existing order, once

```bash
python3 load_wix_orders.py
```

This reads every accepted order, asks Wix for tracking on each one, and inserts each order. The store is about 2284 orders, so this run is slow. An order already stored is skipped, so a run that stops in the middle can be started again.

Orders that arrive after this load go through `save_new_order.py`.

## 4. Drop the tables

Use this when `load_wix_orders.py` stored the wrong rows. It drops `order_items` and `orders`.

Print the row counts:

```bash
python3 delete_orders.py
```

Drop the tables:

```bash
python3 delete_orders.py delete
```

A finished drop prints `dropped order_items and orders`. Create the tables again from `create_inandon_table.sql` in the Supabase SQL Editor before the next load. A new table starts its `id` at 1.
