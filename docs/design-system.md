# Used Car Auction System: Design System

One design system for every screen: customer, sales staff, sales manager and administrator.

**Theme: Vantage**, from the Hallmark design skill (v2.0.0), applied on Dec 2, 2026 as a *restyle*: the layouts built so far stayed, and the colors, type, surfaces and controls changed. It replaces the earlier ui-ux-pro-max system (navy slate, blue call to action, Lexend and Source Sans 3).

What carried over unchanged from the first version, because they are project rules rather than style:

- Text contrast of **4.5 : 1 or better** everywhere; field edges, icons and focus rings 3 : 1 or better.
- A **visible focus ring** on every interactive element, appearing instantly.
- Buttons and other touch targets **at least 44px**.
- **Color is never the only signal**: every status badge carries its status as text.
- The **meaning of the status colors**: green = Leading, Won, Sold; amber = ending soon (under 1 hour), Reserve Not Met; red = Outbid, errors. Since Dec 2, 2026, red also marks a countdown **under 5 minutes** (Joel's decision).

## 1. Style: Vantage, restrained

| Item | Decision |
|---|---|
| Theme | Hallmark **Vantage**, steel colorway: a blue-black ground, pale steel ink, Geologica with sharpened corners, hairline frames that mark only their corners, flat depth with no shadows, and one lime signal |
| Scope | Applied as an *app screen* system: the theme lends its palette, faces, radius and surfaces, never its layout. The theme's point-cloud hero is not used: it is composition (which a restyle keeps), and the theme itself forbids it behind text or forms |
| Why it fits | The app is mostly figures: prices, bids, mileage, time left, counts. Vantage's voice is "measured and exact": figures in tabular numerals with their unit a step smaller, and a single signal color for what is live. A dark, quiet ground also keeps long staff sessions with tables easy on the eyes |
| What lime means | Lime marks only the **primary action** (Place bid, Browse live auctions, Save), **keyboard focus**, and **live** auctions (the Active badge, the "open for bidding" status). It is never a heading color and never a fill larger than a pill |
| Motion | State only: 120ms color and border transitions and a 1px press on buttons. Four planned moments are listed in docs/04 section 7.5: the price flash on a new high bid, the outbid state change, the countdown colors, and one homepage hero entrance (step 7a). Only `transform` and `opacity` animate. Under `prefers-reduced-motion` each change appears at once, with colors and text still changing. No scroll animation, and nothing is hidden until a script runs |
| Mode | Dark on screen. **Printed pages switch to a light palette** automatically (tokens.css `@media print`), so reports and closing summaries print on white |

## 2. Color

### 2.1 Tokens

All colors are OKLCH tokens in `app/static/src/tokens.css`. No color is written anywhere else: Tailwind's palette, Preflight defaults and the SVG assets all point at these values.

| Token | OKLCH | ≈ Hex | Use |
|---|---|---|---|
| `--color-paper` | 13.5% 0.012 235 | `#04090c` | Page background, header, footer, table heads |
| `--color-paper-2` | 17% 0.014 235 | `#091015` | Cards, input wells |
| `--color-paper-3` | 21% 0.016 235 | `#111a1f` | Hover surface, neutral badges, photo placeholder |
| `--color-ink` | 95% 0.006 230 | `#ebeff2` | Headings, data, labels, links |
| `--color-ink-2` | 82% 0.012 230 | `#bdc6ca` | Body text |
| `--color-muted` | 66% 0.016 230 | `#89949a` | Helper text, captions, units, table heads; **input edges** (`--color-field`) |
| `--color-rule` / `--color-rule-2` | 27% / 34% 0.014–0.016 235 | `#20282c` / `#30393f` | Hairlines and dividers (decorative only, never a field edge) |
| `--color-accent` | 89% 0.19 126 | `#bcf053` | **Lime:** primary action, focus ring, live |
| `--color-accent-ink` | 19% 0.04 126 | `#0f1703` | Text on lime |
| `--color-success` | 76% 0.13 150 | `#6fc884` | **Green:** Leading, Won, Sold, success alerts |
| `--color-warning` | 80% 0.13 75 | `#eeb154` | **Amber:** ending in under an hour, Reserve Not Met, No Qualifying Bid, Second Chance, warnings |
| `--color-error` | 72% 0.15 27 | `#f47c70` | **Red:** Outbid, errors, destructive actions, countdown under 5 minutes |
| `--color-info` | 80% 0.07 235 | `#92c6e5` | **Steel blue:** Scheduled, info alerts |
| `--color-on-status` | 17% 0.014 235 | `#091015` | Text on a solid green, amber or red badge |
| `--color-*-soft` | 10% of the status color over paper-2 | | Alert backgrounds |

Lime (hue 126) and green (hue 150) are deliberately apart in both hue and lightness, and they never carry meaning on color alone: lime appears as the call-to-action pill and as an *outlined* "Active" badge, green as a *solid* badge reading "Leading", "Won" or "Sold".

### 2.2 Status badges

| Status | Badge style |
|---|---|
| Auction **Scheduled** | steel-blue outline |
| Auction **Active** | lime outline (live) |
| Auction **Closed** | neutral (paper-3, ink text) |
| Auction **Sold** | solid green |
| Auction **No Qualifying Bid** | amber outline |
| Auction **Cancelled** | muted, struck-through label |
| Bid **Leading** | solid green, "You're the high bidder" |
| Bid **Outbid** | solid red, "You've been outbid" |
| Bid **Won** | solid green |
| Bid **Reserve Not Met** | amber outline |
| Bid **Declined** | muted |
| Bid **Second Chance** | solid amber |
| Card overlay **Ending soon** (under 1 hour) | solid amber |

### 2.3 Contrast (computed from the OKLCH values, WCAG 2 ratio)

| Pair | Ratio | Needs |
|---|---|---|
| ink on paper / paper-2 | 17.3 / 16.5 : 1 | 4.5 |
| ink-2 (body) on paper / paper-2 | 11.5 / 11.0 : 1 | 4.5 |
| muted on paper / paper-2 / paper-3 | 6.5 / 6.2 / 5.7 : 1 | 4.5 |
| accent-ink on lime (primary button) | 13.8 : 1 | 4.5 |
| lime on paper (Active badge, focus ring) | 15.0 : 1 | 4.5 / 3 |
| green / amber / red / steel blue on paper | 9.8 / 10.5 / 7.6 / 10.9 : 1 | 4.5 |
| on-status text on green / amber / red | 9.4 / 10.1 / 7.2 : 1 | 4.5 |
| input edge (muted) on paper-2 | 6.2 : 1 | 3 |

The theme's own hairline (`--color-rule-2`, 1.7 : 1) is too faint to outline a field, so inputs and secondary buttons use `--color-muted` for their edge instead.

## 3. Typography

| Item | Decision |
|---|---|
| Face | **Geologica**, one family for everything (Google Fonts, variable: `wght 200–500`, `SHRP 0–100`) |
| Headings | Weight 300 with `"SHRP" 100` (the sharpened corners), tracking −0.035em, line height 1.0–1.05, sentence case, `text-wrap: balance`, `overflow-wrap: break-word`. Small titles (`h3`) at weight 400 |
| Body | Weight 300 at 17px (`--text-body`), line height 1.6, in `--color-ink-2` |
| Labels, data, controls, table cells | Weight 400, so form labels, buttons and numbers stay crisp on the dark ground |
| Figures | Tabular numerals (`.num`); the unit a step smaller in muted (`.u`): `48,200 mi`. Money always `$12,500.00` |
| Labels | Sentence case, never uppercase or letter-spaced, never monospace |
| Sizes | Headings 28–34px (`h1`), 22px (`h2`), 18px (`h3`); the homepage hero head 32–48px; body 17px; helper and table-head text 14px. Nothing under 14px |

## 4. Spacing, layout and breakpoints

- Spacing tokens `--space-3xs` (2px) to `--space-4xl` (144px). Tailwind's matching steps (`p-1`, `p-2`, `p-3`, `p-4`, `p-6`, `p-10`, `p-16`, `p-24`) resolve to these tokens.
- Mobile first; breakpoints `sm` 640px, `md` 768px, `lg` 1024px. Page container 72rem with 16px side padding.
- Nothing scrolls sideways from 320px up: `overflow-x: clip` on `html` and `body`; wide tables scroll inside their own wrapper, or restack below 640px.
- Radius: 4px for cards, inputs and photos (`--radius-card`); pills for buttons, badges and nav links.
- No shadows. Depth comes from the three paper steps and hairlines.

## 5. Components

| Component | Rules |
|---|---|
| **Top navigation** | Paper bar with a hairline under it. Links in ink-2 at weight 400; hover is a paper-3 pill; the current page is ink with a 2px lime underline (`aria-current="page"`). Under 768px it becomes a "Menu" disclosure (`<details>`, works without JavaScript) |
| **Buttons** | Pills, at least 44px tall, weight 400. *Primary*: lime with accent-ink text (one per screen). *Secondary*: transparent with a muted edge. *Danger*: transparent with a red edge and red text. *Link*: underlined ink. All eight states: rest, hover, focus-visible (lime outline), active (1px press), disabled (55% opacity, `cursor: not-allowed` and the native attribute), plus busy text ("Placing bid…") on submit |
| **Form fields** | Paper-2 wells, constant 1px muted edge, 4px radius, 44px tall, lime caret. Focus is a 2px lime **outline**, never a border change. Errors: red edge, red message under the field with an icon (`aria-describedby`), and an error summary at the top that links to each field. Labels always visible; "(optional)" in muted |
| **Alerts / flash messages** | A soft tint of the status color with a 1px status-color edge, an icon and ink text. Errors use `role="alert"` and stay until dismissed; the dismiss button is a 44px icon button |
| **Corner ticks** (`.ticks`) | Vantage's frame: hairline corners only, around a measured thing. Used for the homepage's live counts, the "Ending next" spotlight, the closing call to action and the style guide's form |
| **Cards** | Paper-2 with a 1px rule edge, 4px radius, no shadow. A linked card's only hover signal is its edge brightening. Never a card inside a card |
| **Facts row** (`.meta-row`) | Short facts such as mileage, condition and color, divided by hairlines, never by middle dots. The divider before the first item of each line is hidden |
| **Data tables** | Horizontal rules only, no outer box or fill, no zebra stripes. Sentence-case heads at 14px in muted that never wrap; numbers right-aligned in tabular figures; dates on one line. Below 640px, a `.table-stack` table becomes labeled rows |
| **Bid panel** (built in steps 8 and 11) | Current high bid as a statement figure, minimum next bid, countdown, the viewer's standing badge, the amount input (`inputmode="decimal"`) and the lime *Place bid* button. Sticks to the bottom of the screen on phones. On a new high bid the figure flashes once (a lime tint fading out). When the viewer is outbid, the badge turns red, the panel edge turns red, the field refills with the new minimum, and one status message is announced |
| **Countdown** | Tabular figures, `2d 4h` / `3h 12m` / `42m 05s`. Steel above one hour, **amber under one hour, red under five minutes**, then "Bidding closed". It runs on the server clock, so a wrong device clock can't change it. The time is always text, so color is never the only signal |
| **Photos** | 16:9 with the space reserved, 4px radius. When `PhotoURL` is empty, a placeholder drawn in the theme's colors with alt text "photo not available yet" |
| **Icons** | Heroicons (outline, 24px) as inline SVG, `aria-hidden`. No emoji |

## 6. Accessibility and quality checklist

Checked on every screen before it is called done:

- [ ] Text contrast 4.5 : 1 or better (section 2.3); field edges, icons and focus rings 3 : 1 or better.
- [ ] A lime focus outline on every interactive element, appearing instantly.
- [ ] Touch targets at least 44 × 44px; inputs match the height of the button beside them.
- [ ] Every input has a visible label; errors appear next to the field and stay until fixed.
- [ ] Status shown with text plus color, never color alone.
- [ ] Works at 375px, 768px, 1280px and 1440px with no horizontal page scroll.
- [ ] `lang`, a page title in its own words and a meta description; heading levels step one at a time.
- [ ] Images have `width`, `height` and alt text; decorative icons are `aria-hidden`.
- [ ] `prefers-reduced-motion` turns off transitions.
- [ ] Checked against ui-ux-pro-max's UX guidelines for the screen's concerns; High-severity findings fixed.
- [ ] Hallmark lint (`python scripts/lint_ui.py <routes>`, section 8) reports 0 FAIL and 0 REFLEX, with any WARN answered or dismissed in the stylesheet stamp.

## 7. How the design meets the Milestone 3 rubric

| Rubric guideline | How this design system meets it |
|---|---|
| Meaningful titles | Every page has a `<title>` and an `h1` naming the task ("Place a Bid", "Aging Inventory Report"); report captions repeat the filters used |
| Relevant and clear information | Customer pages show what is needed to decide and bid; staff and manager pages add detail tables |
| Balanced layout | Two columns on desktop (details beside the bid panel or spotlight), one on phones |
| Easy to navigate | Role-based navigation, breadcrumbs, and a clear back link on every form |
| Effective highlighting | One signal color (lime) for the action and what is live; status colors with text labels; amber for "ending soon". Used sparingly so it still stands out |
| Text display | Sentence case, left-aligned, at most about 65 characters per line, never all caps, body at 17px |
| Table and list display | Column heads, right-aligned tabular numbers, money with `$` and two decimals, dates as `Dec 2, 2026 3:15 PM ET`, horizontal rules, sorted by the most useful column |
| Structured and controlled input | Dropdowns for fixed values, number inputs for money, date and time pickers in ET, a checkbox for the bidder terms |
| Feedback | Inline errors, flash alerts, button busy states, the live status line, and empty states |
| Help | The `/help` pages, "?" help links next to fields, and the bidder terms page |

## 8. Implementation notes

- **Files.** `app/static/src/tokens.css` holds the tokens (Vantage plus the project's status roles). `base.css` holds the base rules Hallmark requires: overflow clip, focus ring, selection, scrollbar and reduced motion. `input.css` holds the components, and its first lines are the Hallmark stamp. All three build into `app/static/css/app.css` with `.\scripts\build_css.ps1`.
- **Tailwind.** `tailwind.config.js` maps every color utility to a token (`bg-paper`, `text-ink`, `text-muted`, `border-rule`, `bg-accent`, `text-danger`, and so on). Its Preflight border and placeholder colors and the matching spacing steps also resolve to tokens, and the unused ring utilities are switched off so no stock blue is built.
- **Templates.** Shared Jinja macros in `app/templates/partials/ui.html` render buttons, fields, badges, alerts, breadcrumbs and empty states, so every screen uses the same pieces. `/dev/styleguide` (development only) shows them all.
- **Lint.** Hallmark's `sloplint` runs on the server-rendered pages with the built and source CSS beside them. Linting the raw Jinja templates on their own reports false failures, because the linter cannot follow `{{ url_for(...) }}` to the stylesheet. Last run (Dec 2, 2026): **0 FAIL, 0 REFLEX, 0 WARN**, with 3 ANSWERED (F1, straight apostrophes in test-pinned messages) and 1 DISMISSED (F7, the badge variants). Its screenshot tier needs `puppeteer-core`, which is not installed, so layout was checked by hand in the browser at 375px, 679px and 1280px.
