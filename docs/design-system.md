# Used Car Auction System: Design System

One design system for every screen: customer, sales staff, sales manager and administrator.

Source: the ui-ux-pro-max skill (v2.15.0). It searched its design-system, color, typography and UX guideline data for "auction marketplace trust data dashboard" and "automotive dealership trust navy", with these settings:
- motion 2/10 (subtle)
- density 6/10 (standard)
- variance 2/10 (centered, minimal)

Each choice below says where it came from and why it fits a dealership auction app. The app needs to:
- look trustworthy
- be easy to read
- show a lot of data tables
- let people bid comfortably on a phone

## 1. Style: Minimalism & Swiss Style

| Item | Decision |
|---|---|
| Style | Minimalism & Swiss Style: clean, functional, high contrast, grid-based, sans-serif |
| Why | The tool's best match for "enterprise apps, dashboards, professional tools", with low accessibility risk. A dealership asking people to bid thousands of dollars needs to look calm and credible, not flashy. |
| Motion | Subtle only. Hover and focus transitions of 150–200 ms, and a short highlight when the high bid changes. No scroll reveals, parallax, page transitions or animation libraries. |
| Density | Standard. Customer pages have generous spacing; staff and manager tables are tighter. |
| Mode | Light mode only for the first release. The tokens are written so a dark theme could be added later. |
| Rejected | The tool's first result suggested a "Motion-Driven" style with Syncopate and Space Mono fonts. It was rejected: wide display fonts and heavy animation hurt readability and don't fit data tables. |

## 2. Color

The palette starts from the tool's **Automotive/Car Dealership** palette: navy slate with action red. One change: red is **not** the call-to-action color here. In an auction, red should mean "outbid" or "error". A red *Place bid* button would read as a warning. The call to action uses a trust blue instead, and green is kept for "you are winning" and "sold".

### 2.1 Tokens

| Token | Hex | Use |
|---|---|---|
| `--color-primary` | `#1E293B` | Top bar, headings, primary text links on light backgrounds |
| `--color-on-primary` | `#FFFFFF` | Text on primary |
| `--color-secondary` | `#334155` | Secondary buttons, table header text |
| `--color-on-secondary` | `#FFFFFF` | Text on secondary |
| `--color-accent` | `#2563EB` | Call to action: *Place bid*, *Search*, *Save* |
| `--color-on-accent` | `#FFFFFF` | Text on accent (5.2 : 1) |
| `--color-background` | `#F8FAFC` | Page background |
| `--color-foreground` | `#0F172A` | Body text |
| `--color-card` | `#FFFFFF` | Cards, panels, table body |
| `--color-card-foreground` | `#0F172A` | Text on cards |
| `--color-muted` | `#E9EDF1` | Zebra rows, disabled fields, table header fill |
| `--color-muted-foreground` | `#475569` | Helper text, captions, timestamps (7.5 : 1 on white) |
| `--color-border` | `#E2E8F0` | Card and input borders |
| `--color-success` | `#15803D` | Leading, Won, Sold, success alerts (5.0 : 1 on white) |
| `--color-warning` | `#B45309` | Ending in under 1 hour, Reserve Not Met, Second Chance, warnings (5.0 : 1 on white) |
| `--color-danger` | `#DC2626` | Outbid, errors, Cancel/Deactivate buttons (4.8 : 1 on white) |
| `--color-info` | `#2563EB` | Info alerts, Scheduled badge |
| `--color-ring` | `#2563EB` | Keyboard focus ring (2px, 2px offset) |

Every text/background pair used in the UI is checked at **4.5 : 1 or better**. Status is never shown by color alone: each badge has a text label, and the icons are decorative (`aria-hidden="true"`).

### 2.2 Status badges

| Status | Badge style |
|---|---|
| Auction **Scheduled** | info outline |
| Auction **Active** | accent solid |
| Auction **Closed** | secondary solid |
| Auction **Sold** | success solid |
| Auction **No Qualifying Bid** | warning outline |
| Auction **Cancelled** | muted, struck-through label |
| Bid **Leading** | success solid, "You're the high bidder" |
| Bid **Outbid** | danger solid, "You've been outbid" |
| Bid **Won** | success solid |
| Bid **Reserve Not Met** | warning outline |
| Bid **Declined** | muted |
| Bid **Second Chance** | warning solid |

## 3. Typography

| Item | Decision |
|---|---|
| Pairing | **Corporate Trust**: Lexend for headings, Source Sans 3 for body text and tables |
| Why | The tool describes it as "corporate, trustworthy, accessible, readable". Lexend was designed for readability. Source Sans 3 stays clear at small sizes in dense tables. |
| Google Fonts | `https://fonts.googleapis.com/css2?family=Lexend:wght@400;500;600;700&family=Source+Sans+3:wght@400;600;700&display=swap` |
| Base size | 16px body, line-height 1.5. Nothing smaller than 14px (table captions only). |
| Scale | 14 / 16 / 18 / 20 / 24 / 30 / 36px. Page title is 30px (24px on mobile), section heading 20px, card title 18px. |
| Numbers | Prices, bids, mileage and the countdown use `font-variant-numeric: tabular-nums`, so digits don't jump when they change. Money is always formatted `$12,500.00`. |
| Line length | Paragraphs are capped at about 70 characters (`max-w-prose`) on help and terms pages. |

## 4. Spacing, layout and breakpoints

- Spacing scale: 4, 8, 12, 16, 24, 32, 48px (Tailwind 1, 2, 3, 4, 6, 8, 12).
- Mobile first. Breakpoints are `sm` 640px, `md` 768px and `lg` 1024px. The page container is `max-w-6xl` with 16px side padding.
- Content must fit a 375px-wide screen with no horizontal page scroll.
- Corner radius: 8px for cards and inputs, 6px for buttons, full rounding for badges.
- Shadows: only `shadow-sm` on cards. Borders do most of the work.

## 5. Components

| Component | Rules |
|---|---|
| **Top navigation** | Navy bar with the dealership name on the left. Links depend on role. Below `md` it becomes a hamburger menu that opens a full-width panel. The current page is marked with `aria-current="page"` and an underline. |
| **Breadcrumbs** | On every page below the first level, e.g. *Auctions › 2019 Honda Accord*. |
| **Buttons** | Primary (accent), secondary (outline), danger (red). At least 44px tall with 8px between buttons. While submitting, the button is disabled and reads "Placing bid…" to prevent double submits. |
| **Form fields** | A visible `<label>` always (never placeholder-only). Helper text sits under the label. Errors appear **under the field** in red with an icon, linked with `aria-describedby`. A form with errors also shows an error summary at the top that links to each field. Required fields are marked "(required)". |
| **Alerts / flash messages** | Success, info, warning and error, each with an icon and text. Errors stay until dismissed (`role="alert"`); success messages may fade after 6 seconds. |
| **Auction card** | Photo (16:9, `aspect-ratio` reserved, placeholder car SVG when PhotoURL is empty), year/make/model, mileage, condition badge, current bid or starting price, and the time left. The whole card is one link. |
| **Bid panel** | Current high bid (large), minimum next bid, countdown, the viewer's standing badge, the amount input and the *Place bid* button. Below `md` it sticks to the bottom of the screen. The input uses `inputmode="decimal"` and starts filled with the minimum next bid. |
| **Countdown** | `role="timer"`, format `2d 04:13:09`. Turns the warning color under 1 hour and shows "Bidding closed" at zero. It uses the server time sent in each poll response, so a wrong phone clock can't change it. |
| **Live updates** | The high bid and standing refresh every 5 seconds by polling. Each value has a fixed-width slot so the layout doesn't shift. Screen readers hear one `role="status"` message when the high bid changes, e.g. "New high bid $12,600.00". They don't hear each tick. |
| **Data tables** | Wrapped in `overflow-x-auto`, sticky header, zebra rows, money and numbers right-aligned, a `<caption>` that names the report and its filters. Below `sm`, staff tables with many columns collapse into stacked cards with labels. Every table has an empty-state row ("No auctions match these filters."). |
| **Empty states** | A short sentence and one next action, e.g. "You haven't bid yet. Browse active auctions". |
| **Help** | A "?" link next to tricky fields (minimum bid, reserve, increment) opens the matching section of /help. |
| **Icons** | Heroicons (outline, 24px) as inline SVG. No emoji as icons. |

## 6. Accessibility and quality checklist

Every page is checked against this before it's called done (the skill's pre-delivery checklist plus the UX guidelines it returned):

- [ ] Text contrast 4.5 : 1 or better; focus ring visible on every interactive element.
- [ ] Every input has a visible label; errors appear next to the field and stay until fixed.
- [ ] Touch targets are at least 44 × 44px.
- [ ] Works at 375px, 768px, 1024px and 1440px with no horizontal page scroll.
- [ ] `<meta name="viewport" content="width=device-width, initial-scale=1">`; zoom is never disabled.
- [ ] Images have alt text ("2019 Honda Accord, front view"); decorative icons are `aria-hidden`.
- [ ] Space is reserved for photos and live values (no layout shift).
- [ ] `prefers-reduced-motion` turns off the bid-change highlight.
- [ ] Status shown with text plus color, never color alone.
- [ ] Keyboard only: tab through the nav, the filters, the bid form and the tables in a sensible order.
- [ ] No emoji used as icons; clickable elements show `cursor-pointer`.

## 7. How the design meets the Milestone 3 rubric

| Rubric guideline | How this design system meets it |
|---|---|
| Meaningful titles | Every page has a `<title>` and an H1 naming the task: "Place a Bid", "Aging Inventory Report". Report captions repeat the filters used. |
| Relevant and clear information | Customer pages show only what's needed to decide and bid. Staff and manager pages add detail tables. |
| Balanced layout | 12-column grid on desktop (photo and details on the left, bid panel on the right) and one column on phones. |
| Easy to navigate | Role-based nav, breadcrumbs, and a clear Back link on every form. |
| Effective highlighting | Color plus text badges for status, bold for the current high bid, and warning color for "ending soon". Used sparingly so it still stands out. |
| Text display | Mixed case, left-aligned, at most about 70 characters per line, no all-caps paragraphs, 16px minimum body text. |
| Table and list display | Column headings, right-aligned numbers, money with `$` and 2 decimals, dates as `Dec 2, 2026 3:15 PM ET`, zebra rows, sorted by the most useful column. |
| Structured and controlled input | Dropdowns for fixed values (condition, role, report type), number inputs for money, date/time pickers in ET, and a checkbox for the bidder terms. |
| Feedback | Inline errors, flash alerts, button busy state, the live status line, and empty states. |
| Help | The /help pages, "?" links next to fields, and the bidder terms page. |

## 8. Implementation notes (for the build)

- The tokens live as CSS variables on `:root` in `app/static/src/input.css` and are mapped in `tailwind.config.js` (for example `colors: { primary: 'var(--color-primary)', accent: 'var(--color-accent)' }`).
- Font families are set in Tailwind as `fontFamily: { heading: ['Lexend', ...], sans: ['"Source Sans 3"', ...] }`.
- Shared Jinja macros in `app/templates/partials/` handle buttons, fields, badges, alerts, tables and the bid panel, so every screen uses the same pieces.
