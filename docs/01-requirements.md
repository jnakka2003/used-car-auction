# Used Car Auction System: Requirements (from Milestone 1, corrected)

Source: Nakka,Joel_Milestone3.docx, Section 1. Planning-only parts (budget, ROI, schedule, communication plan) are left out.

#### 1.2.1 Project Scope

The Used Car Auction System is a web app that lets the dealership run
timed online auctions on some of its used cars. Everything else on the
lot still sells at a fixed price. Management picks which cars go up for
auction, and most of the time these are cars that have sat on the lot
longer than the dealership wants. Customers sign up, look through the
active auctions, and place bids from a computer or phone. The system
checks every bid against the rules and closes each auction right on
time. After that, staff and managers get the information they need to
finish the sale and look at how it went. The system has four groups of
users:

- **Customers (bidders): sign up, look through auctions, place bids, and
  see where their bids stand.**

- **Sales staff: set up and manage auction listings, enter bids for
  walk-in customers, and close the sale with winning bidders.**

- **Sales manager: picks which cars can go to auction, sets reserve
  prices, and looks over reports.**

- **System administrator: handles user accounts, roles, and system
  settings.**

The table below lists what this project includes and what it leaves out.

| **Included in scope**                                                                                                                                                    | **Excluded from scope**                                                                              |
|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------|
| Vehicle records that include the VIN, make, model, year, mileage, condition, date acquired, days on the lot, regular asking price, and whether the car can go to auction | Online payment, deposits, or holding funds                                                           |
| Auction listings with a starting price, minimum bid increment, optional reserve price, and opening and closing date and time                                             | Financing and credit applications                                                                    |
| Customer registration and login                                                                                                                                          | Title, registration, and sales paperwork (handled by the dealership's current process)               |
| Bid entry with validation against the current highest bid plus the minimum increment                                                                                     | Vehicle delivery or shipping                                                                         |
| Staff-entered bids for walk-in customers who register at the dealership                                                                                                  | Trade-in appraisals                                                                                  |
| Email notices when a customer is outbid and when an auction is won                                                                                                       | Integration with the dealership management system or outside auction networks (possible later phase) |
| Automatic closing: the listing locks, the highest valid bid wins, and the final price is recorded                                                                        | A native mobile app (the website will work on phones instead)                                        |
| Auction statuses: Scheduled, Active, Closed, Sold, Cancelled, and No Qualifying Bid                                                                                      | Auctions for vehicles owned by other dealers or private sellers                                      |
| Closing summary for staff and management reports                                                                                                                         |                                                                                                      |


#### 1.2.2 Project Alternatives

Five options were considered for moving aged inventory and learning what
the market will pay.

| **Alternative**                                                                                         | **Advantages**                                                                                 | **Disadvantages**                                                                                                                                                              |
|---------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1\. Keep fixed pricing and add scheduled price cuts (for example, lower the price after 45 and 60 days) | No development cost. Staff already know the process.                                           | Still manual. Price cuts are guesses, not market data. Customers still have no reason to engage with older cars.                                                               |
| 2\. Send aged units to a wholesale dealer auction                                                       | Fast cash. Clears lot space quickly.                                                           | Cars sell at wholesale prices. The dealership pays auction and transport fees and loses the retail customer.                                                                   |
| 3\. Subscribe to an off-the-shelf online auction product                                                | Faster to launch. The vendor handles hosting and updates.                                      | Monthly fees that never end. May not support running auctions next to fixed-price sales, staff-entered bids, or days-in-inventory reports. The vendor holds the customer data. |
| 4\. List aged units on a general online marketplace auction                                             | Very large audience.                                                                           | Listing and selling fees. Many bidders live far away. The dealership gives up control of the listing and the customer relationship.                                            |
| 5\. Build a custom in-house web application (recommended)                                               | Fits the dealership's exact rules and reports. The dealership owns the data. No per-sale fees. | Up-front development cost and about seven weeks before launch. The dealership must maintain it.                                                                                |

Alternative 5 is recommended. It is the only option that runs auctions
alongside regular sales under the dealership's own rules, keeps customer
data in-house, and produces the management data the service request asks
for. Section 1.5 shows that its costs are recovered in under two years.


##### 1.2.3.3 Technical Feasibility

The system will be a web app that works on both computers and phones.
The front end uses HTML, CSS, and JavaScript. The back end uses Python
with the Flask framework, and the data goes in a MySQL database. The app
will run on a rented cloud web host, so the dealership won't need its
own server. All of these tools are free, popular, and have good
documentation.

The two hardest technical problems are timing and fairness. Each bid
gets a time stamp from the server's clock instead of the customer's
phone or computer. Every bid is saved inside a database transaction that
locks the auction record. That way, if two bids come in at the exact
same moment, only one of them can become the high bid. A scheduled job
looks for auctions that have hit their closing time and closes them. The
bid screen also blocks any bid that comes in after closing time, even if
the job is running behind. Email notices will be sent through a
transactional email service. These are all common techniques, so the
technical risk is low to moderate. The project is technically feasible.


### 1.7 Project Standards and Procedures

These rules keep the work consistent and make it easy to see where the
project stands.

- **Development method:** the project follows the systems development
  life cycle used in the course. Planning is Milestone 1, analysis and
  design are Milestone 2, and implementation is Milestone 3. Each
  milestone report is a gate: design work starts only after the
  Milestone 1 Report is done, and testing starts only after the
  Milestone 2 Report is done (see the predecessors in Section 1.3).

- **Documentation:** all diagrams use standard notation (DFD and ERD).
  File names follow the course convention Lastname,Firstname_Document.

- **Coding standards:** Python code follows PEP 8. Database tables and
  columns use clear, singular names (for example, Vehicle, Auction,
  Bid). Every function that changes bid data has a comment explaining
  the rule it enforces.

- **Version control:** all code is kept in a private GitHub repository.
  Work is committed at least daily with a short message describing the
  change. The main branch always holds a working version.

- **Testing:** every bidding rule has a written test case with an
  expected result. Examples: a bid below the increment is rejected, a
  bid after closing is rejected, and two equal bids go to the one
  received first. The system does not go live until all test cases pass
  and the sales manager signs off.

- **Change control:** any request that adds features, such as online
  payments, is written down with its effect on the schedule and budget
  and approved by the sponsor before work starts.

- **Progress tracking:** actual start and finish dates are recorded
  against the Gantt chart every week. A task on the critical path that
  falls behind by two days is reported to the sponsor with a recovery
  plan.

### 1.8 Risk Assessment

Each risk is rated for how likely it is and how much damage it would do.
Each risk also has one owner. The owner watches for warning signs,
carries out the mitigation, and reports any change in the risk in the
weekly update.

| **Risk**                                                                                    | **Likelihood** | **Impact** | **Risk Owner**                            | **Mitigation**                                                                                                                                    |
|---------------------------------------------------------------------------------------------|----------------|------------|-------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------|
| Two bids arrive at the same moment near closing and the wrong bidder wins                   | Medium         | High       | Joel Nakka (developer)                    | Use server timestamps and save each bid in a database transaction that locks the auction record. Test this case directly.                         |
| An auction fails to close on time because the server or scheduled job is down               | Low            | High       | System administrator                      | Reject any bid after the closing time at the bid screen as well. Log every close. Let the administrator close an auction manually.                |
| Customer data or staff accounts are accessed without permission                             | Medium         | High       | System administrator                      | Use HTTPS, hashed passwords, and role-based access so customers cannot reach staff screens. Keep nightly backups.                                 |
| A winning bidder does not complete the purchase                                             | Medium         | Medium     | Sales manager                             | Verify email and phone at registration. Require bidders to accept terms. Let the manager offer the car to the next highest bidder.                |
| Few customers take part in auctions                                                         | Medium         | Medium     | Sales manager                             | Promote auctions on the dealership website and with lot signs. Start with a small pilot and send email alerts for new auctions.                   |
| Sales staff resist the system because of commission concerns                                | Medium         | Medium     | Sales manager                             | Set the commission policy before launch. Involve staff in requirements and testing.                                                               |
| The schedule slips because one developer is doing all the work and programming has no slack | High           | Medium     | Joel Nakka (project manager)              | Track progress weekly. Build core bidding and closing first. Drop nice-to-have items, such as text message alerts, before moving the finish date. |
| Scope creep (payments, financing, outside integrations)                                     | Medium         | Medium     | Professor Chen (sponsor)                  | Hold to the scope in section 1.2.1 and use the change control procedure.                                                                          |
| State rules on vehicle auctions are not met                                                 | Low            | High       | Sales manager, with the dealership lawyer | Complete a legal review before launch. Adjust bidder terms and listing disclosures as needed.                                                     |

The highest risks are the two bidding-integrity risks and the schedule
risk. The bidding risks are handled in the design itself, so they are
tested first. The schedule risk is handled by building the most
important features first.


### 1.10 Project Scope Statement

| **Project Name** | Used Car Auction System |
|------------------|-------------------------|
| **Sponsor**      | Professor Chen          |
| **Prepared By**  | Joel Nakka              |
| **Date**         | September 28, 2026      |

**Problem/Opportunity Statement**

The dealership sells every used car at a fixed price and tracks how long
each car sits on the lot by hand. Cars that do not sell quickly tie up
money and lot space, and management has no reliable way to learn what
buyers would pay. Customers see one price and have no reason to engage
with older inventory. A timed auction option for selected vehicles would
move aged cars faster and show what the market will actually pay.

**Project Objectives**

The project will build a system that lets the dealership run timed
auctions on selected vehicles while regular sales continue. Success will
be measured against these targets:

1.  Cut the average days in inventory for auction-listed vehicles by 20%
    within six months of launch.

2.  Accept zero bids that fail to beat the current highest bid by the
    minimum increment.

3.  Close every auction automatically within one minute of its closing
    time.

4.  Reach an auction sell-through rate of at least 60% in the first six
    months.

5.  Give managers a starting price versus final price report for every
    closed auction.

**Project Description**

The Used Car Auction System is a web application for customers, sales
staff, the sales manager, and an administrator. Staff create auction
listings with a starting price, minimum increment, optional reserve
price, and closing time. Registered customers bid online or through
staff at the dealership. The system validates bids, notifies outbid
customers, closes each auction on time, records the winner and final
price, and produces management reports. Payment, financing, and
paperwork stay with the dealership's current process.

**Business Benefits**

- Lower holding cost on aged vehicles

- Faster inventory turnover and more space for newer cars

- No accepted bids that were already beaten

- Real data on market prices to guide fixed pricing

- More buyer interest in older inventory

**Project Deliverables**

A working deployed Used Car Auction System with its database, a user
guide for staff, a short customer help page, test results, and the three
milestone reports and presentations.

**Estimated Project Duration:** 51 task days on a seven-day calendar,
which is 51 calendar days (7 weeks and 2 days) or 37 weekdays, from
September 28, 2026 to November 17, 2026.

## 2.0 User Requirements

Each requirement below states what a user must be able to do.
Requirements are grouped by user.

| **ID** | **User**      | **Requirement**                                                                                                                           |
|--------|---------------|-------------------------------------------------------------------------------------------------------------------------------------------|
| UR-1   | Customer      | Create an account with name, email, phone, and password, and accept the bidder terms.                                                     |
| UR-2   | Customer      | Browse active auctions and filter by make, model, year, price, and mileage.                                                               |
| UR-3   | Customer      | View a listing's photos, vehicle details, Buyers Guide, current highest bid, minimum next bid, and time remaining.                        |
| UR-4   | Customer      | Place a bid and get an immediate message saying whether it was accepted or why it was rejected.                                           |
| UR-5   | Customer      | See at any time whether they are the highest bidder or have been outbid on each auction they joined.                                      |
| UR-6   | Customer      | Receive an email when outbid and when they win an auction.                                                                                |
| UR-7   | Sales staff   | Create, edit, schedule, and cancel an auction listing for an eligible vehicle.                                                            |
| UR-8   | Sales staff   | Enter a bid for a registered walk-in customer, with the entry marked as staff-entered.                                                    |
| UR-9   | Sales staff   | View the live bid history for any auction.                                                                                                |
| UR-10  | Sales staff   | Receive a closing summary with the winning bidder's contact details and the final price.                                                  |
| UR-11  | Sales manager | Mark vehicles as eligible for auction and set a reserve price.                                                                            |
| UR-12  | Sales manager | View reports on active and completed auctions, average days to sale, starting versus final price, sell-through rate, and aging inventory. |
| UR-13  | Sales manager | Offer a vehicle to the next highest bidder if the winner does not complete the purchase.                                                  |
| UR-14  | Administrator | Create and deactivate staff accounts and assign roles.                                                                                    |
| UR-15  | Administrator | Change system settings such as the default minimum bid increment.                                                                         |

## 3.0 System Requirements

**Functional requirements**

- The system shall reject any bid that is not at least the current
  highest bid plus the minimum increment, or the starting price if there
  are no bids.

- The system shall reject any bid received after the auction's closing
  time, using the server clock.

- When two valid bids of the same amount arrive, the system shall rank
  the one received first higher.

- At closing time the system shall lock the listing and rank the bids.
  It shall set the status to Sold and record the final price if the top
  bid meets the reserve, or set it to No Qualifying Bid if there are no
  bids or the reserve was not met.

- The system shall send email notices for outbid, winning, and closing
  events.

- The system shall store every accepted bid with bidder, amount, time,
  and whether staff entered it. Rejected bids are shown to the bidder
  with a reason and are not stored.

**Non-functional requirements**

- Bid confirmation appears within 2 seconds under normal load.

- All pages work on current versions of Chrome, Edge, Safari, and
  Firefox, on desktop and phone screens.

- All traffic uses HTTPS. Passwords are stored hashed. Staff and manager
  screens require the matching role.

- The database is backed up nightly.

- The system is available at least 99% of the time while auctions are
  running.

**Hardware requirements**

- Cloud web host (virtual server) for the application and MySQL database

- Staff desktop computers already at the dealership

- One tablet for staff on the lot and one customer kiosk in the showroom

- Customer devices: any computer or phone with a current web browser

**Software requirements**

- Operating system: Linux on the web host; Windows on staff computers

- Programming: Python 3 with Flask, HTML, CSS, JavaScript, SQL

- Database: MySQL

- Services: transactional email service, SSL certificate, domain name

- Development tools: Visual Studio Code, GitHub
