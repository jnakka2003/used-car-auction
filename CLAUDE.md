# Used Car Auction System (MIST 4020)

Flask 3 + Jinja + Tailwind v3 (standalone CLI) + MySQL 8 (PyMySQL, no ORM) on Railway. Windows dev machine.
**docs/ is the source of truth**: 01 requirements, 02 design (DFDs, ERD, data dictionary, rules R1-R5), 04 build plan (steps, forms, messages, tests), design-system.md, 05-handoff.md (current state). Don't change the data model or business rules without asking Joel.

## Commands (PowerShell, from the project folder)

Run these from PowerShell, not Git Bash: Git Bash rewrites `/login`-style arguments into Windows paths.

```powershell
.\.venv\Scripts\Activate.ps1
```
```powershell
flask --app wsgi run --debug                  # dev server; or the "flask-dev" preview (port 5000, no reload: restart after Python changes)
```
```powershell
python -m pytest -q -p no:cacheprovider       # ~7 min: every test hits the remote Railway MySQL test DB
```
```powershell
.\scripts\build_css.ps1                        # rebuild app/static/css/app.css (commit it); -Watch while editing
```
```powershell
python scripts\lint_ui.py / /auctions /auctions/1 [--as customer|staff|manager|admin] [--stage hero]
```
```powershell
.\scripts\reset_db.ps1                         # DEV db only: drop, schema, seed, demo passwords
```
```powershell
flask --app wsgi run-close-job                 # close expired auctions now
```
```powershell
flask --app wsgi send-test-email [address]     # check the email backend
```

Deploy: `git push` to `main` and Railway redeploys automatically. Check https://used-car-auction-production.up.railway.app/healthz, which shows the database and the closing job's heartbeat.

## Databases (one Railway MySQL server, three databases)

- **`railway`** is development (`DATABASE_URL` in `.env`). `reset_db.ps1` and `flask init-db` act on it.
- **`used_car_auction`** is production (D-8). To touch it, point `DATABASE_URL` at it for one command only (`MYSQL_PUBLIC_URL` with `/used_car_auction` at the end), with `SCHEDULER_ENABLED=0`. Re-seeding production wipes all live data.
- **`used_car_auction_test`** is for pytest (`TEST_DATABASE_URL`). The fixtures refuse to run unless the name ends in `_test`.
- Never print `DATABASE_URL` or any password: parse it inside a script.

## Standing rules

- **Never type Joel's demo password** (`DEMO_PASSWORD`) into any site, live or local. For browser checks, use the dev-only `/dev/sign-in/<customer|staff|manager|admin>?next=/path` route (debug and tests only, never on Railway), or `lint_ui.py --as <role>`.
- **Design system: Hallmark "Vantage" theme** (docs/design-system.md). All colors and fonts come from tokens in `app/static/src/tokens.css`; Tailwind names are `paper`, `ink`, `muted`, `rule`, `accent` (lime), `success`, `warning`, `danger` and `info`. Never write literal colors.
  - **Lime** is only for the primary action, focus and live auctions.
  - **Status meanings:** green = Leading/Won/Sold; amber = under 1 h / Reserve Not Met; red = Outbid / errors / under 5 min.
  - **Always:** 4.5:1 text contrast, visible focus, 44px targets, and color never the only signal.
  - **No dashes as copy, no middle-dot meta strings:** use `.meta-row` with hairlines.
- **Screen checks before every commit that adds or changes a screen:**
  1. `scripts/lint_ui.py` on the rendered routes: 0 FAIL, 0 REFLEX; any WARN fixed, or answered/dismissed in the stamp at the top of `input.css`.
  2. Browser check at 375px and 1280px.
  3. Full ui-ux-pro-max UX-guideline review only for the bid panel (steps 8 and 11) and the reports (step 14); a quick pass for the rest.
- Tailwind drops class names built dynamically (`alert-{{ x }}`). Write full class names in a dict or literal.
- One commit per build step, with a clear message ending with the Co-Authored-By line; then push, redeploy and run the step's live check (docs/04 section 11).
- Commits use Joel's GitHub no-reply email (set in this repo's git config). Keep it.
- Messages shown to users come from docs/04 section 5, written once in `app/services/validators.py` or the service. Tests assert them word for word.
- Emails go out only after the database commit. A failure is logged and never undoes a bid or close.
