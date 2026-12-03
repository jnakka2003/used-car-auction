# Handoff: where the build stands (Dec 3, 2026, after step 18)

- **Live site:** https://used-car-auction-production.up.railway.app (health: `/healthz`)
- **Repo:** https://github.com/jnakka2003/used-car-auction (public, `main`)
- **Tests:** 281 passing, about 9 minutes (remote MySQL). Tests always use the memory email backend.
- **Next:** every build step (0 to 18) is done. What's left is Joel's own checks (below).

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
| 11 | `7b0fd0a` | Status API, `auction.js` polling and countdown, live outbid change, My bids |
| — | `5b03018` | Tests can never send real email (memory backend forced, Resend blocked, guard test); local `.env` uses `console` |
| 12 | `0d87184` | Staff dashboard, customer lookup, walk-in bids, bid history, closing summary page |
| 13 | `fa13322` | Second chance offers and confirm sale |
| 14 | `2e26de7` | Reports 6.1 to 6.4 with print view |
| 15 | `9f6628f` | Staff accounts, settings, "close expired auctions now" |
| 16 | `409b045` | Help pages, bidder terms, help link on every form |
| 17 | `560a92e` | Usability template (Figure 8-4) and developer checks in docs/06 |
| 18 | see `git log` | README, `flask backup-db`, `scripts/reseed_production.ps1`, production re-seed |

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

## What's left (Joel)

1. **Sign in to the live site** once as each demo role with the demo password (Claude never types it).
2. **Live checks that need a signed-in browser:** a bid in one browser shows in another within 5 s (step 11); a walk-in bid for the kiosk customer and R1 for the inactive one (step 12); the second chance flow on A6 (step 13); each report and its print preview (step 14); change DefaultBidIncrement and create/deactivate a staff account (step 15); T-44 bid round trip under 2 s.
3. **Usability testing with real people:** fill in Part A of docs/06-usability-tests.md.
4. **Before recording the demo:** run `.\scripts\reseed_production.ps1` (backs up first; A2 then closes 10 minutes later).
5. **Railway backups:** turn on volume backups for the MySQL service if the plan offers them; otherwise schedule `flask backup-db` (README, Backups).
6. **Milestone 3 report notes:** D-1 (PhotoURL), D-3 (public repo), Q-4 (customer deactivation outside the app), the active-auctions report lists every Scheduled and Active auction (no date range, since they haven't closed).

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
