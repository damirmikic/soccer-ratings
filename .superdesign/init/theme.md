# Theme

## Part 1 — Token summary

Vanilla CSS custom properties in `soccer_ratings/static/style.css` (`:root`; no dark mode defined).

Colors:
- `--bg` #eef2f6, `--bg-2` #dde5ee (page background gradient #f7f9fc → #eef2f6 → #e9eef4, faint 96px grid overlay)
- `--panel` rgba(255,255,255,.96), `--panel-2` rgba(247,250,252,.98), `--panel-3` rgba(12,25,42,.04)
- `--line` rgba(16,24,40,.08), `--line-strong` rgba(16,24,40,.14)
- `--ink` #111827 (text), `--muted` #667085
- `--accent` #e11d2e (red — brand "1"/home, active tab gradient red), `--accent-2` #0ea5e9 (sky — links, "2"/away), `--accent-3` #1d4ed8
- Brand logo bars: red (#ef233c→#d90429) / slate (#94a3b8→#475569) / sky (#0ea5e9→#0284c7) = 1 / X / 2
- Dark "Quick view" card: near-black navy #0f172a-ish

Type: Inter 400–700 body (14px base on most UI), Barlow 500–700 display/headings (H1 ~32px bold, tight leading). Labels: 11px uppercase, letter-spacing .12–.18em, muted.
Radius: shell 22px, cards/panels ~14–18px, inputs ~10–12px, tab buttons pill.
Shadow: `--shadow` 0 18px 50px rgba(15,23,42,.08).
Layout: `.shell` max 1320px, 28px padding; hero grid 1.6fr/.4fr; controls 3-col; league stats 7-col; rating tables 2-col.
Breakpoints: media queries around 1100px / 900px / 640px collapse grids to fewer columns.

## Part 2 — Raw source

### `soccer_ratings/static/style.css`

```css
:root {
  --bg: #eef2f6;
  --bg-2: #dde5ee;
  --panel: rgba(255, 255, 255, 0.96);
  --panel-2: rgba(247, 250, 252, 0.98);
  --panel-3: rgba(12, 25, 42, 0.04);
  --line: rgba(16, 24, 40, 0.08);
  --line-strong: rgba(16, 24, 40, 0.14);
  --ink: #111827;
  --muted: #667085;
  --accent: #e11d2e;
  --accent-2: #0ea5e9;
  --accent-3: #1d4ed8;
  --shadow: 0 18px 50px rgba(15, 23, 42, 0.08);
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: "Inter", sans-serif;
  color: var(--ink);
  background:
    linear-gradient(180deg, #f7f9fc 0%, var(--bg) 55%, #e9eef4 100%);
  min-height: 100vh;
  position: relative;
  overflow-x: hidden;
}

body::before {
  content: "";
  position: fixed;
  inset: 0;
  background:
    linear-gradient(rgba(17, 24, 39, 0.018) 1px, transparent 1px),
    linear-gradient(90deg, rgba(17, 24, 39, 0.018) 1px, transparent 1px);
  background-size: 96px 96px;
  mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.16), transparent 85%);
  pointer-events: none;
}

.shell {
  position: relative;
  width: min(1320px, calc(100% - 32px));
  margin: 28px auto;
  padding: 28px;
  border: 1px solid var(--line);
  border-radius: 22px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.96), rgba(248, 250, 252, 0.98));
  box-shadow: var(--shadow);
  overflow: hidden;
}

.shell::before {
  content: "";
  position: absolute;
  inset: 0;
  background:
    linear-gradient(90deg, rgba(225, 29, 46, 0.04), transparent 22%, transparent 78%, rgba(14, 165, 233, 0.04));
  pointer-events: none;
}

.hero {
  position: relative;
  display: grid;
  grid-template-columns: 1.6fr 0.4fr;
  gap: 16px;
  align-items: start;
  margin-bottom: 12px;
}

.eyebrow {
  display: inline-block;
  font-size: 11px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--accent);
  margin-bottom: 12px;
  font-weight: 700;
}

h1 {
  margin: 0 0 8px;
  max-width: 16ch;
  font-family: "Barlow", sans-serif;
  font-size: clamp(20px, 2.8vw, 32px);
  line-height: 1.02;
  font-weight: 700;
  letter-spacing: -0.03em;
}

.subtitle {
  margin: 0;
  max-width: 72ch;
  font-size: 13px;
  line-height: 1.45;
  color: var(--muted);
}

.hero-main {
  display: grid;
  gap: 12px;
}

.metric-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.metric {
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: linear-gradient(180deg, #ffffff, #f9fbfd);
}

.metric-label {
  display: block;
  font-size: 9px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
  margin-bottom: 4px;
  font-weight: 600;
}

.metric-value {
  font-family: "Barlow", sans-serif;
  font-size: clamp(16px, 1.8vw, 22px);
  font-weight: 700;
  color: var(--ink);
}

.hero-card {
  position: relative;
  padding: 14px 16px;
  border-radius: 16px;
  background:
    linear-gradient(180deg, #101828, #172234),
    linear-gradient(135deg, rgba(225, 29, 46, 0.08), transparent);
  border: 1px solid var(--line-strong);
  min-height: 0;
  overflow: hidden;
}

.hero-card::after {
  content: "";
  position: absolute;
  right: -18px;
  bottom: -22px;
  width: 72px;
  height: 72px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 50%;
  box-shadow:
    0 0 0 12px rgba(255, 255, 255, 0.04),
    0 0 0 28px rgba(255, 255, 255, 0.02);
}

.hero-card strong {
  position: relative;
  display: block;
  margin-bottom: 6px;
  font-size: 9px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #fda4af;
  font-family: "Barlow", sans-serif;
}

.hero-card p {
  position: relative;
  margin: 0;
  line-height: 1.45;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.8);
}

.controls {
  position: relative;
  display: grid;
  grid-template-columns: 1fr 1fr 1fr auto;
  gap: 18px;
  margin-bottom: 16px;
  padding: 18px;
  border: 1px solid var(--line);
  border-radius: 20px;
  background: linear-gradient(180deg, #ffffff, #f8fafc);
}

.control {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

label {
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
  font-weight: 700;
}

select, button {
  width: 100%;
  min-height: 50px;
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 12px 14px;
  font: inherit;
  font-size: 14px;
  background: #ffffff;
  color: var(--ink);
  outline: none;
  transition: border-color 140ms ease, box-shadow 140ms ease, background 140ms ease;
}

select:focus, button:focus {
  border-color: rgba(225, 29, 46, 0.35);
  box-shadow: 0 0 0 4px rgba(225, 29, 46, 0.1);
}

button {
  align-self: end;
  border: 0;
  background:
    linear-gradient(135deg, #ef233c, #c1121f);
  color: white;
  font-family: "Barlow", sans-serif;
  font-weight: 700;
  letter-spacing: 0.01em;
  cursor: pointer;
  transition: transform 140ms ease, filter 140ms ease;
}

button:hover {
  transform: translateY(-1px);
  filter: brightness(1.04);
}

button:disabled, select:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.history-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.status {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 24px;
  margin-bottom: 18px;
  color: var(--muted);
  font-size: 14px;
}

.status::before {
  content: "";
  width: 10px;
  height: 10px;
  border-radius: 999px;
  background: var(--accent);
  box-shadow: 0 0 0 4px rgba(225, 29, 46, 0.12);
  flex: none;
}

.panes {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
}

.matchup {
  margin-bottom: 20px;
  border: 1px solid var(--line);
  border-radius: 22px;
  background: linear-gradient(180deg, #ffffff, #f8fafc);
  overflow: hidden;
}

.tabs {
  display: flex;
  gap: 8px;
  padding: 14px 18px 0;
}

.tab-button {
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 9px 14px;
  background: white;
  color: var(--muted);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  cursor: pointer;
}

.tab-button.is-active {
  background: linear-gradient(135deg, #ef233c, #c1121f);
  color: white;
  border-color: transparent;
}

.matchup-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  padding: 16px 18px 12px;
  border-bottom: 1px solid var(--line);
  background: linear-gradient(180deg, rgba(225, 29, 46, 0.06), rgba(225, 29, 46, 0));
}

.matchup-header h2 {
  margin: 0;
  font-family: "Barlow", sans-serif;
  font-size: 20px;
}

.matchup-subtitle {
  font-size: 12px;
  color: var(--muted);
}

.matchup-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
  padding: 18px;
}

.tab-panel {
  display: none;
}

.tab-panel.is-active {
  display: block;
}

.matchup-controls {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  align-items: end;
}

.market-groups {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 12px;
}

.match-card {
  --card-bg-1: #0f172a;
  --card-bg-2: #1e293b;
  --card-ink: #f8fafc;
  --card-muted: #94a3b8;
  --card-accent: #38bdf8;
  --card-line: rgba(255, 255, 255, 0.1);
  background: linear-gradient(165deg, var(--card-bg-1), var(--card-bg-2));
  border-radius: 18px;
  padding: 16px 18px 18px;
  color: var(--card-ink);
  min-width: 0;
}

.match-card-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 14px;
  font-size: 10px;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--card-muted);
}

.match-card-teams {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin: 10px 0 14px;
}

.match-card-team {
  font-family: "Barlow", sans-serif;
  font-size: 19px;
  font-weight: 700;
}

.match-card-odds {
  display: flex;
  gap: 8px;
  overflow-x: auto;
  padding-bottom: 2px;
}

.odds-pill {
  flex: 0 0 auto;
  min-width: 62px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  padding: 8px 10px;
  border: 1px solid var(--card-line);
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.06);
}

.odds-pill-label {
  font-size: 10px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--card-muted);
  font-weight: 700;
}

.odds-pill-value {
  font-family: "Barlow", sans-serif;
  font-size: 18px;
  font-weight: 700;
  color: var(--card-accent);
  white-space: nowrap;
}

.odds-pill-prob {
  font-size: 10px;
  color: var(--card-muted);
}

.odds-pill-divider {
  flex: 0 0 auto;
  width: 1px;
  margin: 6px 2px;
  background: var(--card-line);
}

.match-card-goal-profiles {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--card-line);
  font-size: 12px;
  color: var(--card-muted);
}

.match-card-goal-profile strong {
  color: var(--card-ink);
  font-family: "Barlow", sans-serif;
}

.match-card-goal-profile small {
  display: block;
  margin-top: 2px;
}

input[type="number"],
input[type="search"] {
  width: 100%;
  min-height: 50px;
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 12px 14px;
  font: inherit;
  font-size: 14px;
  background: #ffffff;
  color: var(--ink);
  outline: none;
  transition: border-color 140ms ease, box-shadow 140ms ease, background 140ms ease;
}

input[type="number"]:focus,
input[type="search"]:focus {
  border-color: rgba(225, 29, 46, 0.35);
  box-shadow: 0 0 0 4px rgba(225, 29, 46, 0.1);
}

.market-meta {
  margin-top: 10px;
  font-size: 12px;
  color: var(--muted);
}

.site-footer {
  width: min(1320px, calc(100% - 32px));
  margin: 0 auto 24px;
  text-align: right;
}

.site-footer a {
  color: var(--muted);
  text-decoration: none;
}

.site-footer a:hover {
  text-decoration: underline;
}

.multi-body {
  padding: 18px;
  display: grid;
  gap: 16px;
}

.multi-toolbar {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 12px;
  align-items: end;
}

.multi-toolbar button {
  width: auto;
  padding-left: 24px;
  padding-right: 24px;
}

/* Compact inline action button (e.g., Copy Results, Export CSV) */
.btn-action {
  width: auto;
  min-height: unset;
  padding: 7px 18px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.03em;
  border-radius: 999px;
  line-height: 1;
}

.multi-list {
  display: grid;
  gap: 12px;
  overflow: auto;
  max-height: 760px;
  padding-top: 2px;
}

.multi-grid-template {
  display: grid;
  grid-template-columns: minmax(180px, 1.2fr) minmax(180px, 1.2fr) repeat(9, minmax(74px, 82px));
  min-width: 1120px;
}

.multi-header {
  position: sticky;
  top: 0;
  z-index: 3;
  gap: 10px;
  margin-bottom: 2px;
  padding: 8px 14px;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: linear-gradient(180deg, #fdfefe, #f2f6fb);
  box-shadow: 0 8px 18px rgba(15, 23, 42, 0.06);
}

.multi-header-cell {
  font-size: 10px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--muted);
  font-weight: 700;
  padding: 4px 2px;
  text-align: center;
}

.multi-header-cell.is-team {
  text-align: left;
  padding-left: 4px;
}

.multi-row {
  gap: 10px;
  align-items: end;
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: #fbfcfe;
}

.multi-leg-odds {
  min-height: 46px;
  padding: 7px 8px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: white;
  text-align: center;
}

.multi-leg-odds strong {
  font-size: 10px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted);
  margin-bottom: 4px;
}

.multi-leg-odds span {
  font-family: "Barlow", sans-serif;
  font-size: 17px;
  font-weight: 700;
  color: var(--accent-3);
}

.multi-summary {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 12px;
}

.summary-card {
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: white;
}

.summary-card strong {
  display: block;
  margin-bottom: 6px;
  font-size: 10px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
}

.summary-card span {
  font-family: "Barlow", sans-serif;
  font-size: 24px;
  font-weight: 700;
  color: var(--ink);
}

.multi-help {
  font-size: 12px;
  color: var(--muted);
}

.pane {
  border: 1px solid var(--line);
  border-radius: 22px;
  overflow: hidden;
  background: linear-gradient(180deg, #ffffff, #f8fafc);
}

.pane-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  padding: 18px 20px 14px;
  background:
    linear-gradient(180deg, rgba(14, 165, 233, 0.08), rgba(14, 165, 233, 0)),
    linear-gradient(90deg, rgba(255, 255, 255, 0.6), transparent);
  border-bottom: 1px solid var(--line);
}

.pane-header h2 {
  margin: 0;
  font-family: "Barlow", sans-serif;
  font-size: 20px;
}

.count {
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--accent-2);
  font-weight: 700;
}

table {
  width: 100%;
  border-collapse: collapse;
}

th, td {
  text-align: left;
  padding: 11px 14px;
  border-bottom: 1px solid rgba(16, 24, 40, 0.06);
  font-size: 13.5px;
  white-space: nowrap;
}

thead tr {
  position: sticky;
  top: 0;
  z-index: 2;
}

th {
  font-size: 10px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--muted);
  background: #f1f5f9;
  font-weight: 700;
  border-bottom: 2px solid rgba(16, 24, 40, 0.1);
  padding-top: 10px;
  padding-bottom: 10px;
}

/* Column group tinting for outcome blocks (1 / X / 2) */
th.col-group-1,
td.col-group-1 { background-color: rgba(14, 165, 233, 0.07); }
th.col-group-x,
td.col-group-x { background-color: rgba(168, 85, 247, 0.07); }
th.col-group-2,
td.col-group-2 { background-color: rgba(249, 115, 22, 0.07); }

/* Spanning group-label row */
th.col-span-label {
  text-align: center;
  font-size: 9px;
  letter-spacing: 0.15em;
  padding-top: 5px;
  padding-bottom: 5px;
  border-bottom: 1px solid rgba(16, 24, 40, 0.06);
}
th.col-span-label-1 { background-color: rgba(14, 165, 233, 0.13); color: #0284c7; }
th.col-span-label-x { background-color: rgba(168, 85, 247, 0.13); color: #7c3aed; }
th.col-span-label-2 { background-color: rgba(249, 115, 22, 0.13); color: #c2410c; }

tbody tr:nth-child(odd) {
  background: #fcfdff;
}

tbody tr:hover {
  background: #e8f4ff;
  transition: background 0.12s ease;
}

tbody tr.is-selected-team {
  background: rgba(225, 29, 46, 0.08);
  box-shadow: inset 3px 0 0 var(--accent);
}

th[data-sort-key] {
  cursor: pointer;
  user-select: none;
}

th[data-sort-key]::after {
  content: "\2195";
  margin-left: 5px;
  opacity: 0.3;
  font-size: 9px;
}

th[data-sort-key].is-sorted-asc::after {
  content: "\2191";
  opacity: 1;
  color: var(--accent-2);
}

th[data-sort-key].is-sorted-desc::after {
  content: "\2193";
  opacity: 1;
  color: var(--accent-2);
}

/* Date cells — fixed narrow width, monospace blue */
td.col-date {
  width: 68px;
  font-family: "Barlow", monospace;
  font-size: 12px;
  font-weight: 700;
  color: var(--accent-2);
  letter-spacing: 0.02em;
}

/* Match / team name — allow wrapping, emphasised */
td.col-match {
  white-space: normal;
  min-width: 160px;
  font-weight: 500;
  color: var(--ink);
}

/* Rank — centred small label */
td[data-cell="rank"] {
  width: 44px;
  text-align: center;
  font-family: "Barlow", sans-serif;
  font-size: 12px;
  font-weight: 700;
  color: var(--muted);
}
th[data-sort-key="rank"] { text-align: center; }

/* Rating — right-aligned, large Barlow numeral */
td[data-cell="rating"] {
  font-family: "Barlow", sans-serif;
  font-size: 15px;
  font-weight: 700;
  color: var(--ink);
  text-align: right;
}
th[data-sort-key="rating"] { text-align: right; }

/* Score / result — centred monospace */
td.col-score,
td.col-result {
  font-family: "Barlow", monospace;
  font-weight: 700;
  text-align: center;
  letter-spacing: 0.04em;
  width: 56px;
}
th.col-score, th.col-result { text-align: center; }

/* Generic numeric (odds, probabilities) — right-aligned */
td.col-num {
  text-align: right;
  font-family: "Barlow", sans-serif;
  font-size: 13px;
}
th.col-num { text-align: right; }

/* Edge cells — right-aligned, sign-colored */
td.col-edge {
  text-align: right;
  font-family: "Barlow", sans-serif;
  font-weight: 700;
  font-size: 13px;
  min-width: 52px;
}
th.col-edge { text-align: right; }

td.col-edge.edge-pos { color: #0a7c42; }
td.col-edge.edge-neg { color: var(--accent); }
td.col-edge.edge-zero { color: var(--muted); font-weight: 400; }

/* Value bet highlight */
td.is-value-bet {
  background: rgba(10, 124, 66, 0.12);
  color: #0a7c42;
  font-weight: 700;
  border-radius: 4px;
}

/* Historical odds ("Then") cells */
td.col-odds {
  text-align: right;
  font-family: "Barlow", sans-serif;
  font-weight: 600;
  color: var(--ink);
  min-width: 54px;
}
th.col-odds { text-align: right; }

.table-wrap {
  max-height: 720px;
  overflow: auto;
  border-radius: 0 0 10px 10px;
}

.table-wrap::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

.table-wrap::-webkit-scrollbar-thumb {
  background: rgba(14, 165, 233, 0.25);
  border-radius: 999px;
}


.empty {
  padding: 32px 20px;
  color: var(--muted);
}

.empty strong {
  display: block;
  margin-bottom: 6px;
  font-family: "Barlow", sans-serif;
  font-size: 16px;
  color: var(--ink);
}

.status-bar {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 18px;
  align-items: center;
  margin-bottom: 22px;
}

.freshness-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  font-size: 12px;
  color: var(--muted);
}

.freshness-dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: var(--accent-2);
  flex-shrink: 0;
}

.freshness-dot.is-live {
  background: var(--accent);
}

.team-filter-control {
  max-width: 320px;
  margin-bottom: 18px;
}

.history-cache {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 12px;
  align-items: center;
  margin-bottom: 18px;
  padding: 14px 16px;
  border: 1px solid var(--line);
  border-radius: 18px;
  background: white;
}

.history-cache-meta {
  font-size: 12px;
  color: var(--muted);
}

.spinner {
  display: inline-block;
  width: 13px;
  height: 13px;
  flex-shrink: 0;
  border: 2px solid var(--line-strong);
  border-top-color: var(--accent-2);
  border-radius: 999px;
  animation: spin 0.7s linear infinite;
  vertical-align: -2px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.job-progress {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.job-progress-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.progress-track {
  position: relative;
  width: 100%;
  height: 7px;
  border-radius: 999px;
  background: rgba(16, 24, 40, 0.08);
  overflow: hidden;
}

.progress-fill {
  position: absolute;
  top: 0;
  left: 0;
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--accent-2), var(--accent-3));
  transition: width 0.4s ease;
}

.progress-fill.is-indeterminate {
  width: 30%;
  animation: progress-indeterminate 1.1s ease-in-out infinite;
}

@keyframes progress-indeterminate {
  0% { left: -30%; }
  100% { left: 100%; }
}

.league-stats {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 18px;
}

.league-stat {
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: white;
}

.league-stat strong {
  display: block;
  margin-bottom: 5px;
  font-size: 10px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--muted);
}

.league-stat span {
  font-family: "Barlow", sans-serif;
  font-size: 20px;
  font-weight: 700;
  color: var(--ink);
}

.selection-pill {
  justify-self: end;
  padding: 9px 12px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: white;
  font-size: 11px;
  color: var(--accent-3);
  letter-spacing: 0.06em;
  text-transform: uppercase;
  font-weight: 700;
}

/* Logo Header styles */
.brand-header {
  margin-bottom: 24px;
}

.brand-logo-container {
  display: inline-flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
}

.brand-logo-row {
  display: flex;
  align-items: center;
  gap: 10px;
  background: var(--panel-2);
  padding: 6px 14px 6px 8px;
  border-radius: 12px;
  border: 1px solid var(--line);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.02);
}

.brand-chart-icon {
  width: 24px;
  height: 24px;
  display: block;
}

.brand-wordmark {
  font-family: "Barlow", "Inter", sans-serif;
  font-size: 26px;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -0.03em;
  line-height: 1;
}

.brand-tagline {
  font-family: "Inter", sans-serif;
  font-size: 10px;
  font-weight: 600;
  color: var(--muted);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  margin-left: 8px;
}

.is-positive {
  color: #0a7c42;
}

.is-negative {
  color: var(--accent);
}

td.is-value-bet {
  background: rgba(10, 124, 66, 0.12);
  color: #0a7c42;
  font-weight: 700;
  border-radius: 6px;
}

.form-guide {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--card-line);
}

.form-guide-team strong {
  display: block;
  margin-bottom: 6px;
  font-family: "Barlow", sans-serif;
  font-size: 14px;
  color: var(--card-ink);
}

.form-strip {
  display: flex;
  gap: 4px;
  margin-bottom: 6px;
}

.form-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 999px;
  font-family: "Barlow", sans-serif;
  font-size: 11px;
  font-weight: 700;
  color: white;
}

.form-badge-w {
  background: #0a7c42;
}

.form-badge-d {
  background: #64748b;
}

.form-badge-l {
  background: #e11d2e;
}

.form-guide-team small {
  color: var(--card-muted);
  font-size: 12px;
}

.head-to-head {
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--card-line);
}

.head-to-head-header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 10px;
}

.head-to-head-header h3 {
  font-family: "Barlow", sans-serif;
  font-size: 15px;
  color: var(--card-ink);
  margin: 0;
}

.head-to-head .market-meta {
  color: var(--card-muted);
}

.head-to-head .table-wrap {
  background: white;
  border-radius: 12px;
  color: var(--ink);
}


@media (max-width: 920px) {
  .hero, .controls, .panes, .metric-strip, .status-bar, .matchup-body, .matchup-controls, .matchup-cards, .multi-toolbar, .multi-row, .multi-summary, .history-cache, .league-stats, .match-card-goal-profiles, .form-guide, .controls {
    grid-template-columns: 1fr;
  }

  .selection-pill {
    justify-self: start;
  }

  .hero-card {
    display: none;
  }
}

/* Breadcrumbs Visible Component */
.breadcrumbs {
  margin-bottom: 24px;
  font-size: 13px;
  color: var(--muted);
}
.breadcrumbs ol {
  display: flex;
  flex-wrap: wrap;
  list-style: none;
  padding: 0;
  margin: 0;
  gap: 8px;
  align-items: center;
}
.breadcrumbs li {
  display: flex;
  align-items: center;
  gap: 8px;
}
.breadcrumbs li:not(:last-child)::after {
  content: "/";
  color: var(--line-strong);
  font-weight: 500;
}
.breadcrumbs a {
  color: var(--accent-2);
  text-decoration: none;
  font-weight: 500;
  transition: color 140ms ease;
}
.breadcrumbs a:hover {
  color: var(--accent-3);
  text-decoration: underline;
}
.breadcrumbs [aria-current="page"] {
  color: var(--ink);
  font-weight: 600;
}

/* Footer Styles */
.app-footer {
  margin-top: 48px;
  padding: 40px 24px 20px;
  border-top: 1px solid var(--line-strong);
  background: var(--panel);
  border-radius: 16px;
  color: var(--muted);
  font-family: "Inter", sans-serif;
}

.footer-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 32px;
  margin-bottom: 32px;
}

.footer-section h3 {
  font-family: "Barlow", sans-serif;
  font-size: 14px;
  color: var(--ink);
  margin-top: 0;
  margin-bottom: 16px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.footer-section ul {
  list-style: none;
  padding: 0;
  margin: 0;
}

.footer-section li {
  margin-bottom: 8px;
}

.footer-section a {
  color: var(--accent-2);
  text-decoration: none;
  transition: color 140ms ease;
  font-size: 14px;
}

.footer-section a:hover {
  color: var(--accent-3);
  text-decoration: underline;
}

.footer-about p {
  font-size: 13px;
  line-height: 1.6;
  margin: 0;
}

.footer-bottom {
  padding-top: 20px;
  border-top: 1px solid var(--line);
  text-align: center;
  font-size: 12px;
}

.footer-bottom p {
  margin: 0;
}

@media (max-width: 920px) {
  .footer-grid {
    grid-template-columns: 1fr;
    gap: 24px;
  }
}
```
