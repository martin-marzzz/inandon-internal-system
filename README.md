# InAndOn Internal System Proposal

This project brings open-source, free technology into the InAndOn sales system. The aim is higher efficiency and better fault tolerance, at the lowest cost of running the system, and with room to increase sales.

## Phases

01. Analysis and Documentation

A short phase for documenting the current system and analyzing the current workflow, in order to decide what to keep.

02. Tool Testing and Plan

Find the right tools, programming language, and deployment plan. This step comes before real implementation. It takes some tests to find tools that fit the actual system. The implementation plan then sets the order of work. Some steps are prerequisites for others, and the system has to be built from the foundation, so a plan is necessary.

03. Deployment

Deploy the planned upgrades onto the real system. This phase can run into errors and get stuck. Trial and error is part of a real deployment, and those errors should be documented for the next upgrade. Testing also has to use real data.

## 01. Analysis of the Current System

Start with the current tools, services, and workflow. Describe the current setup, then identify what can be improved.

### Current Customer Order Process

Below is the process that runs after a customer places an order. The colored labels are the steps a person takes to handle one order. Each color is a different application: Wix, Google Drive, or Shipbae (the shipment company). The work is done by hand. Order details such as the address, item, and customer information are typed in manually. There have been a number of errors and typos.

```mermaid 
flowchart TD;
  classDef wixBlue fill:#0C6EFC,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef gooEx fill:#0F9D58,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef shipbae fill:#0F172A,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef cnEx fill:#086635,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef trackCom fill:#FFCC00,stroke:#D40511,stroke-width:2px,color:#D40511,font-weight:bold


  start([Customer Places an Order]);
  start-->Wix[/Get Order Details from Wix Website\]:::wixBlue;
  Wix-->UpdEx[/Update the InAndOn USA Excel\]:::gooEx
  UpdEx-->CheckGEx[/Check on Google Drive for Stock Level\]:::gooEx;
  CheckGEx-->dShip{Decide Shipping Origin and Check Stock};
  dShip-->USW[US Local Warehouse];
  dShip-->CNF[China Factory];
  USW-->proLabel[/Create Shipping Label/];
  proLabel-->CrtShipLabel[/Create Shipping Label on Shipbae\]:::shipbae;
  CrtShipLabel-->GAW[GA Warehouse Eastern Orders];
  CrtShipLabel-->CAW[CA Warehouse Western Orders];
  CNF-->CNOrder[/Order from InAndOn China/];
  CNOrder-->MachineOrder[/Ordering Machine on Excel\]:::cnEx;
  MachineOrder-->ImEx[/Import Excel File for Ordering/];
  ImEx-->UploadEx[/Upload Shipment Excel Form to Ship Company\]:::cnEx;
  UploadEx-->SeShipCom[Send to Shipping Company];
  GAW & CAW & SeShipCom-->Shipment[Ship via UPS/DHL/FedEx];
  Shipment-->TrackingNum[/Tracking the Shipment Status\]:::trackCom;
  TrackingNum-->End([Customer Shipment Pick Up]);
```
### Subscription Requests

This process is more straightforward. It takes a customer's subscription details and asks the provider to activate the subscription. That makes it a better candidate for an automated system. It also includes an SN entry step, which is an easy place for human error.

```mermaid
flowchart TD;
  classDef wixBlue fill:#0C6EFC,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef gooEx fill:#0F9D58,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef cnEx fill:#086635,stroke:#000000,stroke-width:2px,color:#FFFFFF

  start([Customer Places a Subscription Order]);
  start-->Wix[/Get Subscription Details\]:::wixBlue;
  Wix-->Payment[/Payment Tab/]:::wixBlue;
  Wix-->Order[/Order Tab/]:::wixBlue;
  Payment & Order-->UpdateEx[/Update the Sub Customer to Google Drive\]:::gooEx;
  UpdateEx-->Submit[/Submit Sub to WeChat Group\]:::cnEx;
  Submit-->confirm[Confirming the Sub is Granted];
  confirm-->priceRecord[/Update the Price after Sub is Done\]:::gooEx;
  priceRecord-->End([Subscription Completed]);
  
```

### Express Song Request

This service lets a customer request a song that is not listed on the machine. Youka turns a non-karaoke song into a video with lyrics and the vocal removed. The customer can then download the karaoke video from the cloud onto their own machine.

```mermaid
flowchart TD;
  classDef wixBlue fill:#0C6EFC,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef youkaC fill:#7C3AED,stroke:#C4B5FD,stroke-width:2px,color:#FFFFFF,font-weight:bold
  classDef gdrive fill:#1A73E8,stroke:#174EA6,stroke-width:2px,color:#FFFFFF,font-weight:bold


  start([Customer Request Song]);
  start-->Wix[/Getting Song Request from Order Tab\]:::wixBlue;  
  Wix-->getLink[Getting the Song URL from the Manager Portal];
  getLink-->youka[/Use the Link to Generate Karaoke Video on Youka/]:::youkaC;
  youka-->karaLink[/Upload the Video to Google Cloud Storage\]:::gdrive;
  karaLink-->sendCus([Send the Cloud Link that Store the processed Video to Customer]);
```

To sum up, these are the main day-to-day jobs. The repeated steps can be replaced by automation scripts, and even by an AI helper. Even when the daily workload is not high, the gain is fewer errors. Manual entry across platforms often mistakes customer addresses and SN numbers. Managing these processes can shift from typing data to checking it in more detail. That raises efficiency and frees time for other work.

### Tools in Use

- Wix Web Dashboard
- Google Drive Excel (Order Record)
- Google Drive Excel (Subscription Record)
- Shipbae (Create Shipping Label)
- WeChat Chat Group (Machine Factory)
- WeChat Chat Group (China Shipping Company)
- Youka (Generate Karaoke Songs)

### Where to Improve

**Upgrade purposes**
- Handle sales requests on time
- Automation
- Reduce human errors

**Main management dashboard**

An overview of the whole system that shows processes and sales in one place. It gives a clearer view of the store and makes it easier to track each product and delivery.

**Database: Supabase**

Records live in the database, which stores, organizes, and retrieves information reliably. Other tools can connect to it, including a dashboard. An AI tool can also connect to it to analyze stock and produce responses.

**Wix Web API**

The main source of information is the Wix portal. An API key can read sales and customer details and update our own database.

## 02. Tool Testing and Plan

### Tool Testing

1. **Wix API key**
- Read one page of orders
- Read every order in the store
- Turn one raw order into the stored columns: names, address, state and postcode, and one row per product
- Keep product options, such as storage and accessories, from `descriptionLines`
- Look up one order by its order number
- Read tracking for one order
- A Wix automation sends the order UUID to Supabase with Send HTTP request
- Writing back to the store is still open

2. **Database: Supabase**
- Connect from the terminal with the session-pooler URI
- Create `orders` and `order_items`
- Insert one real Wix order and read that row back
- Run the same order again and confirm the stored row is left in place
- Store a missing first name, last name, or delivery address as `no name` or `no address`
- Load every existing Wix order once. This run has not been done yet
- Save the newest order when a new order is reported
- Update an order when the Edge Function receives its UUID

3. **Dashboard interface design**
- Use React to build the dashboard
- Test the connection to the database (local first)
- Read JSON files

***Testing the API key***

[Wix order search](./wix_api.py)

The first standalone test file, `api_orders.py`, was removed. The order read now lives in `wix_api.py`.

Purpose: test the API key as the Wix user and retrieve orders with an API call.

What it gets: order number, customer names, address, and line items.

Result: the key works and can access Orders. A full read returned 23 pages and 2284 orders, from order 12284 down to 10001.

Security concern: each API key should have only the permission it needs. For example, an Orders API key can access only order data.

API key: `WIX_API_KEY` and `SITE_ID` are stored outside the repo and loaded with `export` in the terminal before the Python code runs.

***Testing wix_api.py***

[Reusable Wix API calls](./wix_api.py)

Purpose: shared calls for an order search and for shipment tracking. Other files import these instead of building a new request.

Tracking is looked up by the Wix id, not the order number. A new order has none. Many fulfilled orders also come back empty, because the label is made in Shipbae.

***Shaping one order***

[Turn one Wix order into the stored record](./get_cus_info.py)

`get_new_order.py` was removed. Shaping the order now lives in `get_cus_info.py`.

Purpose: build the names, delivery address, `state_postcode`, and one product row per item. `descriptionLines` become the options object, such as storage and accessories. Missing values stay empty here. Delivery dates, `ship_from`, and `sn_num` stay empty for a later update.

***Lookup by order number***

[Print one order by its number](./get_by_order_num.py)

Purpose: fetch one order by the number passed on the command line and print the same record that is stored. Run it as `python3 get_by_order_num.py 12284`.

***Creating the tables***

[orders and order_items](./create_inandon_table.sql)

Purpose: define the two tables. `orders` is one row per Wix order. `order_items` is one row per product, and `options` holds that product's choices as JSON.

Result: the tables were created in the Supabase SQL Editor. The connection uses the session-pooler URI. The username is `postgres.<project-ref>`, and the password is the database password.

***Inserting an order***

[Shared insert into orders and order_items](./store_order.py)

Purpose: write one shaped order and its products. A missing first or last name is stored as `no name`. A missing delivery address is stored as `no address`. If that order number is already stored, the row is left in place. An order with no number, no date, or no product name is skipped.

***One-time load***

[Load every existing Wix order once](./load_wix_orders.py)

Purpose: read every accepted order and insert each one through the shared insert. This run has not been done yet. Orders that arrive after it go through the Edge Function `wix-order`.

***Saving the newest order***

[Save the newest Wix order](./save_new_order.py)

Purpose: take the newest accepted order, with no order number passed in, and insert it. A second run for the same order leaves the stored row in place. This file is a manual run on a machine that has the keys. New orders from the store go through the Edge Function below.

***Wix and Supabase connectivity***

[Save one Wix order from its UUID](./supabase/functions/wix-order/index.ts)

A Wix automation uses the action Send HTTP request. The body is JSON, and `order_id` is the Wix order UUID, the long id on that order.

```json
{"order_id":"35ff008b-b5ae-4ffb-ad1a-ff55eaa830b6"}
```

That request is received by the Edge Function `wix-order`. The UUID is the lookup key. The function then asks Wix for the full order with Get Order, `GET https://www.wixapis.com/ecom/v1/orders/{uuid}`. The headers are the InAndOn API key and the site id, the same pair the Python scripts use. A second call reads fulfillments for that UUID and keeps the tracking number and shipping provider when Wix has them. VIP subscriptions and labels made in Shipbae often have no tracking, and the order is still saved.

```mermaid
flowchart LR
  Wix[/Wix: Send HTTP request\]
  Edge[Supabase Edge Function wix-order]
  Api[/Wix: Get Order by UUID\]
  Db[(orders and order_items)]

  Wix -->|order UUID| Edge
  Edge -->|ask for the order| Api
  Api -->|order details| Edge
  Edge -->|insert or update| Db
```

The function then writes the database. `orders.order_id` stores the Wix order number, such as `12290`. The row also stores the date, both names, email, phone, delivery address, billing address, `state_postcode`, shipping provider, and tracking number. Each product becomes one `order_items` row, and `descriptionLines` become the options object. A missing first or last name is stored as `no name`. A missing delivery address is stored as `no address`.

A later request for the same order number updates those Wix fields and replaces the product rows. Comments, ship-from, the serial number, and the delivery dates already stored on the row stay as they are.

`WIX_API_KEY` and `SITE_ID` are Supabase secrets. The database write uses the service role, which needs access to both tables. That access is granted in [create_inandon_table.sql](./create_inandon_table.sql).

Result: a dashboard test with UUID `35ff008b-b5ae-4ffb-ad1a-ff55eaa830b6` loaded order 12290 from Wix. Wix's own Test button sends a sample UUID that is not an order in the store, so that call cannot load one. A real order UUID is the one that continues into the database update.

[Read-only Wix check](./supabase/functions/wix-connection/index.ts)

Purpose: confirm the same key and site id from Supabase by reading the newest orders. This check only reads. It leaves the database unchanged.

### Plan

The work so far is three steps. Each one finishes before the next starts.

**01. Test the Wix API connection**

Confirm the API key can read the store. [wix_api.py](./wix_api.py) searches orders and reads tracking. A full read returned 23 pages and 2284 orders, from order 12284 down to 10001. [get_cus_info.py](./get_cus_info.py) turns one raw order into names, address, `state_postcode`, and one product row per item, including options from `descriptionLines`. [get_by_order_num.py](./get_by_order_num.py) fetches one order by its number.

**02. Build the database**

Define where those orders are stored. [create_inandon_table.sql](./create_inandon_table.sql) creates `orders` (one row per Wix order) and `order_items` (one row per product, with options as JSON). The tables were created in the Supabase SQL Editor. The terminal connects with the session-pooler URI. The username is `postgres.<project-ref>`, and the password is the database password.

**03. Initialize the database**

Write Wix orders into the tables. [store_order.py](./store_order.py) inserts one order and its products. A missing first or last name is stored as `no name`, and a missing delivery address as `no address`. An order number already stored is left in place. One real Wix order was inserted and read back. [load_wix_orders.py](./load_wix_orders.py) is the one-time load of every existing order. That run has not been done yet. [save_new_order.py](./save_new_order.py) is the later run: it takes the newest accepted order and inserts that one.
