# Used Car Auction System

A web app that lets a used car dealership run timed online auctions on selected vehicles, alongside its regular fixed-price sales. Customers register and bid from a computer or phone. Sales staff manage listings and enter bids for walk-in customers. The sales manager approves vehicles and reviews reports. An administrator manages staff accounts and settings.

Built for MIST 4020 (Milestone 3) with Python 3.12, Flask, MySQL 8 and Tailwind CSS, hosted on Railway.

> **Status:** under construction. This README is completed in the final build step, with the live site link, demo logins and screenshots.

## Documentation

- [Requirements](docs/01-requirements.md)
- [Design: DFDs, ERD, data dictionary](docs/02-design.md)
- [Design system](docs/design-system.md)
- [Build plan](docs/04-build-plan.md)

## Run locally (Windows)

Requires Python 3.12 and a MySQL 8 server. Development uses the project's Railway MySQL service through its public URL, so nothing needs to be installed locally.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and set:
- `DATABASE_URL`: the MySQL server's URL. On Railway, this is the MySQL service's `MYSQL_PUBLIC_URL`.
- `TEST_DATABASE_URL`: the same URL with the database name changed to `used_car_auction_test`. The tests create this database and empty it on every run.
- `DEMO_PASSWORD`: a password of your own, at least 10 characters.

Build the database and start the app:

```powershell
.\scripts\reset_db.ps1
flask --app wsgi run --debug
```

`reset_db.ps1` deletes and recreates every table in the `DATABASE_URL` database, loads the demo data, and sets the demo passwords. Then open http://127.0.0.1:5000/healthz.

## Run the tests

```powershell
pytest -q
```

The tests run against `TEST_DATABASE_URL` and refuse to start unless that database's name ends in `_test`.
