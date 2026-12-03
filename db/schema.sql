-- =====================================================================
-- Used Car Auction System: database schema (MySQL 8.0.16 or later)
-- Source: docs/02-design.md section 3.0 (data dictionary) and
--         docs/04-build-plan.md section 3.
-- WARNING: drops and recreates every table. Run with `flask init-db`.
-- All times are stored in UTC: every app connection runs
-- SET time_zone = '+00:00' before using CURRENT_TIMESTAMP(6).
-- =====================================================================

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS BID, AUCTION, VEHICLE, SYSTEM_SETTING, CUSTOMER, EMPLOYEE;
SET FOREIGN_KEY_CHECKS = 1;

-- D5 Employee File: sales staff, sales manager and administrator accounts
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

-- D1 Customer File: registered bidders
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

-- D6 System Setting File: values the administrator can change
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

-- D2 Vehicle File: every used vehicle in inventory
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
  ReservePrice           DECIMAL(10,2)  NULL,          -- NULL means no reserve
  ApprovedByEmployeeID   INT            NULL,
  EligibilityApprovedAt  DATETIME(6)    NULL,
  CONSTRAINT pk_vehicle               PRIMARY KEY (VehicleID),
  CONSTRAINT uq_vehicle_vin           UNIQUE (VIN),
  CONSTRAINT fk_vehicle_approver      FOREIGN KEY (ApprovedByEmployeeID) REFERENCES EMPLOYEE (EmployeeID),
  CONSTRAINT ck_vehicle_model_year    CHECK (ModelYear >= 1980),            -- upper bound (current year + 1) checked by the app, Q-1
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

-- D3 Auction File: one row per auction listing, including its result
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

CREATE INDEX ix_auction_status_close  ON AUCTION (AuctionStatus, CloseDateTime);
CREATE INDEX ix_auction_vehicle       ON AUCTION (VehicleID, AuctionStatus);

-- D4 Bid File: accepted bids only (rejected bids are never stored)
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

CREATE INDEX ix_bid_rank      ON BID (AuctionID, BidAmount, BidDateTime);
CREATE INDEX ix_bid_customer  ON BID (CustomerID);
