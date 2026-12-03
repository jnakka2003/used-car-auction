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

Requires Python 3.12. MySQL 8 setup is added in build step 2.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
flask --app wsgi run --debug
```

Then open http://127.0.0.1:5000/healthz.

## Run the tests

```powershell
pytest -q
```
