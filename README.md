# Used Car Auction System

A web app that lets a used car dealership run timed online auctions on selected vehicles, alongside its regular fixed-price sales. Customers register and bid from a computer or phone. Sales staff list vehicles and enter bids for walk-in customers. The sales manager approves vehicles for auction, handles second chance offers and reads the reports. An administrator manages staff accounts and settings.

Built for MIST 4020 (Milestone 3) with Python 3.12, Flask, MySQL 8 and Tailwind CSS, hosted on Railway.

## Live site

**https://used-car-auction-production.up.railway.app**

Health check: [/healthz](https://used-car-auction-production.up.railway.app/healthz) shows the database and the closing job's last run.

### Demo logins

The password is the same for every demo account. It is given in the Milestone 3 report, never in this public repository.

| Role | Email | Sign in at |
|---|---|---|
| Customer | `customer@demo.test` (Casey Carter) | [/login](https://used-car-auction-production.up.railway.app/login) |
| Customer | `bidder2@demo.test` (Jordan Lee) | /login |
| Customer, registered at the kiosk | `kiosk@demo.test` (Riley Patel) | /login |
| Customer, inactive (shows rule R1) | `inactive@demo.test` (Pat Morgan) | /login |
| Sales Staff | `staff@demo.test` (Sam Rivera) | [/staff/login](https://used-car-auction-production.up.railway.app/staff/login) |
| Sales Staff | `staff2@demo.test` (Taylor Brooks) | /staff/login |
| Sales Manager | `manager@demo.test` (Morgan Diaz) | /staff/login |
| Administrator | `admin@demo.test` (Avery Kim) | /staff/login |

The `.test` addresses never reach a real inbox: every email is redirected to the project's own inbox, with the real recipient shown in the subject (decision D-2).

The demo data is seeded relative to the time it is loaded. Right after a re-seed, auction #2 (2017 Ford F-150) closes 10 minutes later, to show the automatic close.

## Features by role

| Role | What they can do |
|---|---|
| Visitor | Browse and filter live auctions, open an auction, read the help pages and bidder terms, register (online or at the showroom kiosk) |
| Customer | Bid; see the high bid, minimum next bid, standing and countdown update live every 5 seconds; My bids; outbid, winning and second chance emails |
| Sales Staff | Dashboard; vehicles; create, edit and cancel listings; look up a customer and enter a walk-in bid; live bid history; closing summaries |
| Sales Manager | Everything staff can do, plus approving vehicles for auction with a reserve price, second chance offers and confirming the sale, and four reports (active auctions, completed auctions, performance against the 60% sell-through target, aging inventory) with print views |
| Administrator | Staff accounts (create, change role, deactivate, reset password), system settings (default bid increment, second chance hours) and a "close expired auctions now" button |

## How bidding and closing stay fair

- **One clock.** Every time-based rule reads the time from MySQL (`UTC_TIMESTAMP(6)`) inside the transaction. Times are stored in UTC and shown in Eastern Time.
- **Row locking.** A bid locks the auction row (`SELECT … FOR UPDATE`) and checks rules R3 to R5 inside the lock, so two bids sent at the same moment are judged one after the other. Rejected bids are never stored; each is logged with its rule.
- **Closing.** An in-app scheduler closes expired auctions every minute. An auction is also brought up to date whenever it is loaded or bid on, so a page never shows a stale status. The close job re-checks each auction under its row lock, so it is safe if two copies run at once and every email goes out once.
- **Emails after commit.** Notifications are sent only after the database commit; a failed email is logged and never undoes a bid or a close.

## Tech stack

Python 3.12, Flask 3, Jinja templates, PyMySQL (plain SQL, no ORM), MySQL 8, APScheduler, Tailwind CSS 3 (standalone CLI, the built CSS is committed), a little vanilla JavaScript (polling, countdown, form helpers), Resend for email, gunicorn on Railway. Passwords are hashed with scrypt; every form carries a CSRF token.

## Documentation

- [Requirements](docs/01-requirements.md)
- [Design: DFDs, ERD, data dictionary, business rules](docs/02-design.md)
- [Build plan: routes, forms, messages, tests](docs/04-build-plan.md)
- [Design system](docs/design-system.md)
- [Build status and decisions](docs/05-handoff.md)

## Project structure

```
app/
  blueprints/   routes: public, auth, account, api, staff, manager, admin
  services/     business rules, one module per DFD process (customers, vehicles,
                listings, bidding, closing, reports, admin) plus notifications
  templates/    Jinja pages and emails
  static/       built CSS, JavaScript, vehicle photos
db/             schema.sql (every CHECK constraint) and seed.sql (demo data)
tests/          pytest suite against a real MySQL test database
scripts/        CSS build, database reset, screen lint
```

## Run locally (Windows)

Requires Python 3.12. Development uses the project's Railway MySQL server through its public URL, so no local MySQL is needed.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and set:
- `DATABASE_URL`: the MySQL server's URL. On Railway, this is the MySQL service's `MYSQL_PUBLIC_URL` (database `railway` for development).
- `TEST_DATABASE_URL`: the same URL with the database name changed to `used_car_auction_test`. The tests create this database and empty it on every run.
- `DEMO_PASSWORD`: a password of your own, at least 10 characters.
- `EMAIL_BACKEND=console` prints emails to the terminal; `resend` sends them (needs `RESEND_API_KEY` and `EMAIL_REDIRECT_TO`).

Build the database and start the app:

```powershell
.\scripts\reset_db.ps1
flask --app wsgi run --debug
```

`reset_db.ps1` deletes and recreates every table in the `DATABASE_URL` database, loads the demo data and sets the demo passwords. Then open http://127.0.0.1:5000.

After changing templates, rebuild the CSS with `.\scripts\build_css.ps1` (it needs the Tailwind standalone CLI, see the script) and commit `app/static/css/app.css`.

Other commands:

| Command | What it does |
|---|---|
| `flask --app wsgi run-close-job` | Close expired auctions now |
| `flask --app wsgi send-test-email` | Send a test email with the configured backend |
| `flask --app wsgi backup-db` | Write a full SQL backup of the database to `dumps/` |

## Run the tests

```powershell
python -m pytest -q
```

The suite covers every bidding rule (R1 to R5), concurrent bids, the closing job run twice at once, second chance offers, reports, administration and every form's messages. It runs against `TEST_DATABASE_URL` and refuses to start unless that database's name ends in `_test`. Every test talks to the remote MySQL server, so a full run takes about 7 minutes.

## Deployment

Railway runs one always-on web service (`gunicorn -w 1 --threads 4`, see `railway.json`) and a MySQL service. Pushing to `main` redeploys automatically. Production uses its own database, `used_car_auction`, on the same MySQL server (decision D-8), so local re-seeds and test runs never touch live data.

### Backups

If the Railway plan offers volume backups, turn them on for the MySQL service (Q-6). As well, or instead, take a backup with the app's own command, which needs no MySQL client:

```powershell
$env:DATABASE_URL = "<MYSQL_PUBLIC_URL with /used_car_auction at the end>"; flask --app wsgi backup-db; Remove-Item Env:DATABASE_URL
```

It writes `dumps/<database>-<UTC time>.sql` (git ignores `dumps/`). To run it nightly, create a Windows Task Scheduler task that runs that line at 2:00 AM from the project folder with the venv's `flask.exe`. To restore, load the file into an empty database with any MySQL client.

## Course

MIST 4020, Milestone 3.
