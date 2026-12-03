# Handoff: where the build stands (Dec 3, 2026)

- **Live site:** https://used-car-auction-production.up.railway.app (health: `/healthz`)
- **Repo:** https://github.com/jnakka2003/used-car-auction (public, `main`)
- **Tests:** 208 passing, about 7 minutes (remote MySQL).
- **Next:** step 10 is finished except for the Resend key; then steps 11 to 18.

Read CLAUDE.md first for commands and standing rules, then docs/04-build-plan.md for each step's scope, tests and live check.

## Steps done

| Step | Commit | What |
|---|---|---|
| 0 | `ea49ce2`, `b8ceb20` | Design system and build plan; deploy early, activate auctions on load |
| 1 | `2d8cdcc` | Flask skeleton, config, `/healthz` |
| 2 | `b9d4c0e` | schema.sql (every CHECK from the data dictionary), seed.sql, db helpers, init-db, set-demo-passwords |
| 3 | `c3aec0c` | Tailwind build, tokens, base layout, macros, error pages |
| — | `9ee5183` | Homepage with live featured auctions (Joel's request, outside the plan) |
| — | `72b68e6` | Restyle to the Hallmark Vantage theme |
| — | `7c8801e` | Plan: bid panel motion (section 7.5), step 7a, per-screen checks |
| 4 | `12d7ad2` | Registration (including kiosk), customer and staff logins, roles, CSRF, `lint_ui.py` |
| 5 | `5c33023` | Railway deploy config, `init-db --create`, ProxyFix |
| 6 | `ad39aee` | Vehicles and the manager's eligibility approval |
| 7 | `1bb4378` | Staff listings, public search and auction detail |
| 7a | `1fdd523` | Hero with Wikimedia Commons photos, `/photo-credits`, entrance animation |
| 8 | `a3cd789` | Bidding (R1 to R5 under `FOR UPDATE`), bid panel, first part of the motion |
| 9 | `9aaa8a8` | Closing job (APScheduler, every 60 s), activate and close on load and on bid |
| 10 | `fda8cf5` | Emails (console, resend, memory backends; redirect); `send-test-email` |
| 10+ | `7d39a5b` | Closing-job heartbeat on `/healthz` |

## Decisions

| # | Decision |
|---|---|
| D-1 | `VEHICLE.PhotoURL VARCHAR(255) NULL` added (the only data model change). It also accepts local paths `/static/img/vehicles/*.jpg`; note this in the Milestone 3 data dictionary. |
| D-2 | Resend test sender `onboarding@resend.dev`; `EMAIL_REDIRECT_TO` sends every email to one inbox, with the real recipient in the subject |
| D-3 | The GitHub repo is public (differs from docs/01 section 1.7 "private"; note in the report) |
| D-4 | Kiosk registration via `/register?channel=kiosk`; the kiosk is never left signed in |
| D-5 | Separate customer and staff logins (two tables) |
| D-6 | No passwords in the repo. Seed hashes are unusable; `flask set-demo-passwords` uses `DEMO_PASSWORD` from the environment |
| D-7 | No local MySQL: development uses the Railway server (database `railway`); tests use `used_car_auction_test` |
| D-8 | Production uses its own database `used_car_auction` on the same server |

## Open questions, all settled

| # | Answer |
|---|---|
| Q-1 | `CHECK (ModelYear >= 1980)`; the app enforces "current year + 1" (MySQL CHECK can't call CURDATE) |
| Q-2 | VIN, phone and email formats are checked by the app only |
| Q-3 | No customer password reset; customers call the dealership |
| Q-4 | No customer-deactivation screen, no DFD change; R1 demoed with seeded inactive customer `inactive@demo.test` |
| Q-5 | Listings are editable only while Scheduled and not yet open |
| Q-6 | Railway backups if the plan offers them, else a documented nightly `mysqldump` (still to write up, step 18) |
| Q-7 | Email and phone verification out of scope |
| Q-8 | The 48-hour second-chance window is shown, not enforced |
| Q-9 | Closing summary goes to the listing's creator plus every active Sales Manager |
| Q-10 | Public repo (see D-3) |
| Q-11 | Wikimedia Commons photos of the same model, saved in the repo and credited (`app/static/img/vehicles/credits.json`, `/photo-credits`, caption on the detail page) |

## Known issue: late closes during a redeploy

After the step 9 re-seed, production's A2 closed **186 s late** (04:53:55 for 04:50:48 UTC). A deploy was replacing the container at that moment. The scheduler starts on the first request after a container starts (the health check) and catches up at once, so a close that falls during a redeploy can lag by a minute or two. Outside deploys, `/healthz` showed the job running every 60 s with no errors. The objective is to close within 1 minute: avoid pushing right before a demo auction's close time, or call `POST /admin/close-job` (step 15) or `flask run-close-job`.

## What's left

1. **Step 10, Resend:** waiting on Joel to add the key.
   - Joel sets `EMAIL_BACKEND=resend`, `RESEND_API_KEY` and `EMAIL_REDIRECT_TO` (his Resend account address) in `.env` himself.
   - The same three plus `EMAIL_FROM=Used Car Auction <onboarding@resend.dev>` go into the Railway web service's variables.
   - Then run `flask --app wsgi send-test-email` and trigger a real outbid on dev.
   - If Resend gives trouble, keep the console backend and move on (Joel's call).
2. **Step 11:** status API `/api/auctions/<id>/status` (it should call `closing.sync_auction`), `auction.js` polling every 5 s with the server-time offset, the live part of the motion in section 7.5 (price flash via `.flash-once`, outbid change with `.badge-settle`, one `role="status"` message), and `/account/bids` (My bids). Full UX review on the bid panel.
3. **Step 12:** walk-in bids (`bidding.place_bid(..., source="Walk-In", employee_id=...)`, then `notifications.outbid` and `closing.after_close` as in `public.place_bid`), customer lookup, bid history, closing summary page `/staff/auctions/<id>/summary` (the closing email already links to it), staff dashboard `/staff`.
4. **Step 13:** second chance and confirm sale (docs/04 7.3). `notifications.auction_closed(outcome, second_chance=True)` already exists.
5. **Step 14:** reports 6.1 to 6.4 with print CSS (print palette already in tokens.css). Full UX review.
6. **Step 15:** admin employees and settings, `POST /admin/close-job`.
7. **Step 16:** help pages and terms. `NAV_ITEMS` already points at `public.help`; links appear once the route exists.
8. **Step 17:** full test pass and usability pass (docs/04 9.2).
9. **Step 18:** final README with the live link and demo logins (emails only), the backup note (Q-6), and a re-seed of production before the demo recording.
10. **Joel's own check:** sign in to the live site once as each demo role (Claude never types the demo password).

## Gotchas a new session will trip on

- **Shells:** use PowerShell for `lint_ui.py` and any `/route` argument; Git Bash turns `/login` into `C:/Program Files/Git/login`. A `cd` inside a Bash command can move the session's working directory: use absolute paths.
- **Python scripts from stdin:** `create_app()` calls `load_dotenv()`, which fails there. Write the script to a file, or pass the `.env` path.
- **Dev server:** the preview server runs with `--no-reload`, so restart it (`preview_stop`/`preview_start`) after Python or route changes. Templates reload on their own.
- **Login landing:** after login, each role lands on its first existing nav screen (customers `/auctions`, staff `/staff/vehicles`). The landing changes as routes are added (`NAV_ITEMS` in `app/templating.py`), and tests asserting the landing URL need updating.
- **Template-visible features** appear when routes exist (`has_endpoint`), e.g. the home "Create account" button and card links.
- **Test helpers:** `tests/conftest.py` has `seeded`, `as_customer`/`as_staff`/`as_manager`/`as_admin`, `sign_in_as`, `run_sql`, `fetch_one`/`fetch_all`. `fetch_all` returns a tuple; compare with `not rows`, not `== []`. Apostrophes from Python messages are HTML-escaped (`&#39;`); apostrophes written directly in templates are not.
- **Seed IDs:**
  - Employees: 1 admin, 2 manager, 3 and 4 staff.
  - Customers: 1 Casey, 2 Jordan, 3 Riley (kiosk), 4 Pat (inactive).
  - Auctions: A1 Active (Casey leads), A2 closes 10 min after seeding, A3 no bids, A4 Casey outbid, A5 Scheduled, A6/A7/A11 Sold, A8/A9 No Qualifying Bid, A10 Cancelled.
  - Seed times are relative to when it runs.
- **CSS:** after any template class change, run `scripts\build_css.ps1` and commit `app/static/css/app.css`. Railway doesn't build CSS.
- **Hallmark lint:** run sloplint only through `scripts/lint_ui.py`; raw Jinja templates give false failures. `puppeteer-core` isn't installed, so there is no screenshot tier: check layout in the browser pane. The two standing stamp entries are F7 (dismissed) and F1 (answered).
- **Closing:** `closing.close_locked_auction` must run inside a transaction that already holds the auction row lock. Call `after_close` (emails) only after the commit.
- **Production DB access:** build the URL from `.env` `DATABASE_URL` with the path swapped to `/used_car_auction`. The step 9 re-seed of production already happened (Dec 3, 04:40 UTC).
