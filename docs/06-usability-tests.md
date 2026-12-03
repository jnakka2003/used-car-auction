# Usability testing (build step 17)

Part A is a blank template for testing with real people (docs/04 section 9.2). Fill it in after each session. Part B records the developer's own screen checks; it is not user testing.

---

## Part A: User testing template

### Session details

| Field | Entry |
|---|---|
| Tester (initials or ID) | |
| Role tested (Customer / Sales Staff / Sales Manager / Administrator) | |
| Date and time | |
| Device and screen (phone, laptop; browser) | |
| Site used (live URL or local) | |
| Facilitator | |

### Tasks

Read each task to the tester without extra hints. Record whether they finished, how long it took, and what went wrong.

| # | Role | Task | Completed? (Yes / With help / No) | Time (mm:ss) | Errors or hesitations | Notes |
|---|---|---|---|---|---|---|
| 1 | Customer | Create a bidder account | | | | |
| 2 | Customer | Find a Toyota under $25,000 and open it | | | | |
| 3 | Customer | Place a bid at the minimum next bid | | | | |
| 4 | Customer | Place a bid that is too low, then correct it | | | | |
| 5 | Customer | Find out whether you are still the high bidder on every auction you bid on | | | | |
| 6 | Customer | Find out what happens if you win and how long you have to buy | | | | |
| 7 | Sales Staff | Add a vehicle to inventory | | | | |
| 8 | Sales Staff | List an approved vehicle for auction | | | | |
| 9 | Sales Staff | Enter a walk-in bid for a customer who is in the showroom | | | | |
| 10 | Sales Staff | Find the winner's phone number for an auction that closed | | | | |
| 11 | Sales Manager | Approve a vehicle for auction with a reserve price | | | | |
| 12 | Sales Manager | Offer a car to the next bidder when the winner backs out, then confirm the sale | | | | |
| 13 | Sales Manager | Find this quarter's sell-through rate and print the report | | | | |
| 14 | Administrator | Create a staff account, then deactivate it | | | | |
| 15 | Administrator | Change the default bid increment | | | | |

### Form and report ratings (Figure 8-4)

After the tasks, the tester rates each form and report they used on three perceptions, each on a 1 to 7 scale where **lower is better**:

| Perception | 1 | 7 |
|---|---|---|
| Consistency | Consistent | Inconsistent |
| Sufficiency | Sufficient | Insufficient |
| Accuracy | Accurate | Inaccurate |

Copy this table once per tester. Leave a row blank if the tester did not use that screen.

**Tester:** ______

| Form or report | Consistency (1 to 7) | Sufficiency (1 to 7) | Accuracy (1 to 7) | Notes |
|---|---|---|---|---|
| Registration (`/register`) | | | | |
| Customer login (`/login`) | | | | |
| Staff login (`/staff/login`) | | | | |
| Auction search (`/auctions`) | | | | |
| Bid form (auction page) | | | | |
| My bids (`/account/bids`) | | | | |
| Customer lookup (`/staff/customers`) | | | | |
| Walk-in bid | | | | |
| Vehicle form | | | | |
| Eligibility approval | | | | |
| Auction listing (new and edit) | | | | |
| Cancel listing | | | | |
| Bid history | | | | |
| Closing summary | | | | |
| Second chance decision | | | | |
| Employee account | | | | |
| System settings | | | | |
| Report 6.1 Active auctions | | | | |
| Report 6.2 Completed auctions | | | | |
| Report 6.3 Auction performance | | | | |
| Report 6.4 Aging inventory | | | | |

### Average of N users (fill in after all sessions)

For each form or report, average each perception over the testers who rated it, as in Figure 8-4's "average of N users" row. Lower is better.

**N =** ______ users

| Form or report | Users who rated it | Average consistency | Average sufficiency | Average accuracy |
|---|---|---|---|---|
| Registration (`/register`) | | | | |
| Customer login (`/login`) | | | | |
| Staff login (`/staff/login`) | | | | |
| Auction search (`/auctions`) | | | | |
| Bid form (auction page) | | | | |
| My bids (`/account/bids`) | | | | |
| Customer lookup (`/staff/customers`) | | | | |
| Walk-in bid | | | | |
| Vehicle form | | | | |
| Eligibility approval | | | | |
| Auction listing (new and edit) | | | | |
| Cancel listing | | | | |
| Bid history | | | | |
| Closing summary | | | | |
| Second chance decision | | | | |
| Employee account | | | | |
| System settings | | | | |
| Report 6.1 Active auctions | | | | |
| Report 6.2 Completed auctions | | | | |
| Report 6.3 Auction performance | | | | |
| Report 6.4 Aging inventory | | | | |

### Extra: satisfaction statements (after the ratings)

An extra measure beyond Figure 8-4. Ask the tester to circle one number for each statement. Note that this scale runs the other way: **higher is better** (7 = strongly agree).

| # | Statement | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Notes |
|---|---|---|---|---|---|---|---|---|---|
| | Anchors | Strongly disagree | | | Neutral | | | Strongly agree | |
| R1 | The system was easy to use. | | | | | | | | |
| R2 | I could find what I needed without help. | | | | | | | | |
| R3 | Error messages told me what was wrong and how to fix it. | | | | | | | | |
| R4 | The screens were easy to read. | | | | | | | | |
| R5 | I always knew where I was in the system. | | | | | | | | |
| R6 | It was clear whether my bid was accepted. (Customers) | | | | | | | | |
| R7 | The live updates (high bid, time left) were easy to follow. (Customers) | | | | | | | | |
| R8 | The system worked well on my phone. | | | | | | | | |
| R9 | The help pages answered my questions. | | | | | | | | |
| R10 | Overall, I was satisfied with the system. | | | | | | | | |

### Open questions

| Question | Answer |
|---|---|
| What was the hardest part? | |
| What would you change first? | |
| Anything confusing about the wording? | |

### Task and satisfaction summary (fill in after all sessions)

| Task or statement | Testers | Completion rate | Average time | Average rating (1 to 7) | Main problem | Fix made |
|---|---|---|---|---|---|---|
| | | | | | | |

---

## Part B: Developer checks (not user testing)

Run by Claude during the build in the app's browser pane, on the development database, Dec 3, 2026. These are technical checks of the screens, not results from real users.

**What was checked, for every screen added in steps 11 to 16:**
- Hallmark lint (`scripts/lint_ui.py`): 0 FAIL, 0 WARN on every rendered screen.
- Browser at 375px and 1280px: no horizontal scroll, layout and states (empty, error, full) seen.
- ui-ux-pro-max guideline review: full review for the bid panel (step 11) and the reports (step 14); quick pass for the rest.
- Accessibility basics from the design system: visible labels, errors under fields with an error summary, 44px targets, colour never the only signal, one polite status line for live changes, reduced motion honoured.

**Problems the developer checks found, and the fixes:**

| Screen | Problem | Fix |
|---|---|---|
| Auction page bid panel | Live status line could be read in pieces by screen readers | Added `aria-atomic="true"` |
| My bids, at 375px | The stacked table ran off the right edge | Stacked table cells now shrink and wrap |
| Second chance, at 375px | The "offer to next bidder" button ran off the screen | The button text wraps |
| Closing summary | After a second chance ran out of bidders, it said "No bid met the reserve" | Now says the winner didn't complete the purchase and no eligible bidder was left |
| Test suite | Tests sent real emails through Resend | Tests force the memory backend and block the Resend API; a guard test fails otherwise |

**Behaviour verified in the browser (development database):**
- A bid placed from another session appeared on the auction page within 5 seconds, with the outbid badge, red edge, new minimum and announcement.
- A walk-in bid for the inactive customer showed rule R1's message.
- The second chance offer moved the car to the next eligible bidder.

**Still to check on the live site:** a bid round trip under 2 seconds (T-44) and a two-browser live update, each signed in with the demo password.
