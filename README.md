# InAndOn Internal System Proposal

The project is integrating the open-source and free technology onto the InAndOn sales system. It is trying the increase the efficiency and fault tolerant. Aim to spend the minimum cost to manage the system and increase sales. 

## Phrases

01. Analysis and Documentation

A quick phrases, documenting the current system, running a detailed analysis on the current workflow and system. To determine what should keep or not.

02. Tool Testing and Plan 

Finding the right tools, code language, deploy plan. It is the step before real implementation, it takes some tests to find the right tools that fit the actual system. Then, the implementation plan, some steps are prerequisite or depending on things. It must build from the foundation. Therefore, the plan of implementation is necessary. 

03. Deployment

Deploy the planned upgrades onto the real system, it might encounter errors and stuck during this phrases. It need a trial and errors on the real deployment step, which is important that documenting the errors for the next upgrades. It requires to work on the real data as the testing as well. 

## 01 Analysis the Current System

Starting with the current tools, service, and workflow. It is the description on the current setup, then it could identify the parts and things could be improved. 

### Current Customer Order Process

Below, it is ordering process it takes when the customer placed an order. The colored label is showing the user's steps need to take for handling one order. And the different colored means different application like Wix, Google Drive and Shipbae (Shipment Company). It is all done by hands and manually inserting the order details like address, item, customer details. There were numbers of error and typo in the past. 

```mermaid 
flowchart TD;
  classDef wixBlue fill:#0C6EFC,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef gooEx fill:#0F9D58,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef shipbae fill:#0F172A,stroke#000000,stroke-width:2px,color:#FFFFFF
  classDef cnEx fill:#086635,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef trackCom fill:#FFCC00,stroke:#D40511,stroke-width:2px,color:#D40511,font-weight:bold


  start([Customer Places an Order]);
  start-->Wix[/Get Order Details from Wix Website\]:::wixBlue;
  Wix-->UpdEx[/Update the InAndOn USA Excel\]:::gooEx
  UpdEx-->CheckGEx[/Check on Google Drive for Stock Leve\]:::gooEx;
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
  TrackingNum-->End([Cusotmer Shipment Pick Up]);
```
### Handle Subscription Requires

This process is more straight forwarded, it is getting the subscription detail on a customer then requires activate from the provider. It means that is easier and possible to be replaced by automation system. It has the SN entering step as well, which is easier to have human errors.

```mermaid
flowchart TD;
  classDef wixBlue fill:#0C6EFC,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef gooEx fill:#0F9D58,stroke:#000000,stroke-width:2px,color:#FFFFFF
  classDef cnEx fill:#086635,stroke:#000000,stroke-width:2px,color:#FFFFFF

  start([Customer Place Subscription Order]);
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

It is a service provide for the customer for requesting song that is not listed on the machine. Youka provides the service for generating from non-karaoke song to video that is having lyrics and removing vocal. Hence, customer could download the karaoke video from the cloud onto their own machine.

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

To sum up, these are the main day-to-day jobs, and I see the repeated process could be replaced by automation script and even AI-helper to manage. Unless the workload for a day is not high, the advantage I see is reducing the errors. It is the common mistakes could be caused by manual entering the details with the cross platforms, like the customer's addresses and SN numbers. Hence, to manage those processes could transform from entering data to checking the information in more detail. It increases the work efficiency and reduce the workload to focus on other areas.

### List of Tools are Using

- Wix Web Dashboard
- Google Drive Excel (Order Record)
- Google Drive Excel (Subscription Record)
- Shopbae (Create Shipping Label)
- WeChat Chat Group (Machine Factory)
- WeChat Chat Group (China Shipping Company)
- Youka (Generate Karaoke Songs)

### Where to Improve 

**Upgrade Purposes**
- Handle Sales Requests On-time
- Automation 
- Reduce Human Errors

**Main Management Dashboard**

An overview of the whole system, it shows processes and sales all-in-one. It has the better view of the store, easier to keep track on the each product and delivery. 

**Database Supabase**

Keeping the record on the database, it provides service to store, organise and retrieve information reliably. It is capable to make connection with other tools like accessing the database from dashboard interface. And there is possible connection to AI tool for analysing the stock and run responses.

**Wix Web API**

The main source of information is from the Wix portal. To connect the API key can access the sales and customer detail for updating the own database. 

## 02 Tool Testing and Plan

### Tool Testing

1. **Wix API key**
- test reading on the store
- test writing on the store
- test functions (ex trigger on new order)
- retrieve and tidy the output data from Wix key 

2. **Database -> Supabase**
- download Supabase server 
- hosting database 
- create table 
- insert data -> from Wix retrieved data 

3. **Dashboard Interface Design**
- use React to build dashboard
- test the connection from the database (local first)
- JASON file reading

***Testing on API Key***

[Python code testing on the API Key connect to Order](./api_orders.py)

Purpose: testing on the API Key as the WIX user to retrieve data by the API call. 

Security Concern: each API Key would "just enough" permission to perform the work. Like "Order" API Key only can access the order data and tab.

API Key: it stores in separate text file, `export` in terminal for using in python code. 

To get: retrieving target columns, ex order number, customer names, item

Result: tested the api key connection is working to access the Orders

***Testing on wix_api.py***

[Reusable WIX api call python](./wix_api.py)

Purpose: it the reusable function for other specific call on the data. It builds the connection from the local to the data destination.

***Testing on Getting the New Order on WIX***

[Getting the Newest Order Details](./get_new_order.py)

Purpose: get the newest entered order in the form that able get he details. It is for the later use of the WIX trigger then run this code, then insert to the database. 

Note(up to): try to get the descriptionLine -> the storage and additional accessories / database table creation ver 1 is save but need to add new column / add a new function for searching by order number (for testing) / Next? get Wix data to insert supabase / api create sql

### Plan
