-- =====================================================================
-- Used Car Auction System: demo seed data (docs/04-build-plan.md section 10)
-- Run after schema.sql with `flask init-db --seed`.
--
-- * All times are relative to when the seed runs, so a re-seed always
--   gives live auctions. Times are UTC (the app sets time_zone '+00:00').
-- * No real passwords: every account gets an unusable placeholder hash.
--   Run `flask set-demo-passwords` to set DEMO_PASSWORD on the demo logins.
-- * .test email addresses are reserved and never reach a real person.
-- * Every row satisfies the CHECK constraints, and bid statuses agree
--   with each auction's state.
-- =====================================================================

SET time_zone = '+00:00';
SET @now = UTC_TIMESTAMP(6);
SET @today = UTC_DATE();
SET @nohash = '!set-with-flask-set-demo-passwords';
SET @guide = 'https://www.ftc.gov/business-guidance/resources/dealers-guide-used-car-rule';

-- ---------------------------------------------------------------------
-- EMPLOYEE (D5). The administrator comes first: settings need an updater.
-- ---------------------------------------------------------------------
INSERT INTO EMPLOYEE (EmployeeID, FirstName, LastName, WorkEmail, WorkPhone, RoleCode, PasswordHash, CreatedAt, IsActive) VALUES
  (1, 'Avery',  'Kim',    'admin@demo.test',   '6035550101', 'Administrator', @nohash, @now - INTERVAL 200 DAY, b'1'),
  (2, 'Morgan', 'Diaz',   'manager@demo.test', '6035550102', 'Sales Manager', @nohash, @now - INTERVAL 200 DAY, b'1'),
  (3, 'Sam',    'Rivera', 'staff@demo.test',   '6035550103', 'Sales Staff',   @nohash, @now - INTERVAL 180 DAY, b'1'),
  (4, 'Taylor', 'Brooks', 'staff2@demo.test',  '6035550104', 'Sales Staff',   @nohash, @now - INTERVAL 150 DAY, b'1');

-- ---------------------------------------------------------------------
-- SYSTEM_SETTING (D6)
-- ---------------------------------------------------------------------
INSERT INTO SYSTEM_SETTING (SettingID, SettingName, SettingValue, SettingDescription, UpdatedByEmployeeID, UpdatedAt) VALUES
  (1, 'DefaultBidIncrement', '100.00', 'Default minimum bid increment for new auctions, in dollars', 1, @now - INTERVAL 200 DAY),
  (2, 'SecondChanceHours',   '48',     'Hours a second chance customer has to confirm the purchase', 1, @now - INTERVAL 200 DAY);

-- ---------------------------------------------------------------------
-- CUSTOMER (D1). Pat Morgan is inactive, to demo rule R1.
-- ---------------------------------------------------------------------
INSERT INTO CUSTOMER (CustomerID, FirstName, LastName, EmailAddress, PhoneNumber, PasswordHash, TermsAcceptedAt, RegistrationChannel, RegisteredAt, IsActive) VALUES
  (1, 'Casey',  'Carter', 'customer@demo.test', '6035550111', @nohash, @now - INTERVAL 60 DAY, 'Online', @now - INTERVAL 60 DAY, b'1'),
  (2, 'Jordan', 'Lee',    'bidder2@demo.test',  '6035550112', @nohash, @now - INTERVAL 55 DAY, 'Online', @now - INTERVAL 55 DAY, b'1'),
  (3, 'Riley',  'Patel',  'kiosk@demo.test',    '6035550113', @nohash, @now - INTERVAL 50 DAY, 'Kiosk',  @now - INTERVAL 50 DAY, b'1'),
  (4, 'Pat',    'Morgan', 'inactive@demo.test', '6035550114', @nohash, @now - INTERVAL 45 DAY, 'Online', @now - INTERVAL 45 DAY, b'0');

-- ---------------------------------------------------------------------
-- VEHICLE (D2). V1-V11 are approved for auction by the sales manager
-- (EmployeeID 2); V12-V13 are fixed-price inventory only.
-- PhotoURL: freely licensed Wikimedia Commons photos of the same model (Q-11),
-- stored in app/static/img/vehicles/ and credited on /photo-credits.
-- ---------------------------------------------------------------------
INSERT INTO VEHICLE (VehicleID, VIN, Make, Model, ModelYear, Mileage, ExteriorColor, ConditionGrade, DateAcquired, AskingPrice,
                     BuyersGuideURL, PhotoURL, IsAuctionEligible, ReservePrice, ApprovedByEmployeeID, EligibilityApprovedAt) VALUES
  ( 1, '1HGCV1F36KA028415', 'Honda',     'Accord EX',       2019,  48200, 'Gray',  'Good',      @today - INTERVAL  72 DAY, 18995.00, @guide, '/static/img/vehicles/v01.jpg', b'1', 15000.00, 2, @now - INTERVAL 45 DAY),
  ( 2, '1FTEW1EG5HFA73120', 'Ford',      'F-150 XLT',       2017,  91000, 'Silver',   'Fair',      @today - INTERVAL  95 DAY, 22995.00, @guide, '/static/img/vehicles/v02.jpg', b'1', 18000.00, 2, @now - INTERVAL 45 DAY),
  ( 3, '2T3H1RFV8LW091537', 'Toyota',    'RAV4 LE',         2020,  36500, 'White',  'Excellent', @today - INTERVAL  64 DAY, 24995.00, @guide, '/static/img/vehicles/v03.jpg', b'1',     NULL, 2, @now - INTERVAL 45 DAY),
  ( 4, '1G1ZE5ST4GF214689', 'Chevrolet', 'Malibu LT',       2016, 102300, 'Silver',   'Fair',      @today - INTERVAL 120 DAY,  9495.00, @guide, '/static/img/vehicles/v04.jpg', b'1',  7500.00, 2, @now - INTERVAL 45 DAY),
  ( 5, '5N1AT2MV7JC756204', 'Nissan',    'Rogue SV',        2018,  67800, 'Black',  'Good',      @today - INTERVAL  58 DAY, 15495.00, @guide, '/static/img/vehicles/v05.jpg', b'1', 12000.00, 2, @now - INTERVAL 45 DAY),
  ( 6, '1C4AJWAG3FL562918', 'Jeep',      'Wrangler Sport',  2015,  88000, 'Yellow',    'Good',      @today - INTERVAL 110 DAY, 19995.00, @guide, '/static/img/vehicles/v06.jpg', b'1', 16000.00, 2, @now - INTERVAL 45 DAY),
  ( 7, '4S4BSANC6J3341075', 'Subaru',    'Outback 2.5i',    2018,  74000, 'Green',  'Good',      @today - INTERVAL 130 DAY, 17495.00, @guide, '/static/img/vehicles/v07.jpg', b'1', 14000.00, 2, @now - INTERVAL 45 DAY),
  ( 8, 'WBA3A5C58EF603927', 'BMW',       '328i',            2014,  96500, 'Blue',   'Fair',      @today - INTERVAL 140 DAY, 12995.00, @guide, '/static/img/vehicles/v08.jpg', b'1', 11000.00, 2, @now - INTERVAL 45 DAY),
  ( 9, 'JM1BL1V71D1823465', 'Mazda',     'Mazda3 i Touring',2013, 121000, 'Blue',   'Poor',      @today - INTERVAL 150 DAY,  5995.00, @guide, '/static/img/vehicles/v09.jpg', b'1',     NULL, 2, @now - INTERVAL 45 DAY),
  (10, '5NPD84LF2KH497031', 'Hyundai',   'Elantra SEL',     2019,  41000, 'Gray',  'Good',      @today - INTERVAL  50 DAY, 14495.00, @guide, '/static/img/vehicles/v10.jpg', b'1', 10000.00, 2, @now - INTERVAL 45 DAY),
  (11, '5XYPG4A33HG278156', 'Kia',       'Sorento LX',      2017,  83000, 'Blue',   'Good',      @today - INTERVAL  85 DAY, 15995.00, @guide, '/static/img/vehicles/v11.jpg', b'1', 13000.00, 2, @now - INTERVAL 45 DAY),
  (12, '2HGFC2F86MH539204', 'Honda',     'Civic Sport',     2021,  22000, 'Blue',   'Excellent', @today - INTERVAL  12 DAY, 23495.00, NULL,   '/static/img/vehicles/v12.jpg', b'0',     NULL, NULL, NULL),
  (13, '1FMCU0GX5GUA81376', 'Ford',      'Escape SE',       2016,  99000, 'Gold',   'Fair',      @today - INTERVAL  70 DAY,  8995.00, NULL,   '/static/img/vehicles/v13.jpg', b'0',     NULL, NULL, NULL);

-- ---------------------------------------------------------------------
-- AUCTION (D3): one auction in every status.
--   A1  Active, closes in 2 days, Casey leading
--   A2  Active, closes 10 minutes after seeding (demo of the automatic close; reserve met)
--   A3  Active, no bids
--   A4  Active, Casey outbid by Jordan
--   A5  Scheduled, opens tomorrow
--   A6  Sold 5 days ago, Casey won; Riley and Jordan above reserve (second chance demo)
--   A7  Sold 20 days ago
--   A8  No Qualifying Bid, reserve not met
--   A9  No Qualifying Bid, no bids
--   A10 Cancelled
--   A11 Sold 35 days ago
-- Sold + No Qualifying Bid = 3 + 2, so the sell-through rate is 60%.
-- ---------------------------------------------------------------------
INSERT INTO AUCTION (AuctionID, VehicleID, CreatedByEmployeeID, StartingPrice, MinBidIncrement, OpenDateTime, CloseDateTime,
                     AuctionStatus, CurrentHighBid, FinalPrice, ClosedAt, CreatedAt) VALUES
  ( 1,  1, 3, 14000.00, 100.00, @now - INTERVAL  2 DAY, @now + INTERVAL  2 DAY,     'Active',            15200.00,     NULL, NULL,                                       @now - INTERVAL  3 DAY),
  ( 2,  2, 3, 16000.00, 250.00, @now - INTERVAL  3 DAY, @now + INTERVAL 10 MINUTE,  'Active',            18500.00,     NULL, NULL,                                       @now - INTERVAL  4 DAY),
  ( 3,  3, 4, 20000.00, 100.00, @now - INTERVAL  1 DAY, @now + INTERVAL  1 DAY,     'Active',                NULL,     NULL, NULL,                                       @now - INTERVAL  2 DAY),
  ( 4,  4, 4,  6000.00, 100.00, @now - INTERVAL  2 DAY, @now + INTERVAL  3 DAY,     'Active',             6500.00,     NULL, NULL,                                       @now - INTERVAL  3 DAY),
  ( 5,  5, 3, 10000.00, 100.00, @now + INTERVAL  1 DAY, @now + INTERVAL  4 DAY,     'Scheduled',             NULL,     NULL, NULL,                                       @now - INTERVAL  1 DAY),
  ( 6,  6, 3, 14000.00, 200.00, @now - INTERVAL 12 DAY, @now - INTERVAL  5 DAY,     'Sold',              17400.00, 17400.00, @now - INTERVAL  5 DAY + INTERVAL 20 SECOND, @now - INTERVAL 13 DAY),
  ( 7,  7, 4, 12000.00, 100.00, @now - INTERVAL 27 DAY, @now - INTERVAL 20 DAY,     'Sold',              14600.00, 14600.00, @now - INTERVAL 20 DAY + INTERVAL 20 SECOND, @now - INTERVAL 28 DAY),
  ( 8,  8, 3,  8000.00, 100.00, @now - INTERVAL 19 DAY, @now - INTERVAL 12 DAY,     'No Qualifying Bid',  9800.00,     NULL, @now - INTERVAL 12 DAY + INTERVAL 20 SECOND, @now - INTERVAL 20 DAY),
  ( 9,  9, 4,  4000.00, 100.00, @now - INTERVAL 15 DAY, @now - INTERVAL  8 DAY,     'No Qualifying Bid',     NULL,     NULL, @now - INTERVAL  8 DAY + INTERVAL 20 SECOND, @now - INTERVAL 16 DAY),
  (10, 10, 3, 11000.00, 100.00, @now + INTERVAL  2 DAY, @now + INTERVAL  6 DAY,     'Cancelled',             NULL,     NULL, NULL,                                       @now - INTERVAL  3 DAY),
  (11, 11, 4, 11000.00, 100.00, @now - INTERVAL 42 DAY, @now - INTERVAL 35 DAY,     'Sold',              13400.00, 13400.00, @now - INTERVAL 35 DAY + INTERVAL 20 SECOND, @now - INTERVAL 43 DAY);

-- ---------------------------------------------------------------------
-- BID (D4): accepted bids only. Each bid beats the previous high bid by at
-- least the auction's MinBidIncrement (rule R5). Walk-in bids name the
-- staff member who entered them (ck_bid_source_employee).
-- ---------------------------------------------------------------------
INSERT INTO BID (BidID, AuctionID, CustomerID, EnteredByEmployeeID, BidAmount, BidDateTime, BidSource, BidStatus) VALUES
  -- A1 Active: Casey leading at 15,200
  ( 1,  1, 2, NULL, 14000.00, @now - INTERVAL 40 HOUR, 'Online',  'Outbid'),
  ( 2,  1, 1, NULL, 14500.00, @now - INTERVAL 30 HOUR, 'Online',  'Outbid'),
  ( 3,  1, 2, NULL, 15000.00, @now - INTERVAL 20 HOUR, 'Online',  'Outbid'),
  ( 4,  1, 1, NULL, 15200.00, @now - INTERVAL  6 HOUR, 'Online',  'Leading'),
  -- A2 Active, closing soon: Jordan leading at 18,500 (reserve 18,000 met)
  ( 5,  2, 2, NULL, 17000.00, @now - INTERVAL 50 HOUR, 'Online',  'Outbid'),
  ( 6,  2, 3,    3, 18000.00, @now - INTERVAL 26 HOUR, 'Walk-In', 'Outbid'),
  ( 7,  2, 2, NULL, 18500.00, @now - INTERVAL  2 HOUR, 'Online',  'Leading'),
  -- A4 Active: Casey outbid by Jordan
  ( 8,  4, 1, NULL,  6000.00, @now - INTERVAL 36 HOUR, 'Online',  'Outbid'),
  ( 9,  4, 2, NULL,  6500.00, @now - INTERVAL 12 HOUR, 'Online',  'Leading'),
  -- A6 Sold: Casey won at 17,400; Riley 16,800 and Jordan 16,200 are above the 16,000 reserve
  (10,  6, 3,    3, 15000.00, @now - INTERVAL 11 DAY,  'Walk-In', 'Outbid'),
  (11,  6, 2, NULL, 16200.00, @now - INTERVAL  9 DAY,  'Online',  'Outbid'),
  (12,  6, 3,    4, 16800.00, @now - INTERVAL  7 DAY,  'Walk-In', 'Outbid'),
  (13,  6, 1, NULL, 17400.00, @now - INTERVAL  6 DAY,  'Online',  'Won'),
  -- A7 Sold: Jordan won at 14,600
  (14,  7, 1, NULL, 13000.00, @now - INTERVAL 25 DAY,  'Online',  'Outbid'),
  (15,  7, 2, NULL, 14600.00, @now - INTERVAL 22 DAY,  'Online',  'Won'),
  -- A8 No Qualifying Bid: top bid 9,800 is below the 11,000 reserve
  (16,  8, 2, NULL,  8500.00, @now - INTERVAL 17 DAY,  'Online',  'Outbid'),
  (17,  8, 1, NULL,  9800.00, @now - INTERVAL 14 DAY,  'Online',  'Reserve Not Met'),
  -- A11 Sold: Jordan won at 13,400
  (18, 11, 3,    3, 12500.00, @now - INTERVAL 40 DAY,  'Walk-In', 'Outbid'),
  (19, 11, 2, NULL, 13400.00, @now - INTERVAL 37 DAY,  'Online',  'Won');
