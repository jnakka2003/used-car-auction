# Used Car Auction System: Design (from Milestone 2, corrected)

Source: Nakka,Joel_Milestone3.docx, Section 2. Diagrams are in docs/diagrams/.

## 1.0 Data Flow Diagrams

The data flow diagrams below show how data moves through the Used Car
Auction System. They use the Gane and Sarson notation from the textbook
(Figure 6-3).

### 1.1 Context Diagram

The context diagram shows the whole system as one process, labeled 0. It
has four sources/sinks and no data stores, because every data store is
inside the system boundary. Twenty-one data flows cross the boundary.

| **Source/Sink**      | **Role**                                                                                              | **Flows Into the System**                                    | **Flows Out of the System**                                                                   |
|----------------------|-------------------------------------------------------------------------------------------------------|--------------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| CUSTOMER             | A registered bidder who browses auctions and bids online or at the dealership kiosk.                  | Registration Data, Search Criteria, Online Bid               | Registration Confirmation, Auction Listing Details, Bid Status, Outbid Notice, Winning Notice |
| SALES STAFF          | Dealership salesperson who enters vehicles, manages listings, enters walk-in bids, and closes sales.  | Vehicle Data, Listing Request, Walk-In Bid                   | Listing Confirmation, Bid History, Closing Summary                                            |
| SALES MANAGER        | Approves vehicles for auction, sets reserve prices, approves second chance offers, and reads reports. | Eligibility Approval, Second Chance Decision, Report Request | Management Reports                                                                            |
| SYSTEM ADMINISTRATOR | Maintains staff accounts, roles, and system settings.                                                 | Staff Account Data, System Setting Change                    | Administration Confirmation                                                                   |

![context-diagram.png](diagrams/context-diagram.png)

*Figure 1. Context Diagram*

### 1.2 Level-0 Data Flow Diagram

The Level-0 diagram splits process 0 into seven major processes. All six
data stores show up here for the first time. At this level, processes
don't send data straight to each other. They share it through the data
stores, so each process runs when its own trigger happens. For example,
process 5.0 runs when an auction hits its closing time.

| **No.** | **Process**                 | **Description**                                                                                                                                                                                                                                                                                        |
|---------|-----------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1.0     | Register Customer           | Takes a new customer's sign-up data, checks that the email isn't already registered, saves the customer record, and confirms the registration.                                                                                                                                                         |
| 2.0     | Maintain Vehicle Inventory  | Saves details the vehicle sales staff enter and the sales manager's approval of auction eligibility and reserve price.                                                                                                                                                                                 |
| 3.0     | Manage Auction Listings     | Lets sales staff create, edit, schedule, or cancel listings for eligible vehicles. Lets customers search listings and view listing details.                                                                                                                                                            |
| 4.0     | Process Bids                | Takes online and walk-in bids and checks each one against the bid rules. Rejects a failing bid with the reason and the lowest amount that would be accepted. Saves an accepted bid and tells the previous leader they were outbid.                                                                     |
| 5.0     | Close Auctions              | Finds auctions that hit their closing time and locks them. Picks the highest bid, compares it to the reserve, saves the result, and notifies the winner and sales staff. If the winner does not complete the purchase, offers the vehicle to the next eligible bidder when the sales manager approves. |
| 6.0     | Generate Management Reports | Produces auction and inventory reports when the sales manager asks for them.                                                                                                                                                                                                                           |
| 7.0     | Administer System           | Lets the system administrator manage staff accounts and roles and change system settings like the default bid increment.                                                                                                                                                                               |

| **ID** | **Data Store**      | **Contents**                                            | **Updated By** | **Read By**        |
|--------|---------------------|---------------------------------------------------------|----------------|--------------------|
| D1     | Customer File       | One record per registered customer                      | 1.0            | 1.0, 4.0, 5.0      |
| D2     | Vehicle File        | One record per used vehicle in inventory                | 2.0            | 3.0, 5.0, 6.0      |
| D3     | Auction File        | One record per auction listing, including its result    | 3.0, 4.0, 5.0  | 3.0, 4.0, 5.0, 6.0 |
| D4     | Bid File            | One record per accepted bid                             | 4.0, 5.0       | 4.0, 5.0           |
| D5     | Employee File       | One record per staff, manager, or administrator account | 7.0            | 4.0                |
| D6     | System Setting File | One record per configurable system setting              | 7.0            | 3.0                |

**Balancing with the context diagram.** All 21 data flows on the context
diagram show up on the Level 0 diagram. Each one has the same name, the
same source/sink, and the same direction. Level 0 adds no new flows to
or from a source/sink. The two diagrams are balanced.

![level0-dfd.png](diagrams/level0-dfd.png)

*Figure 2. Level-0 data flow diagram*

### 1.3 Leveled Data Flow Diagrams

Most of the auction logic happens in processes 3.0, 4.0, and 5.0, so I
broke each one into a Level 1 diagram. Processes 1.0, 2.0, 6.0, and 7.0
each do one simple job, like saving a record or producing a report. I
left them as primitive processes at Level 0. Each subprocess gets its
number from its parent (3.1, 3.2, and so on). A balancing table follows
each Level 1 diagram. It traces every Level 0 flow of the parent process
to the subprocess that uses it.

#### 1.3.1 Level-1 Diagram for Process 3.0, Manage Auction Listings

| **No.** | **Subprocess**           | **Description**                                                                                                                                             |
|---------|--------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 3.1     | Validate Listing Request | Checks that the vehicle is marked eligible and that the starting price and closing time are valid. Uses the default bid increment if staff don't enter one. |
| 3.2     | Record Auction Listing   | Saves the new or changed listing to the Auction File and confirms the change to the staff member.                                                           |
| 3.3     | Search Auction Listings  | Finds auctions that match the customer's make, model, year, price, and mileage filters.                                                                     |
| 3.4     | Display Listing Details  | Pulls together auction data and vehicle details (photos, Buyers Guide link) and show the listing to the customer.                                           |

| **Level-0 Data Flow**   | **Level-0 Source and Destination** | **Level-1 Subprocess** |
|-------------------------|------------------------------------|------------------------|
| Listing Request         | SALES STAFF to 3.0                 | 3.1                    |
| Listing Confirmation    | 3.0 to SALES STAFF                 | 3.2                    |
| Search Criteria         | CUSTOMER to 3.0                    | 3.3                    |
| Auction Listing Details | 3.0 to CUSTOMER                    | 3.4                    |
| Vehicle Listing Data    | D2 Vehicle File to 3.0             | 3.1, 3.4               |
| Default Bid Increment   | D6 System Setting File to 3.0      | 3.1                    |
| Auction Data            | D3 Auction File to 3.0             | 3.3                    |
| Auction Listing         | 3.0 to D3 Auction File             | 3.2                    |

Internal flows between subprocesses are Valid Listing (3.1 to 3.2) and
Matching Auctions (3.3 to 3.4).

![level1-3.0-manage-listings.png](diagrams/level1-3.0-manage-listings.png)

*Figure 3. Level 1 diagram of process 3.0, Manage Auction Listings*

#### 1.3.2 Level-1 Diagram for Process 4.0, Process Bids

| **No.** | **Subprocess**       | **Description**                                                                                                                                                                                                                              |
|---------|----------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 4.1     | Receive Bid          | Takes a bid from a customer online, or from sales staff for a walk-in customer. Checks rules R1 and R2 below: the bidder is active and has accepted the bidder terms, and a walk-in bid comes from an active staff member.                   |
| 4.2     | Validate Bid Amount  | Locks the auction record and checks rules R3 to R5 below against the latest high bid. A bid that fails any rule is rejected and nothing is saved. Sends back the bid status: accepted, or rejected with the reason and the minimum next bid. |
| 4.3     | Record Accepted Bid  | Saves the accepted bid with a server timestamp, marks the previous leading bid as outbid, and updates the auction's current high bid.                                                                                                        |
| 4.4     | Notify Outbid Bidder | Looks up the outbid customer's email and sends the outbid notice.                                                                                                                                                                            |
| 4.5     | Display Bid History  | Shows sales staff the full bid history for an auction.                                                                                                                                                                                       |

| **Level-0 Data Flow** | **Level-0 Source and Destination** | **Level-1 Subprocess** |
|-----------------------|------------------------------------|------------------------|
| Online Bid            | CUSTOMER to 4.0                    | 4.1                    |
| Bid Status            | 4.0 to CUSTOMER                    | 4.2                    |
| Outbid Notice         | 4.0 to CUSTOMER                    | 4.4                    |
| Walk-In Bid           | SALES STAFF to 4.0                 | 4.1                    |
| Bid History           | 4.0 to SALES STAFF                 | 4.5                    |
| Staff Data            | D5 Employee File to 4.0            | 4.1                    |
| Bidder Data           | D1 Customer File to 4.0            | 4.1, 4.4               |
| Auction Data          | D3 Auction File to 4.0             | 4.2                    |
| Updated High Bid      | 4.0 to D3 Auction File             | 4.3                    |
| Previous Bid Data     | D4 Bid File to 4.0                 | 4.3, 4.5               |
| Bid Record            | 4.0 to D4 Bid File                 | 4.3                    |

Internal flows between subprocesses are Verified Bid (4.1 to 4.2),
Accepted Bid (4.2 to 4.3), and Outbid Bidder Data (4.3 to 4.4).

**Rejected bids.** A bid can be rejected at two points. Subprocess 4.1
checks who is bidding, and subprocess 4.2 checks the auction and the
amount. The rules run in the order below, and the first rule that fails
sets the message. Subprocess 4.2 checks R3 to R5 inside the same
database transaction that locks the auction record, so two bids sent at
the same moment are checked one after the other. If another bid is
accepted first, the second bid is checked against the new high bid and
is rejected under R5 if it is now too low.

| **Rule** | **Checked In** | **Bid Is Rejected When**                                                                                          | **Message in Bid Status**                                               |
|----------|----------------|-------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| R1       | 4.1            | Bidder account is inactive, or the bidder has not accepted the bidder terms                                       | Your account can’t place bids right now. Please contact the dealership. |
| R2       | 4.1            | Walk-in bid entered without an active Sales Staff or Sales Manager account                                        | Walk-in bids must be entered by an active staff account.                |
| R3       | 4.2            | Auction status is not Active (Scheduled, Closed, Sold, Cancelled, or No Qualifying Bid)                           | This auction is not open for bidding.                                   |
| R4       | 4.2            | Server time is at or after CloseDateTime, even if the closing job has not run yet                                 | Bidding closed at \[CloseDateTime\].                                    |
| R5       | 4.2            | Amount is below the minimum next bid: StartingPrice for the first bid, otherwise CurrentHighBid + MinBidIncrement | Your bid must be at least \$\[minimum next bid\].                       |

A rejected bid never changes CurrentHighBid, never changes another bid’s
status, and is not saved in D4 Bid File, so D4 holds accepted bids only.
The bid form also blocks amounts that are not valid money values (zero
or less, more than two decimal places) before the bid is sent. The
application log records each rejection with the time, bidder, auction,
and rule number so staff can answer questions from customers.

![level1-4.0-process-bids.png](diagrams/level1-4.0-process-bids.png)

*Figure 4. Level 1 diagram of process 4.0, Process Bids*

#### 1.3.3 Level-1 Diagram for Process 5.0, Close Auctions

| **No.** | **Subprocess**              | **Description**                                                                                                                                                                                                                                                                          |
|---------|-----------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 5.1     | Identify Expired Auctions   | Runs every minute. Picks out Active auctions whose CloseDateTime has passed, sets them to Closed, and records ClosedAt. From this point no bid can be accepted.                                                                                                                          |
| 5.2     | Determine Auction Winner    | Ranks the auction’s bids by amount, then by BidDateTime. If there are no bids, or the top bid is below the reserve price, sets the auction to No Qualifying Bid and the top bid to Reserve Not Met. Otherwise sets the top bid to Won, records FinalPrice, and sets the auction to Sold. |
| 5.3     | Notify Auction Winner       | Sends the winning notice to the customer. Sends the closing summary with the winner’s contact details to sales staff.                                                                                                                                                                    |
| 5.4     | Process Second Chance Offer | Runs only when the sales manager enters a Second Chance Decision. Marks the current winning bid Declined, finds the next eligible bid, marks it Second Chance, updates FinalPrice, and passes the new winner to 5.3. If no bid is eligible, sets the auction to No Qualifying Bid.       |

| **Level-0 Data Flow**  | **Level-0 Source and Destination** | **Level-1 Subprocess** |
|------------------------|------------------------------------|------------------------|
| Winning Notice         | 5.0 to CUSTOMER                    | 5.3                    |
| Closing Summary        | 5.0 to SALES STAFF                 | 5.3                    |
| Second Chance Decision | SALES MANAGER to 5.0               | 5.4                    |
| Expired Auction Data   | D3 Auction File to 5.0             | 5.1                    |
| Auction Result         | 5.0 to D3 Auction File             | 5.2, 5.4               |
| Auction Bid Data       | D4 Bid File to 5.0                 | 5.2, 5.4               |
| Bid Status Update      | 5.0 to D4 Bid File                 | 5.2, 5.4               |
| Reserve Price          | D2 Vehicle File to 5.0             | 5.2                    |
| Winner Contact Data    | D1 Customer File to 5.0            | 5.3                    |

Internal flows between subprocesses are Auction to Close (5.1 to 5.2),
Winner Data (5.2 to 5.3), and Winner Data (5.4 to 5.3).

**Auction closing rules.** The table below shows every auction status,
which process sets it, and where it can go next. Only these changes are
allowed.

| **Auction Status** | **Set By**                                              | **Meaning**                                           | **Can Change To**                                     |
|--------------------|---------------------------------------------------------|-------------------------------------------------------|-------------------------------------------------------|
| Scheduled          | 3.2, when a listing is saved with a future OpenDateTime | Listing saved; bidding not open yet                   | Active, Cancelled                                     |
| Active             | System, at OpenDateTime                                 | Accepting bids                                        | Closed; Cancelled only if no bids                     |
| Closed             | 5.1, at CloseDateTime                                   | Locked; result being decided                          | Sold, No Qualifying Bid                               |
| Sold               | 5.2, or 5.4 after a second chance offer                 | A qualifying winner is recorded and FinalPrice is set | No Qualifying Bid, if no buyer completes the purchase |
| No Qualifying Bid  | 5.2 or 5.4                                              | No bid met the reserve, or no eligible bidder is left | None. The vehicle can go into a new auction           |
| Cancelled          | 3.2, by sales staff                                     | Listing withdrawn before any bid was accepted         | None                                                  |

**Second chance rules.** Subprocess 5.4 handles a winner who does not
complete the purchase. It follows these rules:

- It starts only when the sales manager enters a Second Chance Decision.
  The system never makes an offer on its own.

- The winner’s bid changes from Won to Declined.

- The next eligible bid is the highest remaining bid, with ties going to
  the earlier BidDateTime. It must come from an active customer who has
  not already declined this vehicle, and it must meet the reserve price.
  Only each customer’s highest bid counts, so the offer always goes to a
  different person.

- That bid changes to Second Chance. FinalPrice changes to that bid
  amount, the customer gets a winning notice, and sales staff get a new
  closing summary.

- The customer has 48 hours to confirm with sales staff, as stated in
  the bidder terms. If the customer completes the purchase, the sales
  manager confirms it and the bid changes to Won. If the customer
  declines or does not answer, the sales manager can make another Second
  Chance Decision.

- If no eligible bid is left, the auction changes to No Qualifying Bid,
  FinalPrice is cleared, and the vehicle can be listed in a new auction.

![level1-5.0-close-auctions.png](diagrams/level1-5.0-close-auctions.png)

*Figure 5. Level 1 diagram of process 5.0, Close Auctions*

### 1.4 DFD Standards Check

I checked each diagram against the textbook's DFD rules in Tables 6-2
and 6-3. The table below sums up the results.

| **Rule**                            | **How the diagrams meet it**                                                                                                                                                                                                                                                     |
|-------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Process naming (verb + noun)**    | Every process name is an action verb plus a noun: Register Customer, Process Bids, Close Auctions, Validate Bid Amount, Notify Outbid Bidder.                                                                                                                                    |
| **Data flow naming (noun phrases)** | Every data flow name is a noun phrase that names the data, not the action: Online Bid, Bid Status, Auction Result, Winner Contact Data.                                                                                                                                          |
| **Data consistency (flows)**        | Flow names stay the same on every level. Online Bid enters process 0 on the context diagram, process 4.0 on Level 0, and subprocess 4.1 on Level 1. It always comes from CUSTOMER.                                                                                               |
| **Data conservation (flows)**       | Each process has at least one input and one output. Each process builds its output from its own inputs. Section 2.2 lists the data in each flow.                                                                                                                                 |
| **Data consistency (stores)**       | Every diagram uses the same six data stores (D1 to D6) with the same IDs and names. When a Level 0 process reads a store, at least one of its subprocesses reads that store under the same name.                                                                                 |
| **Data conservation (stores)**      | Every store gets both updated and read (see the store data table in Section 1.2). Flows into a store are updated. Flows out of a store are retrievals (rules N and O).                                                                                                           |
| **Diagram validity**                | No miracles (a process with only outputs) and no black holes (a process with only inputs). No flow goes straight between two stores, between a source/sink and a store, or between two sources/sinks (rules D, E, F, H). The diagrams use only the four Gane and Sarson symbols. |

## 2.0 Entity Relationship Diagram

The ERD follows the crow’s foot notation in Figure 7-3B of the textbook.
In each entity box, the primary key comes first (PK, underlined). The
foreign keys (FK) come next, then the rest of the attributes. Every
relationship is named in both directions, with a forward slash between
the two names. The first name reads from the entity on the left or top
of the line. The second name reads back from the other entity. For
example: CUSTOMER Places BID / BID Is placed by CUSTOMER.

CUSTOMER and AUCTION have a many-to-many relationship. A customer can
bid on many auctions, and an auction can get bids from many customers.
BID resolves this as an associative entity, like SUPPLIED ITEM in Figure
7-3B. BID stores the attributes that belong to the relationship itself:
the bid amount, when the bid came in, and its status.

![erd.png](diagrams/erd.png)

*Figure 6. Entity relationship diagram for the Used Car Auction System*

### 2.1 Entity and Data Store Alignment

Each entity matches exactly one data store on the DFDs, and each data
store holds exactly one entity.

| **Entity**     | **Data Store**         | **Updated By Process** | **Read By Process** |
|----------------|------------------------|------------------------|---------------------|
| CUSTOMER       | D1 Customer File       | 1.0                    | 1.0, 4.0, 5.0       |
| VEHICLE        | D2 Vehicle File        | 2.0                    | 3.0, 5.0, 6.0       |
| AUCTION        | D3 Auction File        | 3.0, 4.0, 5.0          | 3.0, 4.0, 5.0, 6.0  |
| BID            | D4 Bid File            | 4.0, 5.0               | 4.0, 5.0            |
| EMPLOYEE       | D5 Employee File       | 7.0                    | 4.0                 |
| SYSTEM_SETTING | D6 System Setting File | 7.0                    | 3.0                 |

### 2.2 Entity and Data Flow Alignment

The table below lists each data flow, and the entity attributes it
carries. Every attribute in a flow exists in the ERD. Every attribute
stored in an entity either comes in through at least one flow or gets
set by the system, like identity keys and timestamps.

| **Data Flow**                   | **Entity: Attributes Carried**                                                                                                                                       |
|---------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Registration Data**           | CUSTOMER: FirstName, LastName, EmailAddress, PhoneNumber, password (stored as PasswordHash), TermsAcceptedAt, RegistrationChannel                                    |
| **Registration Confirmation**   | CUSTOMER: CustomerID, FirstName, EmailAddress                                                                                                                        |
| **Existing Customer Email**     | CUSTOMER: EmailAddress                                                                                                                                               |
| **New Customer Record**         | CUSTOMER: all attributes                                                                                                                                             |
| **Vehicle Data**                | VEHICLE: VIN, Make, Model, ModelYear, Mileage, ExteriorColor, ConditionGrade, DateAcquired, AskingPrice, BuyersGuideURL                                              |
| **Eligibility Approval**        | VEHICLE: VehicleID, IsAuctionEligible, ReservePrice; EMPLOYEE: EmployeeID (stored as ApprovedByEmployeeID)                                                           |
| **Vehicle Record**              | VEHICLE: all attributes                                                                                                                                              |
| **Listing Request**             | AUCTION: VehicleID, StartingPrice, MinBidIncrement, OpenDateTime, CloseDateTime, AuctionStatus (for a cancel); EMPLOYEE: EmployeeID                                  |
| **Vehicle Listing Data**        | VEHICLE: VehicleID, Make, Model, ModelYear, Mileage, ConditionGrade, IsAuctionEligible, BuyersGuideURL                                                               |
| **Default Bid Increment**       | SYSTEM_SETTING: SettingName, SettingValue                                                                                                                            |
| **Auction Listing**             | AUCTION: AuctionID, VehicleID, CreatedByEmployeeID, StartingPrice, MinBidIncrement, OpenDateTime, CloseDateTime, AuctionStatus, CreatedAt                            |
| **Listing Confirmation**        | AUCTION: AuctionID, VehicleID, AuctionStatus, OpenDateTime, CloseDateTime                                                                                            |
| **Search Criteria**             | VEHICLE: Make, Model, ModelYear range, maximum Mileage; AUCTION: price range compared with CurrentHighBid or StartingPrice                                           |
| **Auction Data**                | AUCTION: AuctionID, VehicleID, StartingPrice, MinBidIncrement, OpenDateTime, CloseDateTime, AuctionStatus, CurrentHighBid                                            |
| **Auction Listing Details**     | AUCTION: AuctionID, CurrentHighBid, MinBidIncrement, CloseDateTime; VEHICLE: Make, Model, ModelYear, Mileage, ConditionGrade, BuyersGuideURL                         |
| **Online Bid**                  | BID: AuctionID, CustomerID, BidAmount                                                                                                                                |
| **Walk-In Bid**                 | BID: AuctionID, CustomerID, BidAmount, EnteredByEmployeeID (required for every walk-in bid)                                                                          |
| **Staff Data**                  | EMPLOYEE: EmployeeID, RoleCode, IsActive                                                                                                                             |
| **Bidder Data**                 | CUSTOMER: CustomerID, FirstName, EmailAddress, TermsAcceptedAt, IsActive                                                                                             |
| **Bid Status**                  | Accepted bid: BID: BidID, BidAmount, BidStatus; AUCTION: CurrentHighBid. Rejected bid: rule number, reason, and minimum next bid (calculated, not stored)            |
| **Previous Bid Data**           | BID: BidID, AuctionID, CustomerID, BidAmount, BidDateTime, BidSource, BidStatus                                                                                      |
| **Bid Record**                  | BID: all attributes for the new bid, plus BidStatus = Outbid for the previous leading bid                                                                            |
| **Updated High Bid**            | AUCTION: AuctionID, CurrentHighBid                                                                                                                                   |
| **Outbid Notice**               | CUSTOMER: FirstName, EmailAddress; AUCTION: AuctionID, CurrentHighBid                                                                                                |
| **Bid History**                 | BID: BidAmount, BidDateTime, BidSource, BidStatus, CustomerID                                                                                                        |
| **Expired Auction Data**        | AUCTION: AuctionID, VehicleID, CloseDateTime, AuctionStatus                                                                                                          |
| **Auction Bid Data**            | BID: BidID, CustomerID, BidAmount, BidDateTime, BidStatus                                                                                                            |
| **Reserve Price**               | VEHICLE: VehicleID, ReservePrice                                                                                                                                     |
| **Auction Result**              | AUCTION: AuctionID, AuctionStatus, FinalPrice, ClosedAt                                                                                                              |
| **Bid Status Update**           | BID: BidID, BidStatus (Won, Reserve Not Met, Declined, or Second Chance)                                                                                             |
| **Winner Contact Data**         | CUSTOMER: CustomerID, FirstName, LastName, EmailAddress, PhoneNumber                                                                                                 |
| **Winning Notice**              | CUSTOMER: FirstName, EmailAddress; AUCTION: AuctionID, FinalPrice                                                                                                    |
| **Closing Summary**             | AUCTION: AuctionID, VehicleID, AuctionStatus, FinalPrice, ClosedAt; CUSTOMER: FirstName, LastName, EmailAddress, PhoneNumber                                         |
| **Second Chance Decision**      | AUCTION: AuctionID; BID: BidID of the declined or confirmed bid; decision (offer to next bidder, or confirm sale; selection value, not stored); EMPLOYEE: EmployeeID |
| **Report Request**              | Report type and date range (selection values, not stored)                                                                                                            |
| **Vehicle Aging Data**          | VEHICLE: VehicleID, Make, Model, ModelYear, DateAcquired, AskingPrice, IsAuctionEligible                                                                             |
| **Auction Result Data**         | AUCTION: AuctionID, VehicleID, StartingPrice, OpenDateTime, ClosedAt, AuctionStatus, FinalPrice                                                                      |
| **Management Reports**          | VEHICLE and AUCTION data above, with days on lot, days to sale, and sell-through rate calculated at run time                                                         |
| **Staff Account Data**          | EMPLOYEE: FirstName, LastName, WorkEmail, WorkPhone, RoleCode, initial password, IsActive                                                                            |
| **System Setting Change**       | SYSTEM_SETTING: SettingName, SettingValue, SettingDescription                                                                                                        |
| **Employee Account Record**     | EMPLOYEE: all attributes                                                                                                                                             |
| **System Setting Record**       | SYSTEM_SETTING: all attributes, including UpdatedByEmployeeID and UpdatedAt                                                                                          |
| **Administration Confirmation** | EMPLOYEE: EmployeeID, RoleCode; or SYSTEM_SETTING: SettingName, SettingValue                                                                                         |
| **Valid Listing**               | AUCTION: the Listing Request attributes after validation, with MinBidIncrement filled in                                                                             |
| **Matching Auctions**           | AUCTION: AuctionID, VehicleID, CurrentHighBid, CloseDateTime for each match                                                                                          |
| **Verified Bid**                | BID: AuctionID, CustomerID, BidAmount, BidSource, EnteredByEmployeeID                                                                                                |
| **Accepted Bid**                | BID: Verified Bid attributes plus server BidDateTime                                                                                                                 |
| **Outbid Bidder Data**          | BID: CustomerID of the previous leader; AUCTION: AuctionID, CurrentHighBid                                                                                           |
| **Auction To Close**            | AUCTION: AuctionID, VehicleID                                                                                                                                        |
| **Winner Data**                 | BID: BidID, CustomerID, BidAmount; AUCTION: AuctionID, VehicleID, FinalPrice, AuctionStatus, ClosedAt                                                                |

### 2.3 Relationship Descriptions and Cardinality

The table describes each relationship in both directions. The ERD shows
minimum and maximum cardinality with crow's foot symbols. A bar means
one, a circle means zero (optional), and a crow's foot means many.

| **Relationship**          | **Entities**               | **Read One Way**                                                                                                                                                                     | **Read the Other Way**                                                                                                                                | **Cardinality**                                                                                   |
|---------------------------|----------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------|
| Places / Is placed by     | CUSTOMER to BID            | Each CUSTOMER may place zero or many BIDs.                                                                                                                                           | Each BID must be placed by one and only one CUSTOMER.                                                                                                 | CUSTOMER: 1..1 (mandatory one); BID: 0..M (optional many)                                         |
| Receives / Is placed on   | AUCTION to BID             | Each AUCTION may receive zero or many BIDs.                                                                                                                                          | Each BID must be placed on one and only one AUCTION.                                                                                                  | AUCTION: 1..1 (mandatory one); BID: 0..M (optional many)                                          |
| Is listed in / Lists      | VEHICLE to AUCTION         | Each VEHICLE may be listed in zero or many AUCTIONs over time, but in only one Scheduled or Active AUCTION at a time. A vehicle can be relisted after a cancelled or unsold auction. | Each AUCTION must list one and only one VEHICLE.                                                                                                      | VEHICLE: 1..1 (mandatory one); AUCTION: 0..M (optional many)                                      |
| Creates / Is created by   | EMPLOYEE to AUCTION        | Each EMPLOYEE may create zero or many AUCTIONs.                                                                                                                                      | Each AUCTION must be created by one and only one EMPLOYEE.                                                                                            | EMPLOYEE: 1..1 (mandatory one); AUCTION: 0..M (optional many)                                     |
| Enters / Is entered by    | EMPLOYEE to BID            | Each EMPLOYEE may enter zero or many BIDs for walk-in customers.                                                                                                                     | Each BID may be entered by zero or one EMPLOYEE. An online bid has no employee. A walk-in bid must have exactly one: the staff member who entered it. | EMPLOYEE: 0..1 (optional one; required when BidSource = Walk-In); BID: 0..M (optional many)       |
| Approves / Is approved by | EMPLOYEE to VEHICLE        | Each EMPLOYEE may approve zero or many VEHICLEs for auction.                                                                                                                         | Each VEHICLE may be approved by zero or one EMPLOYEE. A vehicle not yet approved has none. A vehicle marked eligible for auction must have one.       | EMPLOYEE: 0..1 (optional one; required when IsAuctionEligible = 1); VEHICLE: 0..M (optional many) |
| Updates / Is updated by   | EMPLOYEE to SYSTEM_SETTING | Each EMPLOYEE may update zero or many SYSTEM_SETTINGs.                                                                                                                               | Each SYSTEM_SETTING must be last updated by one and only one EMPLOYEE.                                                                                | EMPLOYEE: 1..1 (mandatory one); SYSTEM_SETTING: 0..M (optional many)                              |

**Conditional relationship rules.** Some optional relationships become
required in certain cases. Crow’s foot notation shows the minimum for
the relationship as a whole, so the ERD shows the EMPLOYEE end of Enters
and Approves as optional one (a circle and a bar). The rules below say
when the employee is required and how the database or the application
enforces it.

| **Relationship**             | **Rule**                                                                                                                                                              | **Enforced By**                                                                              |
|------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------|
| EMPLOYEE Enters BID          | BidSource = Online: EnteredByEmployeeID must be null. BidSource = Walk-In: EnteredByEmployeeID must name an active employee.                                          | CHECK constraint ck_bid_source_employee; active status checked by 4.1                        |
| EMPLOYEE Approves VEHICLE    | When IsAuctionEligible = 1, ApprovedByEmployeeID, EligibilityApprovedAt, and BuyersGuideURL must all have values.                                                     | CHECK constraint ck_vehicle_eligibility                                                      |
| VEHICLE Is listed in AUCTION | A vehicle must be eligible to be listed, and it can have only one Scheduled or Active auction at a time.                                                              | Checked by 3.1 before the listing is saved                                                   |
| EMPLOYEE roles               | Only Sales Staff or Sales Manager accounts create auctions and enter walk-in bids. Only the Sales Manager approves vehicles. Only the Administrator updates settings. | Checked by the application from RoleCode, since a CHECK constraint cannot read another table |

### 2.4 Primary and Foreign Keys

| **Entity**     | **Primary Key** | **Foreign Keys**                                                                                                                      |
|----------------|-----------------|---------------------------------------------------------------------------------------------------------------------------------------|
| CUSTOMER       | CustomerID      | None                                                                                                                                  |
| EMPLOYEE       | EmployeeID      | None                                                                                                                                  |
| VEHICLE        | VehicleID       | ApprovedByEmployeeID references EMPLOYEE.EmployeeID                                                                                   |
| AUCTION        | AuctionID       | VehicleID references VEHICLE.VehicleID; CreatedByEmployeeID references EMPLOYEE.EmployeeID                                            |
| BID            | BidID           | AuctionID references AUCTION.AuctionID; CustomerID references CUSTOMER.CustomerID; EnteredByEmployeeID references EMPLOYEE.EmployeeID |
| SYSTEM_SETTING | SettingID       | UpdatedByEmployeeID references EMPLOYEE.EmployeeID                                                                                    |

The system generates every primary key as an integer. That way the key
never changes and carries no business meaning. Natural keys that must
stay unique, like VIN, EmailAddress, WorkEmail, and SettingName, use
unique constraints instead.

### 2.5 Attributes

I pulled the attributes from the Milestone 1 scope, the user
requirements (UR-1 to UR-15), and the data flows above. Every attribute
is atomic. Days on lot is not stored. The system calculates it from
VEHICLE.DateAcquired, so the number is always current. I stored
CurrentHighBid on AUCTION on purpose. The listing page shows it on every
load, and the bid process updates it in the same transaction that saves
the bid. Section 3.0 lists the full definitions, data types, lengths,
and valid values.

## 3.0 Data Dictionary

**Purpose:** This data dictionary defines every entity and attribute in
the ERD for the Used Car Auction System. It follows the format of the
data dictionary sample on Canvas.

**Design notes:** Entity names are singular. Attributes are atomic. The
BID associative entity resolves the many-to-many relationship between
CUSTOMER and AUCTION.

**Data standards:** Data types follow MySQL 8.0 conventions (INT,
SMALLINT, VARCHAR, CHAR, DATE, DATETIME, DECIMAL, BIT), matching the
MySQL database chosen in Milestone 1. Money uses DECIMAL(10,2). DATETIME
columns use 6 digits of fractional seconds, DATETIME(6), so bids that
arrive in the same second still sort in order. All timestamps come from
the server clock. CHECK constraints enforce every domain that lists
values and every rule that compares columns in the same row. Rules that
depend on other rows, like the minimum next bid, are enforced by the
application inside the locked bid transaction.

### CUSTOMER

Stores each person who signs up to bid, online or at the showroom kiosk.
Data store: D1 Customer File.

| **Attribute**           | **Definition / Business Meaning**                    | **SQL Data Type** | **Size** | **Nulls** | **Domain / Mask**                       | **Key / Constraint**      |
|-------------------------|------------------------------------------------------|-------------------|----------|-----------|-----------------------------------------|---------------------------|
| **CustomerID**          | Unique identifier for each customer record           | INT               | 4 bytes  | No        | Positive whole number                   | PK, Identity              |
| **FirstName**           | Customer first name                                  | VARCHAR           | 50       | No        | Letters, spaces, hyphen, apostrophe     | Required                  |
| **LastName**            | Customer last name                                   | VARCHAR           | 50       | No        | Letters, spaces, hyphen, apostrophe     | Required                  |
| **EmailAddress**        | Email used for login and auction notices             | VARCHAR           | 254      | No        | Valid email format (name@domain.tld)    | Unique                    |
| **PhoneNumber**         | Primary contact phone number                         | VARCHAR           | 15       | No        | Digits only, 10 to 15; e.g., 6035551234 | Required                  |
| **PasswordHash**        | Hashed customer password; plain text is never stored | VARCHAR           | 255      | No        | Salted hash produced by the application | Required                  |
| **TermsAcceptedAt**     | Date and time the customer accepted the bidder terms | DATETIME          | 6        | No        | YYYY-MM-DD hh:mm:ss                     | Required before first bid |
| **RegistrationChannel** | Where the customer signed up                         | VARCHAR           | 10       | No        | Online, Kiosk                           | Check domain              |
| **RegisteredAt**        | Timestamp when the account was created               | DATETIME          | 6        | No        | YYYY-MM-DD hh:mm:ss                     | Default current timestamp |
| **IsActive**            | Whether the customer may sign in and bid             | BIT               | 1        | No        | 0 or 1                                  | Default 1                 |

### EMPLOYEE

Stores each dealership user account: sales staff, the sales manager, and
the system administrator. Data store: D5 Employee File.

| **Attribute**    | **Definition / Business Meaning**                         | **SQL Data Type** | **Size** | **Nulls** | **Domain / Mask**                         | **Key / Constraint**      |
|------------------|-----------------------------------------------------------|-------------------|----------|-----------|-------------------------------------------|---------------------------|
| **EmployeeID**   | Unique identifier for each employee account               | INT               | 4 bytes  | No        | Positive whole number                     | PK, Identity              |
| **FirstName**    | Employee first name                                       | VARCHAR           | 50       | No        | Letters, spaces, hyphen, apostrophe       | Required                  |
| **LastName**     | Employee last name                                        | VARCHAR           | 50       | No        | Letters, spaces, hyphen, apostrophe       | Required                  |
| **WorkEmail**    | Business email used for login and closing summaries       | VARCHAR           | 254      | No        | Valid email format (name@domain.tld)      | Unique                    |
| **WorkPhone**    | Business phone number                                     | VARCHAR           | 15       | Yes       | Digits only, 10 to 15; e.g., 6035551234   | ---                       |
| **RoleCode**     | System role that controls which screens the user can open | VARCHAR           | 20       | No        | Sales Staff, Sales Manager, Administrator | Check domain              |
| **PasswordHash** | Hashed employee password                                  | VARCHAR           | 255      | No        | Salted hash produced by the application   | Required                  |
| **CreatedAt**    | Timestamp when the account was created                    | DATETIME          | 6        | No        | YYYY-MM-DD hh:mm:ss                       | Default current timestamp |
| **IsActive**     | Whether the account is active                             | BIT               | 1        | No        | 0 or 1                                    | Default 1                 |

### VEHICLE

Stores each used vehicle in inventory, whether or not it ever goes to
auction. Data store: D2 Vehicle File.

| **Attribute**             | **Definition / Business Meaning**                                            | **SQL Data Type** | **Size** | **Nulls** | **Domain / Mask**                    | **Key / Constraint**                                                   |
|---------------------------|------------------------------------------------------------------------------|-------------------|----------|-----------|--------------------------------------|------------------------------------------------------------------------|
| **VehicleID**             | Unique identifier for each vehicle record                                    | INT               | 4 bytes  | No        | Positive whole number                | PK, Identity                                                           |
| **VIN**                   | Vehicle Identification Number                                                | CHAR              | 17       | No        | 17 letters and digits; no I, O, or Q | Unique                                                                 |
| **Make**                  | Manufacturer, such as Toyota                                                 | VARCHAR           | 30       | No        | Text                                 | Required                                                               |
| **Model**                 | Model name, such as Camry                                                    | VARCHAR           | 40       | No        | Text                                 | Required                                                               |
| **ModelYear**             | Model year                                                                   | SMALLINT          | 2 bytes  | No        | 1980 to current year + 1             | Check range                                                            |
| **Mileage**               | Odometer reading in miles                                                    | INT               | 4 bytes  | No        | 0-999999                             | Check \>= 0                                                            |
| **ExteriorColor**         | Exterior color                                                               | VARCHAR           | 20       | Yes       | Text                                 | ---                                                                    |
| **ConditionGrade**        | Condition rating from the dealership inspection                              | VARCHAR           | 10       | No        | Excellent, Good, Fair, Poor          | Check domain                                                           |
| **DateAcquired**          | Date the vehicle entered inventory; days on lot is calculated from this date | DATE              | 3 bytes  | No        | YYYY-MM-DD                           | Required                                                               |
| **AskingPrice**           | Regular fixed asking price                                                   | DECIMAL           | 10,2     | No        | 0.00-99999999.99                     | Check \>= 0                                                            |
| **BuyersGuideURL**        | Link to the FTC Buyers Guide for the vehicle                                 | VARCHAR           | 255      | Yes       | Valid https URL                      | Not null when IsAuctionEligible = 1 (CHECK)                            |
| **IsAuctionEligible**     | Whether the sales manager approved the vehicle for auction                   | BIT               | 1        | No        | 0 or 1                               | Default 0                                                              |
| **ReservePrice**          | Lowest final price the manager will accept at auction                        | DECIMAL           | 10,2     | Yes       | 0.00-99999999.99                     | Check \>= 0; null means no reserve                                     |
| **ApprovedByEmployeeID**  | Sales manager who approved auction eligibility                               | INT               | 4 bytes  | Yes       | Positive whole number                | FK to EMPLOYEE.EmployeeID; not null when IsAuctionEligible = 1 (CHECK) |
| **EligibilityApprovedAt** | Date and time eligibility was approved                                       | DATETIME          | 6        | Yes       | YYYY-MM-DD hh:mm:ss                  | Not null when IsAuctionEligible = 1 (CHECK)                            |

### AUCTION

Stores each timed auction listing for one vehicle, plus its result after
closing. Data store: D3 Auction File.

| **Attribute**           | **Definition / Business Meaning**                                                  | **SQL Data Type** | **Size** | **Nulls** | **Domain / Mask**                                             | **Key / Constraint**                                                                  |
|-------------------------|------------------------------------------------------------------------------------|-------------------|----------|-----------|---------------------------------------------------------------|---------------------------------------------------------------------------------------|
| **AuctionID**           | Unique identifier for each auction listing                                         | INT               | 4 bytes  | No        | Positive whole number                                         | PK, Identity                                                                          |
| **VehicleID**           | Vehicle offered in the auction                                                     | INT               | 4 bytes  | No        | Positive whole number                                         | FK to VEHICLE.VehicleID; one Scheduled or Active auction per vehicle (checked by 3.1) |
| **CreatedByEmployeeID** | Sales staff member who created the listing                                         | INT               | 4 bytes  | No        | Positive whole number                                         | FK to EMPLOYEE.EmployeeID                                                             |
| **StartingPrice**       | Lowest amount allowed for the first bid                                            | DECIMAL           | 10,2     | No        | 0.00-99999999.99                                              | Check \> 0                                                                            |
| **MinBidIncrement**     | Amount each new bid must exceed the current high bid by                            | DECIMAL           | 8,2      | No        | 1.00-999999.99                                                | Check \> 0                                                                            |
| **OpenDateTime**        | When bidding opens                                                                 | DATETIME          | 6        | No        | YYYY-MM-DD hh:mm:ss                                           | Required                                                                              |
| **CloseDateTime**       | When bidding closes (server clock)                                                 | DATETIME          | 6        | No        | YYYY-MM-DD hh:mm:ss                                           | Check \> OpenDateTime                                                                 |
| **AuctionStatus**       | Current state of the listing                                                       | VARCHAR           | 20       | No        | Scheduled, Active, Closed, Sold, Cancelled, No Qualifying Bid | Check domain; allowed changes in Section 1.3.3                                        |
| **CurrentHighBid**      | Highest accepted bid so far; kept on the auction so the listing page loads quickly | DECIMAL           | 10,2     | Yes       | 0.00-99999999.99                                              | Null until first bid                                                                  |
| **FinalPrice**          | Winning amount recorded at closing                                                 | DECIMAL           | 10,2     | Yes       | 0.00-99999999.99                                              | Not null when AuctionStatus = Sold; null otherwise (CHECK)                            |
| **ClosedAt**            | Timestamp when the system closed the auction                                       | DATETIME          | 6        | Yes       | YYYY-MM-DD hh:mm:ss                                           | Not null when status is Closed, Sold, or No Qualifying Bid (CHECK)                    |
| **CreatedAt**           | Timestamp when the listing was created                                             | DATETIME          | 6        | No        | YYYY-MM-DD hh:mm:ss                                           | Default current timestamp                                                             |

### BID

Stores every accepted bid. Rejected bids are not stored (see Section
1.3.2). Resolves the many-to-many relationship between CUSTOMER and
AUCTION. Data store: D4 Bid File.

| **Attribute**           | **Definition / Business Meaning**                                          | **SQL Data Type** | **Size** | **Nulls** | **Domain / Mask**                                              | **Key / Constraint**                                                                   |
|-------------------------|----------------------------------------------------------------------------|-------------------|----------|-----------|----------------------------------------------------------------|----------------------------------------------------------------------------------------|
| **BidID**               | Unique identifier for each bid                                             | INT               | 4 bytes  | No        | Positive whole number                                          | PK, Identity                                                                           |
| **AuctionID**           | Auction the bid was placed on                                              | INT               | 4 bytes  | No        | Positive whole number                                          | FK to AUCTION.AuctionID                                                                |
| **CustomerID**          | Customer who placed the bid                                                | INT               | 4 bytes  | No        | Positive whole number                                          | FK to CUSTOMER.CustomerID                                                              |
| **EnteredByEmployeeID** | Sales staff member who entered a walk-in bid; null for online bids         | INT               | 4 bytes  | Yes       | Positive whole number                                          | FK to EMPLOYEE.EmployeeID; required when BidSource = Walk-In, null when Online (CHECK) |
| **BidAmount**           | Amount offered; must be at least the minimum next bid when received        | DECIMAL           | 10,2     | No        | 0.00-99999999.99                                               | Check \> 0; minimum next bid enforced by process 4.2                                   |
| **BidDateTime**         | Server timestamp when the bid was received; breaks ties between equal bids | DATETIME          | 6        | No        | YYYY-MM-DD hh:mm:ss.ffffff                                     | Default current timestamp                                                              |
| **BidSource**           | How the bid was entered                                                    | VARCHAR           | 10       | No        | Online, Walk-In                                                | Check domain; must agree with EnteredByEmployeeID (CHECK)                              |
| **BidStatus**           | Current standing of the bid                                                | VARCHAR           | 20       | No        | Leading, Outbid, Won, Reserve Not Met, Declined, Second Chance | Check domain                                                                           |

**BidStatus values.** Each bid has exactly one status at a time.

| **BidStatus**       | **Set By**                                                    | **Meaning**                                                                              |
|---------------------|---------------------------------------------------------------|------------------------------------------------------------------------------------------|
| **Leading**         | 4.3                                                           | The current high bid on an Active auction                                                |
| **Outbid**          | 4.3                                                           | A later accepted bid beat this one                                                       |
| **Won**             | 5.2, or 5.4 when a second chance buyer completes the purchase | The winning bid of a Sold auction                                                        |
| **Reserve Not Met** | 5.2                                                           | The top bid at closing was below the reserve price                                       |
| **Declined**        | 5.4                                                           | The bidder did not complete the purchase after winning or after a second chance offer    |
| **Second Chance**   | 5.4                                                           | The bid has been offered the vehicle after the winner declined; waiting for the customer |

### SYSTEM_SETTING

Stores values the administrator can change, like the default minimum bid
increment. Data store: D6 System Setting File.

| **Attribute**           | **Definition / Business Meaning**                | **SQL Data Type** | **Size** | **Nulls** | **Domain / Mask**                                   | **Key / Constraint**      |
|-------------------------|--------------------------------------------------|-------------------|----------|-----------|-----------------------------------------------------|---------------------------|
| **SettingID**           | Unique identifier for each setting               | INT               | 4 bytes  | No        | Positive whole number                               | PK, Identity              |
| **SettingName**         | Name of the setting, such as DefaultBidIncrement | VARCHAR           | 50       | No        | Letters and digits, no spaces                       | Unique                    |
| **SettingValue**        | Current value of the setting                     | VARCHAR           | 100      | No        | Text; numeric settings validated by the application | Required                  |
| **SettingDescription**  | What the setting controls                        | VARCHAR           | 255      | Yes       | Free text                                           | ---                       |
| **UpdatedByEmployeeID** | Administrator who last changed the setting       | INT               | 4 bytes  | No        | Positive whole number                               | FK to EMPLOYEE.EmployeeID |
| **UpdatedAt**           | When the setting was last changed                | DATETIME          | 6        | No        | YYYY-MM-DD hh:mm:ss                                 | Default current timestamp |

### Relationship Summary

- One CUSTOMER can place many BID records. Each BID belongs to one
  CUSTOMER.

- One AUCTION can receive many BID records. Each BID is placed on one
  AUCTION.

- One VEHICLE can be listed in many AUCTION records over time. Each
  AUCTION lists one VEHICLE.

- One EMPLOYEE can create many AUCTION records, enter many walk-in BID
  records, approve many VEHICLE records, and update many SYSTEM_SETTING
  records.

- An online BID has no EMPLOYEE. A walk-in BID must name the one
  EMPLOYEE who entered it.

- A VEHICLE marked eligible for auction must name the one EMPLOYEE who
  approved it.
