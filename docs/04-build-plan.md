# Used Car Auction System: Build Plan

This is the plan for building, testing and deploying the Used Car Auction System (Milestone 3). It is written before any code.

Source of truth: [01-requirements.md](01-requirements.md), [02-design.md](02-design.md), [03-milestone3-rubric.md](03-milestone3-rubric.md), and the diagrams in [diagrams/](diagrams/). Visual design: [design-system.md](design-system.md).

The build follows the data model and business rules in docs/02 exactly. The one approved change is listed in section 0.

---

## 0. Decisions

### 0.1 Fixed decisions (given)

| Area | Decision |
|---|---|
| Language and framework | Python 3.12, Flask 3, Jinja templates |
| Front end | Tailwind CSS, with minimal JavaScript: polling for the high bid, and a countdown timer. No React. |
| Database | MySQL 8 on Railway, accessed through PyMySQL. `db/schema.sql` and `db/seed.sql` are checked in. Every CHECK constraint in the data dictionary is created. |
| Hosting | Railway Hobby: one always-on Flask service run with gunicorn, deployed from the GitHub repo |
| Closing auctions | An in-app scheduler runs process 5.1 every minute. Whenever an auction is loaded or bid on, it is also brought up to date: a Scheduled auction whose OpenDateTime has passed becomes Active, and an expired Active auction is closed. The close job is safe if two copies run at the same time. |
| Deployment cadence | First Railway deploy right after auth (build step 5), then a redeploy and a live check after every step |
| Accepting bids | One transaction with `SELECT … FOR UPDATE`. Rules R3–R5 are checked inside the lock. |
| Email | Resend, with a console fallback for local development |
| Time | Stored in UTC, displayed in America/New_York (shown as "ET") |
| Security | Session login, hashed passwords. Roles: Customer, Sales Staff, Sales Manager, Administrator. |
| Local development | Windows PC running the Flask dev server. The database is the Railway MySQL server, not a local MySQL (changed by D-7). |
| Repo | GitHub, with a clear README, `.gitignore` and `.env.example`, and no secrets or passwords committed |
| History | A commit after every build step with a clear message |

### 0.2 Decisions made while planning (approved)

| # | Decision | Note for the Milestone 3 report |
|---|---|---|
| D-1 | Add **`VEHICLE.PhotoURL VARCHAR(255) NULL`** to support UR-3 "photos". This is the only change to the data model. | Add it to the ERD and data dictionary: "Link to the vehicle's main photo (https). Nullable. A placeholder image is shown when it's empty." |
| D-2 | Email uses Resend's test sender `onboarding@resend.dev`. Resend only delivers from that sender to the account owner's address, so the env var **`EMAIL_REDIRECT_TO`** sends every message to one inbox. The real recipient is shown in the subject (`[to: customer@demo.test]`) and in the first line of the body. | The demo shows real emails arriving. With a verified domain, the redirect would simply be removed. |
| D-3 | The GitHub repo is **public**. | Section 1.7 says "private". Record this as a change: the repo is public so the professor can view it, and no secrets are committed. |
| D-4 | Kiosk registration: the showroom kiosk opens **`/register?channel=kiosk`**, which saves `RegistrationChannel = 'Kiosk'`. Every other registration saves `'Online'`. | — |
| D-5 | Customers and employees log in on **separate pages** (`/login` and `/staff/login`), because they live in two separate tables (D1 and D5). | — |
| D-7 | **No local MySQL.** Development uses the Railway MySQL server through its public proxy: `DATABASE_URL` in `.env` is Railway's `MYSQL_PUBLIC_URL` (database `railway`). pytest uses a separate database on the same server, `used_car_auction_test` (`TEST_DATABASE_URL`). The test fixtures create it if it's missing, and refuse to run unless its name ends in `_test` and differs from the development database. (Decided by Joel, Dec 2, 2026, at build step 2.) | Tests take about a minute because every query crosses the internet. Production must not share the development database, or a local re-seed would wipe live data (see D-8). |
| D-8 | **Production gets its own database on the same Railway MySQL server**, named `used_car_auction`. Development keeps `railway`, and tests keep `used_car_auction_test`. The web service's `DATABASE_URL` is built from Railway's reference variables with `/used_car_auction` at the end (section 13.2). (Decided by Joel, Dec 2, 2026.) | The three databases share one server, so a server outage affects all three. Local re-seeds and test runs never touch live data. |
| D-6 | Demo passwords are **not** in the repo. `seed.sql` stores an unusable placeholder hash. The command `flask set-demo-passwords` hashes the `DEMO_PASSWORD` environment variable into the demo accounts. | The live-site password is given to the professor in the report and submission, not in the public repo. |

---

## 1. Architecture

```
Browser (Jinja pages + Tailwind CSS + auction.js)
   │  HTTPS (Railway)
   ▼
gunicorn  (1 worker, 4 threads)
   ▼
Flask app (create_app)
   ├── Blueprints (routes): auth, public, account, staff, manager, admin, api
   │       │  validate input, check role, call a service, render a template
   │       ▼
   ├── Services (business rules, one module per DFD process)
   │       customers(1.0) vehicles(2.0) listings(3.0) bidding(4.0)
   │       closing(5.0) reports(6.0) admin(7.0) notifications timeutil validators
   │       │  PyMySQL, explicit transactions
   │       ▼
   │   MySQL 8 (UTC session)  ── D1 CUSTOMER, D2 VEHICLE, D3 AUCTION, D4 BID, D5 EMPLOYEE, D6 SYSTEM_SETTING
   │
   └── APScheduler BackgroundScheduler ── every 60 s ──► closing.run_close_job()  (5.1 → 5.2 → 5.3)
                                                              │ after commit
                                                              ▼
                                                notifications → Resend API, or the console
```

**Main libraries** (pinned in `requirements.txt`):
- Flask 3.x
- PyMySQL
- cryptography (needed by PyMySQL for MySQL 8's `caching_sha2_password`)
- APScheduler 3.x
- gunicorn (Railway only; it doesn't run on Windows)
- python-dotenv
- Flask-WTF (CSRF tokens only)
- resend
- tzdata (Windows has no time zone database for `zoneinfo`)
- pytest

Passwords are hashed with Werkzeug's `generate_password_hash` (scrypt).

**Why these choices:**
- **No ORM.** Plain SQL keeps the queries identical to the data dictionary, and `FOR UPDATE` and transaction boundaries stay explicit.
- **Validation is written by hand** in `services/validators.py`, so the error messages match docs/02 word for word. Flask-WTF is used only for its CSRF token.
- **Tailwind standalone CLI** (`tailwindcss-windows-x64.exe`, v3.4.x) builds `app/static/css/app.css`. The built file is committed, so neither Railway nor the professor needs Node. The CLI binary itself is git-ignored.
- **One gunicorn worker with 4 threads** means exactly one scheduler runs in production. The close job is still written to be safe if a second copy runs (section 7.2).
- In local development, the Flask debug reloader starts the app twice. The scheduler only starts when `SCHEDULER_ENABLED=1` and (in debug mode) only in the reloader's child process.

**Time handling** (`services/timeutil.py`):
- Every connection runs `SET time_zone = '+00:00'`, so `CURRENT_TIMESTAMP(6)` and `UTC_TIMESTAMP(6)` agree.
- The app stores and compares naive UTC `datetime` values.
- `to_et(dt)` and the Jinja filter `|et` format times for display as `Dec 2, 2026 3:15 PM ET`.
- Staff enter open and close times in ET (`<input type="datetime-local">`). They're converted to UTC with `ZoneInfo("America/New_York")`.
- Every rule that depends on time (R4, 5.1) reads the time from MySQL (`UTC_TIMESTAMP(6)`) inside the transaction, so a single clock is used.

**Logging:** Python `logging` to stdout, which Railway captures. Every rejected bid is logged as
`BID_REJECTED rule=R5 auction=12 customer=7 source=Online amount=12550.00 at=2026-12-02T20:15:03.123456Z`, as docs/02 §1.3.2 requires. Every auction close is logged as `AUCTION_CLOSED auction=12 result=Sold final=13200.00`, per the risk table.

---

## 2. Folder structure

```
used-car-auction/
├── app/
│   ├── __init__.py            # create_app(): config, db teardown, blueprints, Jinja filters, CLI, scheduler
│   ├── config.py              # reads env vars; DATABASE_URL or MYSQL* parts
│   ├── db.py                  # get_db() per request, transaction() context manager, BIT→bool, run_sql_file()
│   ├── auth.py                # login_required, role_required, current_user loader
│   ├── cli.py                 # flask init-db [--seed], set-demo-passwords, run-close-job, send-test-email
│   ├── scheduler.py           # APScheduler setup (every 60 s → closing.run_close_job)
│   ├── blueprints/
│   │   ├── auth.py            # /register /login /staff/login /logout
│   │   ├── public.py          # / /auctions /auctions/<id> /auctions/<id>/bid /help /terms
│   │   ├── account.py         # /account/bids
│   │   ├── api.py             # /api/auctions/<id>/status
│   │   ├── staff.py           # /staff/...
│   │   ├── manager.py         # /manager/...
│   │   └── admin.py           # /admin/...
│   ├── services/
│   │   ├── customers.py       # 1.0 Register Customer
│   │   ├── vehicles.py        # 2.0 Maintain Vehicle Inventory
│   │   ├── listings.py        # 3.1 Validate Listing Request, 3.2 Record, 3.3 Search, 3.4 Display
│   │   ├── bidding.py         # 4.1 Receive, 4.2 Validate (R1–R5), 4.3 Record, 4.4 Notify, 4.5 History
│   │   ├── closing.py         # 5.1 Identify, 5.2 Determine Winner, 5.3 Notify, 5.4 Second Chance
│   │   ├── reports.py         # 6.0 Generate Management Reports
│   │   ├── admin.py           # 7.0 Administer System
│   │   ├── notifications.py   # email builder; Resend / console backends; redirect
│   │   ├── settings.py        # read SYSTEM_SETTING values (DefaultBidIncrement, SecondChanceHours)
│   │   ├── timeutil.py        # UTC↔ET helpers
│   │   └── validators.py      # field validators + message catalog (section 5)
│   ├── templates/
│   │   ├── base.html          # nav, flash area, footer
│   │   ├── partials/          # macros: field, button, badge, alert, table, bid_panel, pagination
│   │   ├── auth/  public/  account/  staff/  manager/  admin/  help/  errors/ (403, 404, 500)
│   │   └── email/             # outbid, winning, closing_summary, second_chance (.txt + .html)
│   └── static/
│       ├── src/input.css      # Tailwind source + design tokens
│       ├── css/app.css        # built output (committed)
│       ├── js/auction.js      # polling + countdown + double-submit guard
│       └── img/placeholder-car.svg
├── db/
│   ├── schema.sql             # DROP + CREATE TABLE (section 3)
│   └── seed.sql               # demo data (section 10)
├── tests/
│   ├── conftest.py            # test DB setup, app/client fixtures, login helpers
│   ├── test_schema_checks.py  test_auth.py  test_vehicles.py  test_listings.py
│   ├── test_bidding.py        test_bidding_concurrency.py  test_closing.py
│   ├── test_second_chance.py  test_reports.py  test_admin.py  test_timeutil.py
├── scripts/
│   ├── build_css.ps1          # runs the Tailwind standalone CLI (watch / minify)
│   └── reset_db.ps1           # flask init-db --seed; flask set-demo-passwords
├── docs/                      # requirements, design, rubric, diagrams, design system, this plan
├── wsgi.py                    # app = create_app()
├── requirements.txt
├── .python-version            # 3.12 (Railway's build picks this up)
├── railway.json               # start command + health check
├── tailwind.config.js
├── .env.example
├── .gitignore
└── README.md
```

**Coding standards** (docs/01 §1.7):
- PEP 8.
- Table and column names exactly as in the data dictionary.
- **Every function that changes bid data has a comment that names the rule it enforces**, for example `# R5: amount must be >= minimum next bid (docs/02 §1.3.2)`.

---

## 3. Database: CREATE TABLE statements (`db/schema.sql`)

**Rules followed:**
- Names, types, sizes and nulls come exactly from the docs/02 §3.0 data dictionary.
- `DATETIME(6)` everywhere, `BIT(1)` for flags, and `DECIMAL(10,2)` for money (`DECIMAL(8,2)` for MinBidIncrement).
- InnoDB, utf8mb4.
- Every CHECK listed in the dictionary is a named constraint.

**What the database can't enforce** (the application does it, as docs/02 already says):
- the minimum next bid (R5) and the other rules that depend on other rows
- the role rules
- one Scheduled or Active auction per vehicle
- the status transitions

**MySQL limits that shape the DDL:**
1. A CHECK constraint can't call `CURDATE()`. So "1980 to current year + 1" becomes `ModelYear >= 1980` in the database, and the application checks the upper bound (open question Q-1).
2. MySQL forbids `ON DELETE`/`ON UPDATE` actions on a foreign key column that a CHECK uses. All foreign keys therefore use the default (RESTRICT). No row is ever deleted in normal use anyway: accounts are deactivated, auctions are cancelled.
3. `CURRENT_TIMESTAMP(6)` uses the session time zone. Every connection sets `+00:00`.

```sql
-- db/schema.sql  Used Car Auction System  (MySQL 8.0.16+)
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS BID, AUCTION, VEHICLE, SYSTEM_SETTING, CUSTOMER, EMPLOYEE;
SET FOREIGN_KEY_CHECKS = 1;

-- D5 Employee File
CREATE TABLE EMPLOYEE (
  EmployeeID    INT           NOT NULL AUTO_INCREMENT,
  FirstName     VARCHAR(50)   NOT NULL,
  LastName      VARCHAR(50)   NOT NULL,
  WorkEmail     VARCHAR(254)  NOT NULL,
  WorkPhone     VARCHAR(15)   NULL,
  RoleCode      VARCHAR(20)   NOT NULL,
  PasswordHash  VARCHAR(255)  NOT NULL,
  CreatedAt     DATETIME(6)   NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  IsActive      BIT(1)        NOT NULL DEFAULT b'1',
  CONSTRAINT pk_employee        PRIMARY KEY (EmployeeID),
  CONSTRAINT uq_employee_email  UNIQUE (WorkEmail),
  CONSTRAINT ck_employee_role   CHECK (RoleCode IN ('Sales Staff', 'Sales Manager', 'Administrator'))
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- D1 Customer File
CREATE TABLE CUSTOMER (
  CustomerID           INT           NOT NULL AUTO_INCREMENT,
  FirstName            VARCHAR(50)   NOT NULL,
  LastName             VARCHAR(50)   NOT NULL,
  EmailAddress         VARCHAR(254)  NOT NULL,
  PhoneNumber          VARCHAR(15)   NOT NULL,
  PasswordHash         VARCHAR(255)  NOT NULL,
  TermsAcceptedAt      DATETIME(6)   NOT NULL,
  RegistrationChannel  VARCHAR(10)   NOT NULL,
  RegisteredAt         DATETIME(6)   NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  IsActive             BIT(1)        NOT NULL DEFAULT b'1',
  CONSTRAINT pk_customer          PRIMARY KEY (CustomerID),
  CONSTRAINT uq_customer_email    UNIQUE (EmailAddress),
  CONSTRAINT ck_customer_channel  CHECK (RegistrationChannel IN ('Online', 'Kiosk'))
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- D6 System Setting File
CREATE TABLE SYSTEM_SETTING (
  SettingID            INT           NOT NULL AUTO_INCREMENT,
  SettingName          VARCHAR(50)   NOT NULL,
  SettingValue         VARCHAR(100)  NOT NULL,
  SettingDescription   VARCHAR(255)  NULL,
  UpdatedByEmployeeID  INT           NOT NULL,
  UpdatedAt            DATETIME(6)   NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  CONSTRAINT pk_system_setting       PRIMARY KEY (SettingID),
  CONSTRAINT uq_system_setting_name  UNIQUE (SettingName),
  CONSTRAINT fk_setting_employee     FOREIGN KEY (UpdatedByEmployeeID) REFERENCES EMPLOYEE (EmployeeID)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- D2 Vehicle File
CREATE TABLE VEHICLE (
  VehicleID              INT            NOT NULL AUTO_INCREMENT,
  VIN                    CHAR(17)       NOT NULL,
  Make                   VARCHAR(30)    NOT NULL,
  Model                  VARCHAR(40)    NOT NULL,
  ModelYear              SMALLINT       NOT NULL,
  Mileage                INT            NOT NULL,
  ExteriorColor          VARCHAR(20)    NULL,
  ConditionGrade         VARCHAR(10)    NOT NULL,
  DateAcquired           DATE           NOT NULL,
  AskingPrice            DECIMAL(10,2)  NOT NULL,
  BuyersGuideURL         VARCHAR(255)   NULL,
  PhotoURL               VARCHAR(255)   NULL,          -- approved addition D-1 (UR-3 photos)
  IsAuctionEligible      BIT(1)         NOT NULL DEFAULT b'0',
  ReservePrice           DECIMAL(10,2)  NULL,          -- NULL = no reserve
  ApprovedByEmployeeID   INT            NULL,
  EligibilityApprovedAt  DATETIME(6)    NULL,
  CONSTRAINT pk_vehicle               PRIMARY KEY (VehicleID),
  CONSTRAINT uq_vehicle_vin           UNIQUE (VIN),
  CONSTRAINT fk_vehicle_approver      FOREIGN KEY (ApprovedByEmployeeID) REFERENCES EMPLOYEE (EmployeeID),
  CONSTRAINT ck_vehicle_model_year    CHECK (ModelYear >= 1980),            -- upper bound (current year + 1) checked by the app, see Q-1
  CONSTRAINT ck_vehicle_mileage       CHECK (Mileage BETWEEN 0 AND 999999),
  CONSTRAINT ck_vehicle_condition     CHECK (ConditionGrade IN ('Excellent', 'Good', 'Fair', 'Poor')),
  CONSTRAINT ck_vehicle_asking_price  CHECK (AskingPrice >= 0),
  CONSTRAINT ck_vehicle_reserve_price CHECK (ReservePrice IS NULL OR ReservePrice >= 0),
  CONSTRAINT ck_vehicle_eligibility   CHECK (
        IsAuctionEligible = b'0'
     OR (ApprovedByEmployeeID IS NOT NULL
         AND EligibilityApprovedAt IS NOT NULL
         AND BuyersGuideURL IS NOT NULL))
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- D3 Auction File
CREATE TABLE AUCTION (
  AuctionID            INT            NOT NULL AUTO_INCREMENT,
  VehicleID            INT            NOT NULL,
  CreatedByEmployeeID  INT            NOT NULL,
  StartingPrice        DECIMAL(10,2)  NOT NULL,
  MinBidIncrement      DECIMAL(8,2)   NOT NULL,
  OpenDateTime         DATETIME(6)    NOT NULL,
  CloseDateTime        DATETIME(6)    NOT NULL,
  AuctionStatus        VARCHAR(20)    NOT NULL,
  CurrentHighBid       DECIMAL(10,2)  NULL,           -- NULL until the first bid
  FinalPrice           DECIMAL(10,2)  NULL,
  ClosedAt             DATETIME(6)    NULL,
  CreatedAt            DATETIME(6)    NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  CONSTRAINT pk_auction                   PRIMARY KEY (AuctionID),
  CONSTRAINT fk_auction_vehicle           FOREIGN KEY (VehicleID) REFERENCES VEHICLE (VehicleID),
  CONSTRAINT fk_auction_creator           FOREIGN KEY (CreatedByEmployeeID) REFERENCES EMPLOYEE (EmployeeID),
  CONSTRAINT ck_auction_starting_price    CHECK (StartingPrice > 0),
  CONSTRAINT ck_auction_increment         CHECK (MinBidIncrement > 0),
  CONSTRAINT ck_auction_close_after_open  CHECK (CloseDateTime > OpenDateTime),
  CONSTRAINT ck_auction_status            CHECK (AuctionStatus IN
        ('Scheduled', 'Active', 'Closed', 'Sold', 'Cancelled', 'No Qualifying Bid')),
  CONSTRAINT ck_auction_final_price       CHECK (
        (AuctionStatus = 'Sold'  AND FinalPrice IS NOT NULL)
     OR (AuctionStatus <> 'Sold' AND FinalPrice IS NULL)),
  CONSTRAINT ck_auction_closed_at         CHECK (
        AuctionStatus NOT IN ('Closed', 'Sold', 'No Qualifying Bid') OR ClosedAt IS NOT NULL)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

CREATE INDEX ix_auction_status_close  ON AUCTION (AuctionStatus, CloseDateTime);  -- close job, search
CREATE INDEX ix_auction_vehicle       ON AUCTION (VehicleID, AuctionStatus);      -- one open auction per vehicle

-- D4 Bid File (accepted bids only)
CREATE TABLE BID (
  BidID                INT            NOT NULL AUTO_INCREMENT,
  AuctionID            INT            NOT NULL,
  CustomerID           INT            NOT NULL,
  EnteredByEmployeeID  INT            NULL,           -- NULL for Online bids
  BidAmount            DECIMAL(10,2)  NOT NULL,
  BidDateTime          DATETIME(6)    NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  BidSource            VARCHAR(10)    NOT NULL,
  BidStatus            VARCHAR(20)    NOT NULL,
  CONSTRAINT pk_bid                  PRIMARY KEY (BidID),
  CONSTRAINT fk_bid_auction          FOREIGN KEY (AuctionID) REFERENCES AUCTION (AuctionID),
  CONSTRAINT fk_bid_customer         FOREIGN KEY (CustomerID) REFERENCES CUSTOMER (CustomerID),
  CONSTRAINT fk_bid_employee         FOREIGN KEY (EnteredByEmployeeID) REFERENCES EMPLOYEE (EmployeeID),
  CONSTRAINT ck_bid_amount           CHECK (BidAmount > 0),
  CONSTRAINT ck_bid_source           CHECK (BidSource IN ('Online', 'Walk-In')),
  CONSTRAINT ck_bid_source_employee  CHECK (
        (BidSource = 'Online'  AND EnteredByEmployeeID IS NULL)
     OR (BidSource = 'Walk-In' AND EnteredByEmployeeID IS NOT NULL)),
  CONSTRAINT ck_bid_status           CHECK (BidStatus IN
        ('Leading', 'Outbid', 'Won', 'Reserve Not Met', 'Declined', 'Second Chance'))
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

CREATE INDEX ix_bid_rank      ON BID (AuctionID, BidAmount, BidDateTime);  -- ranking for 5.2 / 5.4
CREATE INDEX ix_bid_customer  ON BID (CustomerID);                         -- "My bids" (UR-5)
```

**Cross-check against the data dictionary.** Every "Check …" entry in the Key/Constraint column has a matching constraint:

| Dictionary entry | Constraint |
|---|---|
| RegistrationChannel domain | `ck_customer_channel` |
| RoleCode domain | `ck_employee_role` |
| ModelYear range | `ck_vehicle_model_year` (lower bound only, see Q-1) |
| Mileage >= 0 | `ck_vehicle_mileage` |
| ConditionGrade domain | `ck_vehicle_condition` |
| AskingPrice >= 0 | `ck_vehicle_asking_price` |
| ReservePrice >= 0 | `ck_vehicle_reserve_price` |
| BuyersGuideURL, ApprovedByEmployeeID and EligibilityApprovedAt not null when eligible | `ck_vehicle_eligibility` (named in docs/02 §2.3) |
| StartingPrice > 0 | `ck_auction_starting_price` |
| MinBidIncrement > 0 | `ck_auction_increment` |
| CloseDateTime > OpenDateTime | `ck_auction_close_after_open` |
| AuctionStatus domain | `ck_auction_status` |
| FinalPrice not null when Sold, null otherwise | `ck_auction_final_price` |
| ClosedAt not null when Closed, Sold or No Qualifying Bid | `ck_auction_closed_at` |
| BidAmount > 0 | `ck_bid_amount` |
| BidSource domain | `ck_bid_source` |
| BidSource must agree with EnteredByEmployeeID | `ck_bid_source_employee` (named in docs/02 §2.3) |
| BidStatus domain | `ck_bid_status` |

Masks without a "Check" entry are validated in the application only: VIN characters, phone digits, email format, name characters, https URLs, and SettingName characters. See Q-2.

---

## 4. Route map

Role key:
- **Pub**: anyone
- **Cust**: logged-in customer
- **Staff**: Sales Staff or Sales Manager
- **Mgr**: Sales Manager
- **Admin**: Administrator

All POST forms carry a CSRF token. A wrong role gets the 403 page; a logged-out user is sent to the right login page with `?next=`.

### 4.1 Public and customer

| Method | URL | Blueprint.view | Role | DFD | UR | Template | Notes |
|---|---|---|---|---|---|---|---|
| GET | `/` | public.home | Pub | 3.3 | UR-2 | public/home.html | Ending-soon auctions and a "How bidding works" link |
| GET, POST | `/register` | auth.register | Pub | 1.0 | UR-1 | auth/register.html | `?channel=kiosk` saves Kiosk (D-4). Flows: Registration Data → Registration Confirmation. |
| GET, POST | `/login` | auth.customer_login | Pub | (D1 read) | UR-1 | auth/login.html | Customer login |
| POST | `/logout` | auth.logout | any | — | — | — | Clears the session |
| GET | `/auctions` | public.auction_list | Pub | 3.3 | UR-2 | public/auction_list.html | Search Criteria → Matching Auctions. **Activate-on-load:** first runs the bulk activation (7.2 step a), so an auction whose open time has passed is listed as Active. Only Active auctions are listed (Scheduled ones as "Opening soon" in a second section). |
| GET | `/auctions/<id>` | public.auction_detail | Pub | 3.4, 5.1 | UR-3, UR-5 | public/auction_detail.html | Auction Listing Details. **Sync-on-load** (`sync_auction`, 7.2): activates the auction if it's Scheduled and its open time has passed, and runs 5.1–5.3 if it's expired. |
| POST | `/auctions/<id>/bid` | public.place_bid | Cust | 4.1–4.4 | UR-4, UR-6 | redirects to detail, with a flash | Online Bid → Bid Status. Activate-on-bid and close-on-bid (7.1). |
| GET | `/api/auctions/<id>/status` | api.auction_status | Pub | 3.4, 4.2 | UR-3, UR-5 | JSON | Polled every 5 s. Also syncs on load (activates or closes). Returns `status, current_high_bid, min_next_bid, close_utc, server_now_utc, bid_count, viewer_standing`. |
| GET | `/account/bids` | account.my_bids | Cust | 4.0 (D4 read) | UR-5 | account/my_bids.html | One row per auction joined: my highest bid, my standing, current high bid, status, time left |
| GET | `/help`, `/help/bidding`, `/help/staff` | public.help | Pub | — | rubric 2 | help/*.html | Online help |
| GET | `/terms` | public.terms | Pub | — | UR-1 | help/terms.html | Bidder terms, including the 48-hour second-chance rule |
| GET | `/healthz` | public.health | Pub | — | NFR | text | Railway health check (runs `SELECT 1`) |

### 4.2 Sales staff (Sales Staff and Sales Manager)

| Method | URL | Blueprint.view | Role | DFD | UR | Template | Notes |
|---|---|---|---|---|---|---|---|
| GET, POST | `/staff/login` | auth.staff_login | Pub | (D5 read) | UR-14 | auth/staff_login.html | Employee login |
| GET | `/staff` | staff.dashboard | Staff | — | — | staff/dashboard.html | Counts plus "Closing today", "Needs closing summary" and "Second chance pending" |
| GET | `/staff/vehicles` | staff.vehicle_list | Staff | 2.0 | UR-7, UR-11 | staff/vehicle_list.html | Filter: eligible / not eligible / listed |
| GET, POST | `/staff/vehicles/new` | staff.vehicle_new | Staff | 2.0 | (Vehicle Data) | staff/vehicle_form.html | Vehicle Data → Vehicle Record |
| GET, POST | `/staff/vehicles/<id>/edit` | staff.vehicle_edit | Staff | 2.0 | (Vehicle Data) | staff/vehicle_form.html | |
| GET | `/staff/auctions` | staff.auction_list | Staff | 3.0 | UR-7 | staff/auction_list.html | Every auction, filtered by status |
| GET, POST | `/staff/auctions/new` | staff.auction_new | Staff | 3.1, 3.2 | UR-7 | staff/auction_form.html | Listing Request → Listing Confirmation. Increment defaults from D6. |
| GET, POST | `/staff/auctions/<id>/edit` | staff.auction_edit | Staff | 3.1, 3.2 | UR-7 | staff/auction_form.html | Only while Scheduled |
| POST | `/staff/auctions/<id>/cancel` | staff.auction_cancel | Staff | 3.2 | UR-7 | — | Scheduled, or Active with no bids (checked under the lock) |
| GET | `/staff/customers?q=` | staff.customer_lookup | Staff | 4.1 (D1 read) | UR-8 | staff/customer_lookup.html | Find a registered walk-in customer by email or phone |
| GET, POST | `/staff/auctions/<id>/walk-in-bid` | staff.walk_in_bid | Staff | 4.1–4.4 | UR-8 | staff/walk_in_bid.html | Walk-In Bid → Bid Status. Saved with BidSource = Walk-In and EnteredByEmployeeID = the current employee. |
| GET | `/staff/auctions/<id>/bids` | staff.bid_history | Staff | 4.5 | UR-9 | staff/bid_history.html | Bid History. Auto-refreshes while Active. |
| GET | `/staff/auctions/<id>/summary` | staff.closing_summary | Staff | 5.3 | UR-10 | staff/closing_summary.html | Closing Summary (also sent by email) |

### 4.3 Sales manager

| Method | URL | Blueprint.view | Role | DFD | UR | Template | Notes |
|---|---|---|---|---|---|---|---|
| GET, POST | `/manager/vehicles/<id>/eligibility` | manager.eligibility | Mgr | 2.0 | UR-11 | manager/eligibility_form.html | Eligibility Approval (IsAuctionEligible, ReservePrice, ApprovedByEmployeeID) |
| GET | `/manager/reports` | manager.report_menu | Mgr | 6.0 | UR-12 | manager/reports/index.html | Report Request (type and date range) |
| GET | `/manager/reports/active` | manager.report_active | Mgr | 6.0 | UR-12 | manager/reports/active.html | Report 6.1 |
| GET | `/manager/reports/completed` | manager.report_completed | Mgr | 6.0 | UR-12 | manager/reports/completed.html | Report 6.2: starting vs final price |
| GET | `/manager/reports/performance` | manager.report_performance | Mgr | 6.0 | UR-12 | manager/reports/performance.html | Report 6.3: average days to sale and sell-through rate |
| GET | `/manager/reports/aging` | manager.report_aging | Mgr | 6.0 | UR-12 | manager/reports/aging.html | Report 6.4: aging inventory |
| GET | `/manager/auctions/<id>/second-chance` | manager.second_chance_review | Mgr | 5.4 | UR-13 | manager/second_chance.html | Shows the current winner and the ranked eligible bidders |
| POST | `/manager/auctions/<id>/second-chance` | manager.second_chance_offer | Mgr | 5.4 | UR-13 | — | Second Chance Decision = "offer to next bidder" |
| POST | `/manager/auctions/<id>/confirm-sale` | manager.confirm_sale | Mgr | 5.4 | UR-13 | — | Second Chance Decision = "confirm sale" (Second Chance → Won) |

Sales Managers can also use every `/staff/...` route (docs/02 §2.3: "Only Sales Staff or Sales Manager accounts create auctions and enter walk-in bids").

### 4.4 Administrator

| Method | URL | Blueprint.view | Role | DFD | UR | Template | Notes |
|---|---|---|---|---|---|---|---|
| GET | `/admin/employees` | admin.employee_list | Admin | 7.0 | UR-14 | admin/employee_list.html | |
| GET, POST | `/admin/employees/new` | admin.employee_new | Admin | 7.0 | UR-14 | admin/employee_form.html | Staff Account Data → Employee Account Record |
| GET, POST | `/admin/employees/<id>/edit` | admin.employee_edit | Admin | 7.0 | UR-14 | admin/employee_form.html | Role, active flag, optional password reset |
| GET | `/admin/settings` | admin.settings | Admin | 7.0 | UR-15 | admin/settings.html | |
| POST | `/admin/settings/<name>` | admin.setting_update | Admin | 7.0 | UR-15 | — | System Setting Change → Administration Confirmation |
| POST | `/admin/close-job` | admin.run_close_job | Admin | 5.1–5.3 | risk table | — | "Close expired auctions now". Uses the same safe job, and only closes auctions whose close time has passed. |

### 4.5 Coverage check

| Requirement or process | Covered by |
|---|---|
| UR-1 | `/register`, `/terms` |
| UR-2 | `/auctions` |
| UR-3 | `/auctions/<id>`, `/api/.../status` |
| UR-4 | `POST /auctions/<id>/bid` |
| UR-5 | bid panel standing, `/account/bids` |
| UR-6 | outbid and winning emails (4.4, 5.3) |
| UR-7 | `/staff/auctions/new`, `/edit`, `/cancel` |
| UR-8 | `/staff/auctions/<id>/walk-in-bid` |
| UR-9 | `/staff/auctions/<id>/bids` |
| UR-10 | `/staff/auctions/<id>/summary` and the closing summary email |
| UR-11 | `/manager/vehicles/<id>/eligibility` |
| UR-12 | `/manager/reports/*` |
| UR-13 | `/manager/auctions/<id>/second-chance`, `/confirm-sale` |
| UR-14 | `/admin/employees*` |
| UR-15 | `/admin/settings` |
| 1.0 | register |
| 2.0 | vehicles and eligibility |
| 3.1–3.4 | listing form, search, detail |
| 4.1–4.5 | bid, walk-in, history |
| 5.1–5.4 | scheduler, close-on-load, summary, second chance |
| 6.0 | reports |
| 7.0 | admin |

---

## 5. Forms: fields, validation and messages

**Conventions** (see design-system.md §5):
- Every field has a visible label.
- Errors appear under the field, plus an error summary at the top of the form.
- Values the user typed are kept when the form is re-shown.
- Server-side validation is always done. Browser checks (`required`, `min`, `step`, `pattern`) are only a convenience.
- Text fields are trimmed. Emails are lower-cased. Phone numbers have spaces, dashes, dots and parentheses removed before the 10–15 digit check.

### 5.1 Registration (`/register`): process 1.0, UR-1

| Field | Control | Validation | Error message |
|---|---|---|---|
| FirstName | text, max 50 | required; letters, spaces, hyphens and apostrophes | "Enter your first name." / "First name can use letters, spaces, hyphens and apostrophes only." / "First name must be 50 characters or fewer." |
| LastName | text, max 50 | same as FirstName | same wording, with "Last name" |
| EmailAddress | email, max 254 | required; `name@domain.tld`; unique in CUSTOMER | "Enter your email address." / "Enter an email address like name@example.com." / "An account with this email already exists. Log in instead." |
| PhoneNumber | tel, `inputmode="tel"` | required; 10–15 digits once formatting is removed | "Enter your phone number." / "Phone number must be 10 to 15 digits." |
| Password | password | at least 10 characters | "Password must be at least 10 characters." |
| Confirm password | password | equals Password | "Passwords don't match." |
| Accept bidder terms | checkbox, links to /terms | must be checked; sets TermsAcceptedAt = UTC now | "You must accept the bidder terms to register." |
| channel | hidden (`online` / `kiosk`) | maps to RegistrationChannel | — (invalid values fall back to Online) |

**On success:**
- The customer is logged in.
- The Registration Confirmation is shown: "Welcome, {FirstName}! Your account #{CustomerID} is ready ({EmailAddress})."
- On the kiosk, the page instead says "Please let a salesperson know you've registered", with a button to start over.

### 5.2 Login (`/login`, `/staff/login`)

| Field | Validation | Message |
|---|---|---|
| Email, Password | both required; matched against the hash | "Email or password is incorrect." (the same message for an unknown email or a wrong password) |
| Customer with IsActive = 0 | — | "Your account can’t sign in right now. Please contact the dealership." |
| Employee with IsActive = 0 | — | "This account is inactive. Contact the administrator." |

Login also does the following:
- Clears and regenerates the session.
- Sets `SESSION_COOKIE_SECURE`, `HTTPONLY` and `SAMESITE=Lax`.
- Expires the session after 8 hours.
- Limits attempts to 10 per 15 minutes per email, kept in memory (enough for one worker).

### 5.3 Auction search (`/auctions`): process 3.3, UR-2

| Field | Control | Validation | Message |
|---|---|---|---|
| Make | dropdown of makes that have Active auctions | must be one of the listed values | — |
| Model | text | at most 40 characters; matched with `LIKE` (partial match) | — |
| Year from / Year to | number | 1980 to current year + 1; from ≤ to | "Year from must be the same as or earlier than Year to." |
| Price min / Price max | number, step 100 | ≥ 0; min ≤ max. Compared with `COALESCE(CurrentHighBid, StartingPrice)`. | "Minimum price must be less than maximum price." |
| Max mileage | number | 0–999,999 | "Mileage must be a whole number from 0 to 999,999." |
| Sort | dropdown | Ending soonest (default), Lowest price, Highest price, Newest year, Lowest mileage | — |

If a filter value is invalid, the field shows its error and the filter is ignored. Results are paged, 12 per page. The empty state reads "No auctions match these filters. Clear filters".

### 5.4 Bid form (auction detail bid panel): processes 4.1–4.4, UR-4

| Field | Control | Browser check (before sending) | Message |
|---|---|---|---|
| BidAmount | text, `inputmode="decimal"`, pre-filled with the minimum next bid | required; a number; > 0; at most 2 decimals; `$` and `,` are removed | "Enter a bid amount." / "Enter an amount greater than $0." / "Use dollars and cents only, like 12500 or 12500.00." |

The server repeats the money check, then applies the rules **in this order**. The first rule that fails sets the message, word for word from docs/02 §1.3.2:

| Rule | Checked in | Rejected when | Message |
|---|---|---|---|
| R1 | 4.1, before the transaction | The customer's IsActive = 0, or TermsAcceptedAt is null | "Your account can’t place bids right now. Please contact the dealership." |
| R2 | 4.1, walk-in bids only | The current employee isn't an active Sales Staff or Sales Manager | "Walk-in bids must be entered by an active staff account." |
| R3 | 4.2, inside the lock | AuctionStatus ≠ 'Active' | "This auction is not open for bidding." |
| R4 | 4.2, inside the lock | `UTC_TIMESTAMP(6) >= CloseDateTime`, even if the close job hasn't run | "Bidding closed at {CloseDateTime as 'Dec 2, 2026 3:15 PM ET'}." |
| R5 | 4.2, inside the lock | Amount < minimum next bid (StartingPrice when there are no bids, otherwise CurrentHighBid + MinBidIncrement) | "Your bid must be at least ${minimum next bid, e.g. 12,600.00}." |

**Bid Status shown after an attempt:**
- **Accepted:** "Bid accepted. You're the high bidder at $12,600.00." Fields: BidID, BidAmount, BidStatus = Leading, CurrentHighBid.
- **Rejected:** an error alert with the rule message and "Minimum next bid: $X". The amount field is refilled with the minimum next bid. Nothing is saved (D4 holds accepted bids only), and the rejection is logged.

The button shows "Placing bid…" while submitting, to stop double submits.

### 5.5 Walk-in bid (`/staff/auctions/<id>/walk-in-bid`): UR-8

| Step | Field | Validation | Message |
|---|---|---|---|
| 1 | Customer lookup (email or phone) | must match exactly one CUSTOMER | "No registered customer matches that email or phone. Ask the customer to register at the kiosk first." |
| 2 | Shown for confirmation | Customer name, email and phone, with an Active/Inactive badge | — |
| 3 | BidAmount | same as 5.4 | same as 5.4 |
| 4 | Confirm checkbox: "I confirm the customer asked me to place this bid" | required | "Confirm that the customer asked for this bid." |

- Rules are checked in the order R1 (that customer), R2 (the logged-in employee), then R3–R5 under the lock. The 4.1 table lists R1 first.
- **Accepted:** "Walk-in bid of $X accepted for {FirstName LastName}. Entered by {staff name}."
- The bid is saved with BidSource = 'Walk-In' and EnteredByEmployeeID = the session employee, so `ck_bid_source_employee` is satisfied.

### 5.6 Vehicle form (`/staff/vehicles/new`, `/edit`): process 2.0

| Field | Control | Validation | Message |
|---|---|---|---|
| VIN | text, upper-cased, max 17 | exactly 17 characters; A–Z and 0–9 without I, O or Q; unique | "VIN must be 17 letters and digits, without I, O or Q." / "A vehicle with this VIN is already in inventory." |
| Make | text, max 30 | required | "Enter the make." |
| Model | text, max 40 | required | "Enter the model." |
| ModelYear | number | 1980 to current year + 1 | "Model year must be between 1980 and {current year + 1}." |
| Mileage | number | whole number, 0–999,999 | "Mileage must be a whole number from 0 to 999,999." |
| ExteriorColor | text, max 20 | optional | "Color must be 20 characters or fewer." |
| ConditionGrade | dropdown: Excellent, Good, Fair, Poor | required | "Choose a condition grade." |
| DateAcquired | date | required; not in the future | "Enter the date acquired." / "Date acquired can't be in the future." |
| AskingPrice | money | ≥ 0, at most 2 decimals | "Asking price must be $0.00 or more, with at most 2 decimals." |
| BuyersGuideURL | url | optional; starts with `https://`; at most 255 characters; required while the vehicle is eligible | "Buyers Guide link must start with https://" / "Buyers Guide link is required while the vehicle is approved for auction." |
| PhotoURL | url | optional; `https://`; at most 255 characters | "Photo link must start with https://" |

**On success:** "Vehicle {Year Make Model} (VIN …{last 6}) saved."

IsAuctionEligible and ReservePrice are **not** on this form. Only the manager sets them (5.7).

### 5.7 Eligibility approval (`/manager/vehicles/<id>/eligibility`): UR-11

| Field | Control | Validation | Message |
|---|---|---|---|
| IsAuctionEligible | checkbox "Approve for auction" | When it's checked, the vehicle must have a BuyersGuideURL. Unchecking isn't allowed while the vehicle has a Scheduled or Active auction. | "Add the Buyers Guide link to this vehicle before approving it for auction." / "This vehicle has a scheduled or active auction. Cancel the auction before removing approval." |
| ReservePrice | money, optional (blank = no reserve) | ≥ 0, at most 2 decimals. Can't change while an Active auction exists. | "Reserve price must be $0.00 or more, with at most 2 decimals." / "The reserve can't change while this vehicle's auction is active." |

- On approval, the system sets ApprovedByEmployeeID = the manager and EligibilityApprovedAt = UTC now, which satisfies `ck_vehicle_eligibility`.
- **On success:** "{Vehicle} approved for auction. Reserve: $X (or 'none')."
- The reserve price is shown only to staff and managers, never to customers.

### 5.8 Auction listing (`/staff/auctions/new`, `/edit`): processes 3.1 and 3.2, UR-7

| Field | Control | Validation (3.1) | Message |
|---|---|---|---|
| VehicleID | dropdown of eligible vehicles that have no Scheduled or Active auction | re-checked on the server | "This vehicle isn't approved for auction." / "This vehicle already has a scheduled or active auction." |
| StartingPrice | money | > 0, at most 2 decimals | "Starting price must be more than $0.00." |
| MinBidIncrement | money, pre-filled from the `DefaultBidIncrement` setting | 1.00–999,999.99; blank uses the default | "Minimum bid increment must be between $1.00 and $999,999.99." |
| OpenDateTime (ET) | datetime-local | required; a valid ET time | "Enter when bidding opens." |
| CloseDateTime (ET) | datetime-local | required; after open; in the future | "Closing time must be after opening time." / "Closing time must be in the future." |

**Saving (3.2):**
- AuctionStatus = 'Scheduled' if OpenDateTime is in the future, otherwise 'Active'.
- CreatedByEmployeeID = the session employee.
- The "one open auction per vehicle" check and the insert run in one transaction that locks the VEHICLE row (`SELECT … FOR UPDATE`), so two staff can't list the same car at the same moment.

**Listing Confirmation:** "Auction #{AuctionID} saved for {vehicle}. Status: {AuctionStatus}. Opens {OpenDateTime ET}; closes {CloseDateTime ET}."

**Edit and cancel:**
- Editing is allowed only while Scheduled: "Only scheduled auctions can be edited."
- Cancel asks first: "Cancel auction #12? This can't be undone."
- Cancel is allowed if the status is Scheduled, or Active with `CurrentHighBid IS NULL`, checked under `FOR UPDATE`. Otherwise: "This auction already has bids and can't be cancelled." / "Only scheduled or active auctions can be cancelled."
- Cancel success: "Auction #12 cancelled."

### 5.9 Second chance decision (`/manager/auctions/<id>/second-chance`): process 5.4, UR-13

| Control | Validation | Message |
|---|---|---|
| Review page | Shows the current Won or Second Chance bid, and a ranked list of eligible bidders (customer, highest bid, time, eligible yes/no with the reason) | — |
| Button "Winner did not complete the purchase — offer to next bidder" plus a confirm dialog | The auction must be Sold, and the BidID posted must be its current Won or Second Chance bid | "This auction isn't sold, so a second chance offer can't be made." / "This offer has already changed. Refresh the page." |
| Button "Confirm sale" (only when the current bid is Second Chance) | The bid must be Second Chance | "Only a second chance offer can be confirmed here." |

**Results:**
- Offer made: "Second chance offer sent to {name} at ${amount}. They have 48 hours to confirm with sales staff."
- No one eligible: "No eligible bidder is left. Auction #{id} is now No Qualifying Bid, and the vehicle can be listed again."
- Sale confirmed: "Sale confirmed. {name}'s bid is now Won."

### 5.10 Employee account (`/admin/employees/new`, `/edit`): UR-14

| Field | Validation | Message |
|---|---|---|
| FirstName, LastName | same as 5.1 | same as 5.1 |
| WorkEmail | email; unique in EMPLOYEE | "An employee account with this email already exists." |
| WorkPhone | optional; 10–15 digits | "Phone number must be 10 to 15 digits." |
| RoleCode | dropdown: Sales Staff, Sales Manager, Administrator | "Choose a role." |
| Initial password (new) / New password (edit, optional) | at least 10 characters | "Password must be at least 10 characters." |
| IsActive | checkbox | You can't deactivate yourself or remove your own Administrator role. There must always be at least one active Administrator. | "You can't deactivate or demote your own account." / "At least one active administrator is required." |

**Administration Confirmation:** "Employee #{EmployeeID} saved as {RoleCode}."

### 5.11 System settings (`/admin/settings`): UR-15

| Setting (seeded) | Validation | Message |
|---|---|---|
| DefaultBidIncrement | number, 1.00–999,999.99, at most 2 decimals | "Default bid increment must be a number from 1.00 to 999999.99." |
| SecondChanceHours | whole number, 1–168 | "Second chance hours must be a whole number from 1 to 168." |
| SettingDescription | optional, at most 255 characters | "Description must be 255 characters or fewer." |

- Each save sets UpdatedByEmployeeID and UpdatedAt.
- **Administration Confirmation:** "Setting {SettingName} changed to {SettingValue}."
- A new default increment applies only to auctions created afterwards. Existing auctions keep their own MinBidIncrement.

---

## 6. Reports and outputs

Every report has the following:
- a meaningful title and a `<caption>` naming the filters used
- a "Generated {now ET} by {user}" line
- right-aligned money
- an empty-state row
- print CSS (hides the nav, shows full tables) for the Milestone 3 screenshots

The date range defaults to the last 90 days, uses ET calendar days, and is applied to ClosedAt (or OpenDateTime for the active report).

### 6.1 Active Auctions report (UR-12)

| Columns | Auction #, Vehicle (Year Make Model), Status (Scheduled/Active), Opens, Closes, Starting price, Current high bid, # bids, Reserve, Reserve met? |
|---|---|
| Sort | Closes ascending |
| Source | AUCTION join VEHICLE, plus a count of BID rows |

### 6.2 Completed Auctions: Starting vs Final Price (UR-12, objective 5)

| Columns | Auction #, Vehicle, Closed at, Status (Sold / No Qualifying Bid), Starting price, Final price, Difference ($), Difference (%), Winner |
|---|---|
| Calculation | Difference = FinalPrice − StartingPrice; % = Difference / StartingPrice |
| Totals | Count, total final price, average % difference (Sold only) |
| Sort | Closed at descending |

### 6.3 Auction Performance: Days to Sale and Sell-Through (UR-12, objectives 1 and 4)

| Measure | Calculation |
|---|---|
| Average days to sale | Average of `DATEDIFF(ClosedAt, DateAcquired)` over Sold auctions closed in the range |
| Sell-through rate | Sold ÷ (Sold + No Qualifying Bid) for auctions closed in the range; shown as a % next to the **60% target**, with a met/not met badge |
| Breakdown table | By month: auctions closed, sold, no qualifying bid, sell-through %, average days to sale |

Cancelled auctions are left out of sell-through, because they never ran to closing.

### 6.4 Aging Inventory report (UR-12)

| Columns | VIN (last 6), Vehicle, Date acquired, **Days on lot** (calculated as `DATEDIFF(today ET, DateAcquired)` and never stored, per docs/02 §2.5), Asking price, Eligible?, Reserve, Current auction status (none / Scheduled / Active), Times auctioned |
|---|---|
| Filters | Minimum days on lot (default 45), Eligible only (checkbox) |
| Highlight | Days on lot ≥ 60 in warning color |
| Sort | Days on lot descending |

The report lists vehicles that are still in inventory: vehicles with no Sold auction.

### 6.5 Bid History (UR-9, process 4.5)

| Columns | Bid #, Time (ET, with seconds), Customer (name and #), Amount, Source (Online/Walk-In), Entered by, Status |
|---|---|
| Header | Auction #, vehicle, status, starting price, increment, current high bid, closes |
| Sort | BidAmount descending, then BidDateTime ascending (the ranking order) |

Customer names are shown only to staff.

### 6.6 Closing Summary (UR-10, process 5.3): page and email

| Fields | AuctionID, VehicleID with Year Make Model and VIN, AuctionStatus, FinalPrice, ClosedAt (ET); Winner: FirstName, LastName, EmailAddress, PhoneNumber; the bid status (Won or Second Chance); the deadline for a second chance customer to respond |
|---|---|

For No Qualifying Bid, the summary shows the reason (no bids, or reserve not met with the top bid amount) instead of a winner.

### 6.7 My Bids (UR-5)

| Columns | Vehicle (links to the auction), My highest bid, Standing (Leading / Outbid / Won / Reserve Not Met / Declined / Second Chance), Current high bid, Status, Closes or Closed |
|---|---|
| Sort | Active first (ending soonest), then most recently closed |

### 6.8 Emails (UR-6, process 4.4 and 5.3)

| Email | To | Fields (docs/02 §2.2) | Subject |
|---|---|---|---|
| Outbid Notice | the previous leader (if it's a different customer) | FirstName, AuctionID, vehicle, new CurrentHighBid, minimum next bid, time left, link | "You've been outbid on the {Year Make Model}" |
| Winning Notice | the winner, or the second chance customer | FirstName, AuctionID, vehicle, FinalPrice, "contact the dealership within 48 hours", dealership phone | "You won the {Year Make Model}!" / "Second chance offer: {Year Make Model}" |
| Closing Summary | the CreatedByEmployeeID staff member's WorkEmail, plus every active Sales Manager | the 6.6 fields | "Auction #{id} closed: {Sold at $X / No Qualifying Bid}" |

**Sending rules:**
- Emails are sent **after the database commit**. A failure is logged as `EMAIL_FAILED` and never undoes the bid or the close.
- Backends: `EMAIL_BACKEND=console` prints to the terminal; `resend` uses the Resend API.
- `EMAIL_REDIRECT_TO` applies D-2.

---

## 7. Core algorithms

### 7.1 Place a bid (4.1 → 4.4). `services/bidding.place_bid(auction_id, customer_id, amount, source, employee_id=None)`

1. **Money check** (form level): the amount parses as a Decimal, is > 0, and has at most 2 decimal places.
2. **4.1, R1:** load the CUSTOMER. Reject if IsActive = 0 or TermsAcceptedAt IS NULL.
3. **4.1, R2** (walk-in only): load the EMPLOYEE. Reject unless IsActive = 1 and RoleCode is in ('Sales Staff', 'Sales Manager').
4. `START TRANSACTION` (isolation REPEATABLE READ; the locking read always sees the latest committed row).
5. `SELECT … FROM AUCTION WHERE AuctionID = %s FOR UPDATE`. From here on, any other bid on this auction waits.
6. `SELECT UTC_TIMESTAMP(6) AS now`. **Activate-on-bid:** if AuctionStatus = 'Scheduled' and OpenDateTime ≤ now, set it to 'Active' in this same transaction. This is the "System, at OpenDateTime" change from docs/02 §1.3.3. It applies even if the job hasn't run yet, so the bid is checked against R4 and R5 instead of being rejected under R3. (If the close time has also passed, R4 then rejects the bid and closes the auction.)
7. **4.2, R3:** reject unless AuctionStatus = 'Active'.
8. **4.2, R4:** reject if now ≥ CloseDateTime, even though the auction is still Active because the job hasn't run yet. **Close-on-bid:** because the auction is expired and already locked, the same transaction also closes it (`close_locked_auction()`, 7.2 steps b–d). Then it commits the close, but not the bid, and sends the closing emails. The bidder sees the R4 message.
9. **4.2, R5:** `min_next = StartingPrice if CurrentHighBid IS NULL else CurrentHighBid + MinBidIncrement`. Reject if amount < min_next.
10. **4.3:**
    - `SELECT BidID, CustomerID FROM BID WHERE AuctionID=%s AND BidStatus='Leading'`, then update that bid to 'Outbid'.
    - `INSERT BID (…, BidDateTime = now, BidSource, EnteredByEmployeeID, BidStatus='Leading')`.
    - `UPDATE AUCTION SET CurrentHighBid = amount`.
11. `COMMIT`. On any rejection: `ROLLBACK` (except the close in step 8), log `BID_REJECTED`, and return `{accepted: False, rule, message, min_next}`.
12. **4.4** (after commit): if the previous leader is a different customer, send the Outbid Notice.

**Ties.** Because MinBidIncrement > 0, R5 means no two *accepted* bids on an auction can have the same amount. Of two equal bids sent at the same moment, the first to get the lock is accepted and the second is rejected under R5. The "earlier BidDateTime wins" rule is still built into every ranking query (`ORDER BY BidAmount DESC, BidDateTime ASC, BidID ASC`), so it holds even if data is entered another way.

A customer may raise their own leading bid. Their earlier bid becomes Outbid, and no email is sent to them.

### 7.2 Close auctions (5.1 → 5.3). `services/closing.run_close_job()`

It is called:
- every 60 seconds by APScheduler
- by `POST /admin/close-job`
- by `flask run-close-job`

**Sync on load and on bid.** The job isn't the only thing that moves an auction along. Whenever an auction is loaded or bid on, it is brought up to date first, so a page never shows a stale status and a bid is never judged against one:

| Where | What runs |
|---|---|
| `/auctions` (list) | Step a below (bulk activation) |
| `/auctions/<id>` and `/api/auctions/<id>/status` | `sync_auction(id)`: one transaction that locks the auction row, activates it if it's Scheduled and OpenDateTime ≤ now, and closes it (steps b–e) if it's Active and CloseDateTime ≤ now |
| `POST …/bid` and walk-in bids | The same checks inside the bid transaction (7.1 steps 6 and 8) |

`sync_auction` costs one indexed row read when nothing needs to change, so it adds almost nothing to page loads.

The steps:

a. **Activate due auctions** (the "System, at OpenDateTime" change):
   `UPDATE AUCTION SET AuctionStatus='Active' WHERE AuctionStatus='Scheduled' AND OpenDateTime <= UTC_TIMESTAMP(6)`. This single statement is safe to run twice. Its `WHERE` clause also makes it safe alongside a sync on load or a bid: whichever runs second finds nothing to change.

b. **5.1 Identify:** `SELECT AuctionID FROM AUCTION WHERE AuctionStatus='Active' AND CloseDateTime <= UTC_TIMESTAMP(6)`. For each ID, **in its own transaction:**
   - `SELECT … FOR UPDATE` on the auction row.
   - **Re-check** `AuctionStatus='Active' AND CloseDateTime <= now`. If it's no longer true, another run already closed it: `ROLLBACK` and skip.
   - `UPDATE … SET AuctionStatus='Closed', ClosedAt=now`.

c. **5.2 Determine the winner** (same transaction):
   - Find the top bid: `ORDER BY BidAmount DESC, BidDateTime ASC, BidID ASC LIMIT 1`.
   - Read ReservePrice from VEHICLE.
   - No bids → `AuctionStatus='No Qualifying Bid'`.
   - Top bid < reserve → top bid gets `'Reserve Not Met'`, and the auction becomes `'No Qualifying Bid'`.
   - Otherwise → top bid gets `'Won'`, the auction gets `FinalPrice = BidAmount` and `AuctionStatus='Sold'`.
   - The other bids stay 'Outbid'.

d. `COMMIT`. The CHECK constraints confirm the result: FinalPrice is set only for Sold, and ClosedAt is present.

e. **5.3 Notify** (after commit, only by the run that actually closed it): the Winning Notice to the winner, the Closing Summary to staff, and a log line `AUCTION_CLOSED`.

**Why it's safe to run twice at once:** the row lock makes a second run wait. When it gets the row, its re-check sees `AuctionStatus <> 'Active'` and skips, so each auction is closed once and each email is sent once. A `GET_LOCK('close_auctions', 0)` around the scheduled run also skips a run while another is still going, but correctness never depends on it.

**Locking order:** the bid path and the close path both lock the AUCTION row first and BID rows after, so they can't deadlock. If MySQL still reports a deadlock (error 1213) or a lock timeout (error 1205), the operation is retried once. A bid that still fails gets "Please try again."

### 7.3 Second chance (5.4). `services/closing.second_chance(auction_id, current_bid_id, manager_id)`

1. Transaction. Lock the AUCTION row `FOR UPDATE`. Require `AuctionStatus='Sold'` and that `current_bid_id` is its bid with status 'Won' or 'Second Chance'.
2. Set that bid to **'Declined'**.
3. Find the next eligible bid:
   - Use each customer's highest bid on this auction (ties go to the earlier BidDateTime).
   - Exclude customers who have **any 'Declined' bid on any auction of this VehicleID** ("has not already declined this vehicle").
   - Require `CUSTOMER.IsActive = 1`.
   - Require `BidAmount >= ReservePrice` (or no reserve).
   - Order by `BidAmount DESC, BidDateTime ASC`. Take the first.
4. If one is found: set that bid to **'Second Chance'** and `FinalPrice = BidAmount` (the status stays Sold). Commit, then **5.3** sends the Winning Notice (second chance wording, with the `SecondChanceHours` deadline) and a new Closing Summary.
5. If none is found: `AuctionStatus='No Qualifying Bid'`, `FinalPrice = NULL`. Commit, then email the staff summary. The vehicle can be listed again.
6. **Confirm sale:** lock, require that the bid is 'Second Chance', and set it to **'Won'**.

The system never makes an offer by itself. It acts only on the manager's POST. The 48-hour window is shown and emailed; it isn't enforced automatically (docs/02: "the sales manager can make another Second Chance Decision").

### 7.4 Polling and countdown (`static/js/auction.js`, about 120 lines, no libraries)

- On the detail page, `fetch('/api/auctions/<id>/status')` runs every 5 seconds. It pauses while the tab is hidden, and runs right away when the tab becomes visible again.
- The response includes `server_now_utc`. The script keeps `offset = server_now − Date.now()`, so the countdown uses the server's clock.
- The countdown ticks every second. It turns **amber under 1 hour** and **red under 5 minutes**. At 0 it shows "Bidding closed" and disables the bid button. The next poll shows the final status.
- When `current_high_bid` changes, the script updates the high bid, the minimum next bid and the standing badge, plays the motion in section 7.5, and updates one `role="status"` line.
- Without JavaScript, the page still works: values are rendered by the server, and the bid form posts normally.

### 7.5 Motion (added Dec 2, 2026)

Motion only shows a change of state, and every piece of it follows `prefers-reduced-motion`: under reduced motion the new state appears at once, with no animation. Colors and text still change, because they carry the meaning. Only `transform` and `opacity` are animated (Hallmark gate 10a). Nothing is hidden until a script runs: every element is visible by default (gate 62).

| Moment | What the user sees | How | Reduced motion | Built in |
|---|---|---|---|---|
| **New high bid** (yours after an accepted bid, or anyone's arriving by poll) | The current-bid figure flashes once: a lime tint fades out behind it over about 700ms | An overlay on the figure animates `opacity` 1 → 0 once (`@keyframes price-flash`). The figure itself changes instantly | The new figure appears with no flash | Step 8 (after your own accepted bid, from the server's response), step 11 (other bidders' bids, from the poll) |
| **You've been outbid** | The standing badge changes from green "You're the high bidder" to red "You've been outbid". The bid panel's edge turns red, the amount field refills with the new minimum, and the screen reader hears "You've been outbid. New high bid $X." | The badge swaps instantly, then settles in once (`opacity` 0.4 → 1 and `scale` 0.96 → 1, 220ms). The edge color changes with no animation. One `role="status"` message | The badge and edge change at once; the message is still announced | Step 8 (server-rendered states), step 11 (live change by poll) |
| **Countdown** | Steel above 1 hour, **amber under 1 hour**, **red under 5 minutes**, "Bidding closed" at 0 | Color class changes as it ticks; the time is always shown as text, so color is never the only signal | The same (no motion involved) | Step 8 (server-rendered colour), step 11 (live ticking) |
| **Homepage hero entrance** (step 7a) | On page load, the hero's car photograph and headline rise into place once | One reveal: `opacity` 0 → 1 and `translateY` 12px → 0, about 420ms, ease-out. A CSS animation that runs without JavaScript, so nothing waits on a script | The hero shows in its final state at once | Step 7a |

Red under 5 minutes adds one meaning to red. It now means Outbid, errors, *and* "about to close". docs/design-system.md section 2 records this.

---

## 8. Dialogue flows by role

These diagrams are the rubric's "dialogue sequence diagrams". Rounded boxes are screens, arrows are user actions, and dashed arrows are error paths that come back to the same screen with a message.

### 8.1 Customer

```mermaid
flowchart TD
  H([Home]) --> L([Auction list + filters])
  H --> R([Register]) -->|valid| RC([Registration confirmation]) --> L
  R -.->|errors: duplicate email, terms not accepted| R
  H --> LI([Customer login]) -->|ok| L
  LI -.->|Email or password is incorrect| LI
  L -->|filter| L
  L -->|select auction| D([Auction detail + bid panel])
  D -->|Place bid, not logged in| LI
  D -->|Place bid| V{R1–R5}
  V -->|accepted| D2([Detail: 'You're the high bidder'])
  V -.->|rejected: rule message + minimum next bid| D
  D2 -->|poll: someone outbids| D3([Detail: 'You've been outbid'])
  D3 -->|bid again| V
  H --> MB([My bids]) --> D
  D --> HP([Help: how bidding works])
```

| Screen | Next screen(s) | Errors and feedback |
|---|---|---|
| Register | Confirmation → Auction list | Field errors (5.1) |
| Auction list | Auction detail | "No auctions match these filters." |
| Auction detail | Same page with the result | R1–R5 messages; live status line; countdown |
| My bids | Auction detail | Empty state: "You haven't bid yet." |
| (Email) | Auction detail link | Outbid and winning notices |

### 8.2 Sales staff

```mermaid
flowchart TD
  SL([Staff login]) --> SD([Staff dashboard])
  SD --> VL([Vehicles]) --> VF([Add/Edit vehicle]) -->|saved| VL
  VF -.->|VIN / year / URL errors| VF
  SD --> AL([Auctions]) --> AN([New listing]) -->|3.1 valid| LC([Listing confirmation]) --> AL
  AN -.->|not eligible / already listed / close before open| AN
  AL --> AE([Edit listing - Scheduled only]) --> LC
  AL -->|Cancel + confirm| AL
  AL --> BH([Bid history - live])
  AL --> WB([Walk-in bid]) --> CL([Customer lookup]) --> WB2([Amount + confirm]) --> V{R1, R2, R3–R5}
  V -->|accepted| BH
  V -.->|rejected with message| WB2
  CL -.->|no match: send to kiosk| CL
  SD -->|Needs closing summary| CS([Closing summary]) --> SD
```

### 8.3 Sales manager

```mermaid
flowchart TD
  SL([Staff login]) --> MD([Dashboard])
  MD --> VL([Vehicles]) --> EA([Eligibility approval]) -->|approved| VL
  EA -.->|no Buyers Guide / auction active| EA
  MD --> RM([Reports menu]) --> R1([Active]) & R2([Completed: start vs final]) & R3([Performance: days to sale, sell-through]) & R4([Aging inventory])
  R1 & R2 & R3 & R4 -->|change date range| RM
  MD -->|Second chance pending| SC([Second chance review])
  SC -->|Winner declined: offer next| SC2{Eligible bidder?}
  SC2 -->|yes| SC3([Offer sent: Second Chance]) -->|customer completes| CF([Confirm sale: Won])
  SC2 -->|no| NQ([Auction: No Qualifying Bid])
  SC3 -->|customer declines| SC
  MD --> STAFF([All sales staff screens])
```

### 8.4 Administrator

```mermaid
flowchart TD
  SL([Staff login]) --> AD([Admin home])
  AD --> EL([Employees]) --> EF([New/Edit employee]) -->|saved: Administration confirmation| EL
  EF -.->|duplicate email / self-deactivate / last admin| EF
  AD --> ST([System settings]) -->|save| ST
  ST -.->|out-of-range value| ST
  AD -->|Close expired auctions now| AD
```

---

## 9. Test plan

**Setup:**
- pytest runs against a **separate MySQL 8 database** (`TEST_DATABASE_URL`, e.g. `auction_test`), because CHECK constraints, `FOR UPDATE` and `UTC_TIMESTAMP(6)` need real MySQL.
- `conftest.py` loads `schema.sql` once per test session and clears the tables before each test.
- Email uses a memory backend, so tests can check exactly which messages were sent.
- Time is controlled by setting auction open and close times relative to `UTC_TIMESTAMP()`, not by mocking the clock.
- Command: `pytest -q`.

This meets docs/01 §1.7: "every bidding rule has a written test case with an expected result".

### 9.1 Automated test cases

| ID | Area / rule | Setup and input | Expected result |
|---|---|---|---|
| T-01 | R5, first bid | Active auction, StartingPrice 10,000, no bids; bid 9,999.99 | Rejected: "Your bid must be at least $10,000.00." No BID row; CurrentHighBid still NULL |
| T-02 | R5, first bid at minimum | Same auction; bid 10,000.00 | Accepted; BID Leading; CurrentHighBid 10,000.00 |
| T-03 | R5, increment | High 10,000, increment 100; bid 10,099.99 | Rejected, minimum $10,100.00 |
| T-04 | R5, exactly at the minimum | Bid 10,100.00 | Accepted; the previous bid is Outbid; the new bid is Leading |
| T-05 | R4, after close but job not run | Status still Active, CloseDateTime 1 second ago, scheduler off | Rejected under R4 ("Bidding closed at …"); no BID row; the auction is now closed (Sold or No Qualifying Bid) by close-on-bid |
| T-06 | R4 message | Auction closed at a known time | Message reads "Bidding closed at Dec 2, 2026 3:15 PM ET." |
| T-07 | R3 | Scheduled (OpenDateTime still in the future), Cancelled, Sold and No Qualifying Bid auctions | Each rejected: "This auction is not open for bidding." |
| T-08 | R1 | Inactive customer (walk-in) | "Your account can’t place bids right now. Please contact the dealership." |
| T-09 | R2 | Walk-in bid by an inactive staff account, and by an Administrator | "Walk-in bids must be entered by an active staff account." |
| T-10 | Rule order | Inactive customer on a Closed auction with a low amount | The R1 message (the first rule that fails wins) |
| T-11 | Walk-in saved correctly | Valid walk-in bid | BidSource 'Walk-In', EnteredByEmployeeID = the staff member |
| T-12 | Money format | 0, −5, 12.345, "abc" | Form errors; the service is never called |
| T-13 | **Concurrency, equal bids** | Two threads with separate connections and a barrier; both bid the same valid amount | Exactly one accepted. The other is rejected under R5 with the new minimum. One Leading bid. CurrentHighBid = that amount. |
| T-14 | **Concurrency, 20 bids** | 20 threads with increasing amounts | Every accepted bid is ≥ the previous one + the increment; exactly one Leading; CurrentHighBid = max |
| T-15 | 4.4 outbid email | A then B outbids A | One email to A; none to B. A raising A's own bid sends no email. |
| T-16 | 5.2, reserve met | Top bid ≥ reserve | Sold; FinalPrice = top bid; bid Won; Winning Notice and Closing Summary sent |
| T-17 | 5.2, reserve not met | Top bid < reserve | No Qualifying Bid; top bid Reserve Not Met; FinalPrice NULL |
| T-18 | 5.2, no bids | No bids | No Qualifying Bid; ClosedAt set |
| T-19 | 5.2, no reserve | ReservePrice NULL, one bid | Sold |
| T-20 | 5.2, tie ranking | Two bids with the same amount inserted directly, different BidDateTime | The earlier one is Won |
| T-21 | **Close job run twice at once** | Two threads call `run_close_job()` on 3 expired auctions | Each auction closed once; ClosedAt set once; emails = 3 winning + 3 summaries (not 6 + 6) |
| T-22 | Close job leaves others alone | Active with a future close; Scheduled with a future open | Unchanged |
| T-23 | Activation by the job | Scheduled with OpenDateTime in the past; run the job | Becomes Active |
| T-23a | **Activate-on-bid** | Status still Scheduled, OpenDateTime 1 second ago, scheduler off; bid at the starting price | Accepted (**not** R3); the auction is now Active; the bid is Leading |
| T-23b | Activate-on-bid, already expired | Status still Scheduled, open and close times both in the past; bid | Rejected under R4; the auction is closed (No Qualifying Bid); no BID row |
| T-23c | **Activate-on-load** | Same Scheduled auction, scheduler off; GET the detail page, the status API and `/auctions` | Each shows it as Active, with the bid panel enabled |
| T-24 | Close-on-load | GET the detail page of an expired Active auction | The page shows the final status |
| T-25 | 5.4, next eligible | Winner declines; bidders B (inactive), C (below reserve), D (eligible) | Winner bid Declined; D's highest bid Second Chance; FinalPrice = D's amount |
| T-26 | 5.4, one bid per customer | D has several bids | Only D's highest is considered |
| T-27 | 5.4, previously declined | D declined this vehicle in an earlier auction | D is skipped |
| T-28 | 5.4, none left | No eligible bidder | No Qualifying Bid; FinalPrice NULL |
| T-29 | 5.4, confirm sale | Confirm a Second Chance bid | Bid becomes Won; auction stays Sold |
| T-30 | Listing, 3.1 | Ineligible vehicle; vehicle already Active; close ≤ open; close in the past | Each rejected with the 5.8 message |
| T-31 | Listing, default increment | Increment left blank | Uses DefaultBidIncrement |
| T-32 | Cancel | Scheduled → ok; Active with no bids → ok; Active with bids → rejected | As in 5.8 |
| T-33 | Edit | Editing an Active auction | Rejected: "Only scheduled auctions can be edited." |
| T-34 | **CHECK constraints** | Direct inserts: bad status, Sold without FinalPrice, FinalPrice on NQB, Closed without ClosedAt, close ≤ open, Walk-In without employee, Online with employee, eligible without Buyers Guide, mileage −1, year 1979, bad role/channel/condition | Each raises a MySQL CHECK error (3819) |
| T-35 | Registration | Valid; duplicate email; missing terms; bad phone | Created / the 5.1 messages; password stored hashed (never the plain text) |
| T-36 | Kiosk channel | POST `/register?channel=kiosk` | RegistrationChannel = 'Kiosk' |
| T-37 | Login | Wrong password; inactive customer; inactive employee | The 5.2 messages |
| T-38 | Role access | Customer → `/staff`; staff → `/manager/reports`; manager → `/admin/settings`; anonymous → bid POST | 403 / redirect to login |
| T-39 | Eligibility | Approve without Buyers Guide; unapprove with an active auction; approve OK | Messages; ApprovedBy and ApprovedAt set |
| T-40 | Admin | Duplicate WorkEmail; self-deactivate; last admin; setting out of range | The 5.10 and 5.11 messages; UpdatedBy and UpdatedAt set |
| T-41 | Reports | Known seed of 4 Sold, 1 NQB, 1 Cancelled | Sell-through 80%; average days to sale and % difference match hand calculations |
| T-42 | Time zone | UTC 2026-11-01 05:30 and 06:30 (the DST change) | Displayed as 1:30 AM EDT / 1:30 AM EST correctly; ET input converts back to the same UTC |
| T-43 | Status API | GET for an Active auction while logged in as the leader | JSON fields present; `viewer_standing = Leading` |
| T-44 | Performance | Bid round trip on Railway | Under 2 seconds (checked by hand with browser dev tools, NFR) |

### 9.2 Manual usability tests (for the rubric's "testing and usability assessment")

For each form and report, at 375px (phone emulation) and 1440px (desktop):
- the task can be completed without help
- the errors appear next to the fields and are readable
- the keyboard tab order makes sense
- there's no horizontal scroll
- contrast passes (browser accessibility check)
- the print view works for reports

Record the results in a table: tester, task, time, problems, fix.

Run one scripted walkthrough per role using the demo logins. Its screenshots go into the Milestone 3 report.

---

## 10. Demo seed data (`db/seed.sql`)

**How it works:**
- All times are relative to when the seed runs (`UTC_TIMESTAMP(6) - INTERVAL 3 DAY`, and so on). Re-seeding always gives live auctions.
- Passwords are the placeholder `'!set-with-flask-set-demo-passwords'`. It isn't a valid hash, so nobody can log in until `flask set-demo-passwords` runs (D-6).
- Every row satisfies the CHECK constraints, and the bid statuses agree with each auction's state.

### 10.1 Logins (one per role, plus extra bidders)

| Role | Email | Name | Notes |
|---|---|---|---|
| Customer | `customer@demo.test` | Casey Carter | Online; leading on one auction, outbid on another, won one |
| Customer | `bidder2@demo.test` | Jordan Lee | Online; competes with Casey |
| Customer | `kiosk@demo.test` | Riley Patel | Kiosk registration; walk-in bids |
| Customer | `inactive@demo.test` | Pat Morgan | IsActive = 0, to demo R1 |
| Sales Staff | `staff@demo.test` | Sam Rivera | Creates most auctions |
| Sales Staff | `staff2@demo.test` | Taylor Brooks | |
| Sales Manager | `manager@demo.test` | Morgan Diaz | Approves vehicles, reports, second chance |
| Administrator | `admin@demo.test` | Avery Kim | Inserted first (settings need UpdatedByEmployeeID) |

The `.test` domain is reserved, so these addresses never reach a real person. In any case, all mail goes to `EMAIL_REDIRECT_TO` (D-2).

**Settings:**
- `DefaultBidIncrement = 100.00` ("Default minimum bid increment for new auctions, in dollars")
- `SecondChanceHours = 48` ("Hours a second chance customer has to confirm the purchase")

### 10.2 Vehicles (13) and auctions (11)

| # | Vehicle (example) | Days on lot | Eligible / reserve | Auction | Status and bids |
|---|---|---|---|---|---|
| V1 | 2019 Honda Accord EX, 48,200 mi, Good | 72 | Yes / $15,000 | A1, closes in 2 days | **Active**; 3 bids; Casey Leading |
| V2 | 2017 Ford F-150 XLT, 91,000 mi, Fair | 95 | Yes / $18,000 | A2, closes **10 minutes** after seeding | **Active**; 2 bids, reserve met. Use it to demo the automatic close live. |
| V3 | 2020 Toyota RAV4 LE, 36,500 mi, Excellent | 64 | Yes / none | A3, closes in 1 day | **Active**; no bids |
| V4 | 2016 Chevrolet Malibu LT, 102,300 mi, Fair | 120 | Yes / $7,500 | A4, closes in 3 days | **Active**; Casey Outbid by Jordan |
| V5 | 2018 Nissan Rogue SV, 67,800 mi, Good | 58 | Yes / $12,000 | A5, opens in 1 day | **Scheduled** |
| V6 | 2015 Jeep Wrangler Sport, 88,000 mi, Good | 110 | Yes / $16,000 | A6, closed 5 days ago | **Sold**; Casey Won at $17,400; Jordan's and Riley's (walk-in) bids are above reserve, for the second chance demo |
| V7 | 2018 Subaru Outback, 74,000 mi, Good | 130 | Yes / $14,000 | A7, closed 20 days ago | **Sold** (for the reports) |
| V8 | 2014 BMW 328i, 96,500 mi, Fair | 140 | Yes / $11,000 | A8, closed 12 days ago | **No Qualifying Bid**; top bid Reserve Not Met |
| V9 | 2013 Mazda3 i Touring, 121,000 mi, Poor | 150 | Yes / none | A9, closed 8 days ago | **No Qualifying Bid**; no bids |
| V10 | 2019 Hyundai Elantra SEL, 41,000 mi, Good | 50 | Yes / $10,000 | A10 | **Cancelled** |
| V11 | 2017 Kia Sorento LX, 83,000 mi, Good | 85 | Yes / $13,000 | A11, closed 35 days ago | **Sold** |
| V12 | 2021 Honda Civic Sport, 22,000 mi, Excellent | 12 | No | — | Not eligible (fixed-price inventory) |
| V13 | 2016 Ford Escape SE, 99,000 mi, Fair | 70 | No | — | Not eligible; shows in the aging report |

- VINs are valid-looking 17-character values with no I, O or Q.
- PhotoURL is filled with stable https stock-photo links for V1–V6 and left empty for the rest, to show the placeholder.
- BuyersGuideURL is set for every eligible vehicle.

---

## 11. Build order

Each step ends with tests passing (where it has tests) and **one commit** with the message shown.

Two things drive the order:
- **Bidding and closing come early**, because they are the highest risks (docs/01 §1.8).
- **Deploy early.** The app goes to Railway right after auth (step 5), so hosting problems show up while the app is still small. From then on, **every step is pushed and redeployed**, and checked on the live site before the next step starts.

| Step | Work | Done when (local) | Live check after redeploy | Commit message |
|---|---|---|---|---|
| 0 | Design system and this plan | Docs reviewed | — | `Add design system and build plan` |
| 1 | Repo skeleton: `.gitignore`, `.env.example`, `requirements.txt` (including gunicorn), `.python-version`, `wsgi.py`, `create_app`, config, `/healthz`, README stub | `flask run` serves `/healthz` | — | `Set up Flask app skeleton and project config` |
| 2 | `db/schema.sql`, `db/seed.sql`, `db.py` (UTC session, transactions, BIT→bool), `flask init-db --seed`, `set-demo-passwords`, `scripts/reset_db.ps1`, CHECK-constraint tests (T-34) | Schema loads in local MySQL; T-34 passes | — | `Add MySQL schema, seed data and database helpers` |
| 3 | Tailwind standalone build, tokens, `base.html`, partial macros, error pages, placeholder SVG | Base page matches design-system.md at 375px and desktop | — | `Add Tailwind build, design tokens and base layout` |
| 4 | Customer register (including kiosk) and login, staff login, logout, `role_required`, 403 | T-35 to T-38 pass | — | `Add customer registration, logins and role-based access` |
| **5** | **First Railway deploy** (section 13.2): create the GitHub repo and push (section 12), `railway.json`, variables, an `init-db --create` option, then `flask init-db --create --seed` and `set-demo-passwords` against the new production database `used_car_auction` (D-8), generate the domain | — | `/healthz` returns 200 over HTTPS; register a test customer; log in as each demo role; a wrong role gets the 403 page; times show in ET | `Add Railway deployment config` |
| 6 | Vehicles CRUD (2.0) and manager eligibility (UR-11) | T-39 passes | Add a vehicle as staff, approve it as manager | `Add vehicle inventory and auction eligibility approval` |
| 7 | Listing create/edit/cancel (3.1, 3.2), search (3.3), detail (3.4) | T-30 to T-33 pass | Create a listing; search and open it on a phone | `Add auction listings, search and detail page` |
| 7a | **Homepage hero with real car photographs and one entrance animation** (section 7.5). Run as a Hallmark full redesign of `/` only, with its hero stage and hero review. The rest of the app keeps the Vantage restyle. Photos per Q-11 | Hero lint stage passes (`--stage hero`); with reduced motion on, the hero shows at once; nothing is hidden without JavaScript | The hero on a phone and at 1280 × 800: headline, sentence, button and photo on the first screen | `Add homepage hero with vehicle photos` |
| 8 | Bidding service and bid form (4.1–4.3), activate-on-bid, rejection logging. **Bid panel motion, first part** (section 7.5): the price flash after your own accepted bid, the server-rendered Leading/Outbid states with the red panel edge, and the countdown colors (amber under 1 hour, red under 5 minutes) | T-01 to T-14 pass; reduced-motion check | Place an accepted bid and a rejected one (R5) on the live site; `BID_REJECTED` shows in the Railway logs | `Add bid processing with row locking and rules R1-R5` |
| 9 | Close job, activation, activate/close on load and on bid, scheduler | T-16 to T-24 pass (including T-23a to T-23c) | **Re-seed the live database** (fresh relative times); the logs show the job every minute; A2 closes within 1 minute of its close time; a Scheduled auction turns Active on time | `Add auction closing job and scheduler` |
| 10 | Notifications: console and Resend backends, redirect, outbid/winning/summary emails | T-15 passes; email visible in the console | `flask send-test-email` and a real outbid email arrive in the redirect inbox | `Add email notifications with Resend and console fallback` |
| 11 | Status API, `auction.js` polling and countdown, My Bids. **Bid panel motion, live part** (section 7.5): the price flash when another bid arrives by poll, the live change to "You've been outbid" with its announcement, and the countdown changing color as it ticks | T-43 passes; manual check on a phone; reduced-motion check | Two browsers: a bid in one shows in the other within 5 s; the countdown matches the server time | `Add live high-bid polling, countdown and My Bids` |
| 12 | Walk-in bids, customer lookup, bid history, closing summary, staff dashboard | T-11 passes | Walk-in bid for the kiosk customer; R1 shown for the inactive customer | `Add walk-in bids, bid history and closing summary` |
| 13 | Second chance and confirm sale (5.4) | T-25 to T-29 pass | Run the second chance flow on seeded auction A6 | `Add second chance offers` |
| 14 | Reports 6.1–6.4 with print CSS | T-41 passes | Open each report; print preview | `Add management reports` |
| 15 | Admin employees and settings, manual close button | T-40 passes | Change DefaultBidIncrement; create and deactivate a staff account | `Add administration of staff accounts and settings` |
| 16 | Help pages, terms, inline "?" help | Every form links to its help section | Help links work | `Add help pages and bidder terms` |
| 17 | Full test run, usability pass (9.2), fixes | All tests green; checklist done | Usability checklist repeated on the live site at 375px; bid round trip under 2 s (T-44) | `Fix usability issues from testing` |
| 18 | README final: live link, screenshots, demo logins | README reviewed | Re-seed for the demo recording | `Finish README with live demo link` |

**Every screen is checked before its commit** (added Dec 2, 2026, from step 4 on). A screen isn't done until all three checks pass, and the commit message says what they found and fixed:

1. **UX guidelines (ui-ux-pro-max).** *Full review only for the bid panel (steps 8 and 11) and the reports (step 14), per Joel on Dec 2, 2026. Other screens get a quick pass against the priority list.* Run the skill's `--domain ux` search for each concern the screen has. Examples:
   - forms: `"form validation error"`, `"accessible authentication"`, `"password input"`
   - tables: `"data table mobile responsive"`
   - live data: `"live badge count screen reader"`
   - motion: `"reduced motion animation"`

   Also walk its priority list (accessibility, touch, layout, forms and feedback, navigation). Fix every High-severity finding.
2. **Hallmark lint.** Run `python scripts/lint_ui.py <routes> [--as customer|staff|manager|admin]`. It renders the screens through the app, signed in as that role when needed, and runs `sloplint` on what the browser receives. It must report 0 FAIL and 0 REFLEX; every WARN is fixed, or answered or dismissed in the stylesheet stamp.
3. **Browser check** at 375px and 1280px: no horizontal scroll, focus visible, and the screen's states (empty, error, full) seen.

Before each commit:
- `pytest -q`
- `scripts/build_css.ps1` if templates or CSS changed
- the three screen checks above, for every screen the step adds or changes
- `git status`
- `git grep -nI -E "re_[A-Za-z0-9]{10,}|password\s*=\s*['\"][^'\"]{4,}"` to catch secrets

After each commit, from step 5 on:
- `git push`. Railway redeploys `main` automatically.
- Watch the deploy in the Railway dashboard until it's healthy. If a deploy fails, fixing it comes before the next step.
- Run the step's live check from the table above.

---

## 12. GitHub repository setup

1. Rename the local branch: `git branch -m master main`.
2. In build step 5, create the public repo (D-3) and push. Each command is confirmed with Joel first:
   ```powershell
   gh repo create used-car-auction --public --source . --remote origin --description "Used Car Auction System - MIST 4020"
   git push -u origin main
   ```
3. **`.gitignore`:**
   ```
   .env
   .env.*
   !.env.example
   .venv/
   venv/
   __pycache__/
   *.pyc
   .pytest_cache/
   *.log
   instance/
   tailwindcss*.exe
   tailwindcss-*
   .vscode/
   .idea/
   *.sql.gz
   dumps/
   ```
4. **`.env.example`** (dummy values only):
   ```
   FLASK_DEBUG=1
   SECRET_KEY=change-me-to-a-long-random-string
   # Either a URL...
   DATABASE_URL=mysql://auction_user:change-me@127.0.0.1:3306/used_car_auction
   # ...or Railway's MYSQLHOST / MYSQLPORT / MYSQLUSER / MYSQLPASSWORD / MYSQLDATABASE
   TEST_DATABASE_URL=mysql://auction_user:change-me@127.0.0.1:3306/used_car_auction_test
   APP_TZ=America/New_York
   SCHEDULER_ENABLED=1
   EMAIL_BACKEND=console          # console | resend
   RESEND_API_KEY=re_xxxxxxxxxxxxxxxx
   EMAIL_FROM=Used Car Auction <onboarding@resend.dev>
   EMAIL_REDIRECT_TO=you@example.com
   DEMO_PASSWORD=choose-a-demo-password
   DEALERSHIP_PHONE=6035550100
   ```
5. **README.md outline:**
   - What the system is, with one paragraph plus the scope table summary
   - Live site link and demo logins (emails only; the password comes from the report)
   - Features by role
   - Tech stack
   - Run locally on Windows: Python 3.12, MySQL 8 or Docker, venv, `.env`, `flask init-db --seed`, `flask set-demo-passwords`, `flask run`, Tailwind build
   - Running tests
   - Project structure
   - Docs links
   - How closing and bidding stay fair (short)
   - Deployment
   - Course and author line
6. Repo settings: add a description and topics. Optionally protect `main` from force pushes.

---

## 13. Deployment

### 13.1 Local development (Windows)

```powershell
py -3.12 -m venv .venv
```
```powershell
.\.venv\Scripts\Activate.ps1
```
```powershell
pip install -r requirements.txt
```
There's no local MySQL (D-7). Copy `.env.example` to `.env`, then set:
- `DATABASE_URL` to the Railway MySQL service's `MYSQL_PUBLIC_URL`
- `TEST_DATABASE_URL` to the same URL with the database name changed to `used_car_auction_test`
- `DEMO_PASSWORD` to a password of your own

```powershell
copy .env.example .env
```
```powershell
.\scripts\reset_db.ps1
```
```powershell
.\scripts\build_css.ps1 -Watch
```
```powershell
flask --app wsgi run --debug
```

gunicorn doesn't run on Windows. The Flask dev server is used locally, and gunicorn only on Railway. Both use the same MySQL server (D-7), so the SQL and time zone handling are the same in both places.

### 13.2 Railway

1. Create a Railway project, then **New → Database → MySQL**. This creates the variables `MYSQLHOST`, `MYSQLPORT`, `MYSQLUSER`, `MYSQLPASSWORD`, `MYSQLDATABASE`, `MYSQL_URL` and `MYSQL_PUBLIC_URL`.
2. **New → GitHub Repo → used-car-auction.** Railway builds the Python app from `requirements.txt` and `.python-version`.
3. **`railway.json`:**
   ```json
   {
     "$schema": "https://railway.com/railway.schema.json",
     "deploy": {
       "startCommand": "gunicorn -w 1 --threads 4 -b 0.0.0.0:$PORT --access-logfile - wsgi:app",
       "healthcheckPath": "/healthz",
       "restartPolicyType": "ON_FAILURE"
     }
   }
   ```
4. **Variables on the web service:**
   - `DATABASE_URL=mysql://${{MySQL.MYSQLUSER}}:${{MySQL.MYSQLPASSWORD}}@${{MySQL.MYSQLHOST}}:${{MySQL.MYSQLPORT}}/used_car_auction`. This is the production database (D-8): the same server, but **not** the `railway` database that development uses.
   - `SECRET_KEY` (a random 64-character value)
   - `SCHEDULER_ENABLED=1`
   - `EMAIL_BACKEND=resend`
   - `RESEND_API_KEY`
   - `EMAIL_FROM`
   - `EMAIL_REDIRECT_TO`
   - `DEMO_PASSWORD`
   - `APP_TZ=America/New_York`
   - `DEALERSHIP_PHONE`
5. **Create and load the production database once**, from the Windows PC. Copy `MYSQL_PUBLIC_URL` from the MySQL service's Variables tab, and **change the database name at the end from `/railway` to `/used_car_auction`**. The internal `MYSQL_URL` can't be reached from outside Railway. Step 5 adds a `--create` option to `init-db` that runs `CREATE DATABASE IF NOT EXISTS` first. Then, in a terminal where the venv is active:
   ```powershell
   $env:DATABASE_URL = "<MYSQL_PUBLIC_URL with /used_car_auction at the end>"
   ```
   ```powershell
   flask --app wsgi init-db --create --seed
   ```
   ```powershell
   $env:DEMO_PASSWORD = "<the live demo password>"; flask --app wsgi set-demo-passwords
   ```
   `flask init-db` runs the SQL files through PyMySQL, so no MySQL client is needed. Close that terminal afterwards, so the production URL doesn't stay in its environment.
6. **Settings → Networking → Generate Domain** for an HTTPS `*.up.railway.app` URL (NFR: HTTPS).
7. Keep **App Sleeping / Serverless off**, so the service stays always on and the scheduler keeps running (objective 3: close within 1 minute).
8. **Backups** (NFR: nightly): turn on Railway volume backups for the MySQL service if the plan offers them (Q-6). As well, or instead, document a nightly `mysqldump` against `MYSQL_PUBLIC_URL`. Dumps are git-ignored.
9. **Check (build step 5, the first deploy):**
   - `/healthz` returns 200 over HTTPS
   - log in as each demo role
   - register a test customer
   - a wrong role gets the 403 page

   Each later step adds its own live check (section 11). For example, from step 9 the logs show `close job ran` every minute, and A2 closes on time.
10. Automatic deploys from `main` are on, so each push redeploys. Re-seeding is a deliberate manual step only: once after step 9, when the seeded close times need to be fresh, and again before the demo recording.

### 13.3 Resend

1. Sign up at resend.com.
2. **API Keys → Create** (permission: sending access). Put it only in Railway variables and your local `.env`.
3. `EMAIL_FROM=Used Car Auction <onboarding@resend.dev>` and `EMAIL_REDIRECT_TO=<the inbox for your Resend account>` (D-2).
4. Test locally with `EMAIL_BACKEND=resend`, then `flask send-test-email`, and confirm it arrives.
5. Later, if a domain is bought: add it in Resend, create the SPF/DKIM DNS records, change `EMAIL_FROM`, and remove `EMAIL_REDIRECT_TO`.

---

## 14. Open questions

All eleven are settled (Dec 2, 2026). Joel decided Q-4 and Q-11, and accepted the proposed default for every other question.

| # | Question | Final answer |
|---|---|---|
| Q-1 | MySQL CHECK constraints can't call `CURDATE()`, so "ModelYear 1980 to current year + 1" can't be fully enforced in the database. | `CHECK (ModelYear >= 1980)`; the application enforces the upper bound. Note this in the data dictionary. |
| Q-2 | Should VIN characters, phone digits and email format also get CHECK constraints (with `REGEXP_LIKE`), or stay application-only, as the dictionary lists them as masks? | Application-only, matching the dictionary |
| Q-3 | Customer password reset isn't in the user requirements. | Out of scope; customers call the dealership. The admin can reset *staff* passwords (UR-14). |
| Q-4 | Who can deactivate a **customer** (needed for R1)? The DFD has no process that updates D1 after registration. | **Decided:** no new screen and no DFD change. R1 stays as designed and is demoed with the inactive customer in the seed data (`inactive@demo.test`). For now, customer deactivation happens outside the app. Joel notes this in the Milestone 3 report. |
| Q-5 | Can a listing be edited while Active with no bids? | No, only while Scheduled. Cancel and relist instead. |
| Q-6 | Railway backups on the Hobby plan: are volume backups available? | Use them if offered; otherwise a documented nightly `mysqldump` |
| Q-7 | Is email and phone verification at registration (risk table mitigation) in scope? | Out of scope for this build; listed as future work |
| Q-8 | Does the 48-hour second chance window need to be enforced automatically? | No. It's shown and emailed, and the manager acts (docs/02 says the manager makes another decision). |
| Q-9 | Closing summary recipients | The staff member who created the auction plus all active Sales Managers |
| Q-10 | Repo visibility differs from docs/01 §1.7 ("private") | Public (D-3); note the change in the Milestone 3 report |
| Q-11 | Where do the "real car photos" for the hero and the vehicles come from? | **Decided (Dec 2, 2026):** freely licensed photographs of the same make and model from Wikimedia Commons. They're saved in `app/static/img/vehicles/` (never hot-linked), and each is credited in the footer with its author and license. Hallmark never invents or stages a product photo |
