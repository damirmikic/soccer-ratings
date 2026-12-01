# ratings1x2 — Design System

## Product context
ratings1x2 (ratings1x2.com) is a soccer analytics dashboard for bettors and analysts. It turns soccer-rating.com team ratings (separate home and away ratings) into fair match odds.

Users (jobs to be done):
- Pick a league and see which teams are strongest at home vs away.
- Pick a matchup and get fair prices: 1X2, Draw No Bet, Double Chance, Over/Under 2.5, BTTS, Asian Handicap −0.5/−1/−1.5, with an optional bookmaker margin.
- Build a whole round of fixtures (Multi Match tab) and export the odds to CSV.
- Check whether the model is any good (Backtest tab: Brier / log-loss / RPS vs the market, calibration, value bets, ROI).
- See weekly rating movers and model accuracy (/insights).

Key pages:
1. League dashboard `/{country}/{league}`: breadcrumbs, H1, KPI tiles, Continent/Country/League selectors, league stat strip (Matches, Avg goals, Avg home, Avg away, Home win %, Draw %, Away win %), tabs (Single Match | Multi Match | Backtest), Home Ratings and Away Ratings tables side by side (rank, team, rating; sortable; filter box).
2. Matchup view: the same page with the comparison panel filled in (probabilities, fair odds, margin odds per market, form guide W/D/L strips, head-to-head list).
3. Insights, Admin (internal tools).

Data density matters more than decoration: numbers, tables and odds are the product. Users scan prices quickly.

## Brand
- Name: **ratings1x2** (lowercase wordmark). Tagline: "Soccer match ratings".
- Logo: three rounded vertical bars of different heights. Red = 1 (home), slate = X (draw), sky = 2 (away). This 1 / X / 2 color coding is the core brand idea and should carry through the data UI (home values red-tinted, draw slate, away sky).

## Color tokens (current)
- Background: #eef2f6 (gradient #f7f9fc → #eef2f6 → #e9eef4), --bg-2 #dde5ee
- Surfaces: white panels rgba(255,255,255,.96); subtle panel #f7fafc; tint rgba(12,25,42,.04)
- Lines: rgba(16,24,40,.08); strong rgba(16,24,40,.14)
- Text: ink #111827; muted #667085
- Accent 1 / home: red #e11d2e (gradient #ef233c → #d90429)
- Draw / X: slate #94a3b8 → #475569
- Accent 2 / away / links: sky #0ea5e9 (gradient #0ea5e9 → #0284c7); deep blue #1d4ed8
- Positive/negative: green for value/better than market, red for worse
- Dark callout card: navy #0f172a

## Typography
- Display / headings: **Barlow** 600–700 (tight leading, slightly condensed feel).
- Body / UI / numbers: **Inter** 400–700; tabular numbers for odds and ratings.
- Labels: 11px uppercase, letter-spacing 0.12–0.18em, muted color.
- Base UI size 14px; H1 ~32px.

## Shape, spacing, depth
- Radius: page shell 22px; cards/panels 14–18px; inputs/selects 10–12px; tabs and chips pill-shaped.
- Shadow: 0 18px 50px rgba(15,23,42,.08) on the page shell; panels mostly flat with 1px lines.
- Spacing: 8px base grid; shell padding 28px; max content width 1320px.

## Components
- Labelled select (uppercase label above a 48px tall rounded select).
- KPI / stat tile (label + big number).
- Pill tab bar; active tab = red gradient fill with white text.
- Data table: compact rows, rank column muted, team name medium weight, rating right-aligned bold tabular; sortable headers; highlighted rows for the selected teams.
- Odds block: market title, three (or two) selections each with probability %, fair odds and margin odds.
- Form guide: W/D/L squares (green/slate/red).
- Footer: three columns (Top leagues, Continents, About) + copyright line.

## Motion
Minimal: HTMX swaps fade in (150–200ms); hover states on rows and buttons; loading spinner on swaps. No decorative animation.

## Constraints
- Server-rendered Jinja + HTMX + one vanilla CSS file; no framework. Designs must be implementable as plain HTML/CSS.
- Must work on phones (single column, tables scroll horizontally).
- Keep Barlow + Inter and the 1/X/2 red/slate/sky palette.
