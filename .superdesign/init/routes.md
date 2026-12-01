# Routes

FastAPI routes; pages are server-rendered Jinja, interactive parts are HTMX fragments (`/fragments/*`) swapped into `index.html`.

| URL | Handler | Template | Notes |
|---|---|---|---|
| `/` | `dashboard.py` home | `index.html` | Selector-only home (no league chosen) |
| `/{country}` | `dashboard.py` | `index.html` | Country preselected |
| `/{country}/{league}` | `dashboard.py` | `index.html` + `fragments/league_content.html` | Main league view: league stats, tabs (Single Match / Multi Match / Backtest), Home/Away rating tables |
| `/{country}/{league}/{home}-vs-{away}` | `dashboard.py` | same + `fragments/comparison.html` | Matchup odds (1X2, DNB, DC, O/U 2.5, BTTS, AH), form guide, head-to-head |
| `/insights` | `routes/insights.py` | `insights.html` | Weekly rating movers + model accuracy |
| `/admin` | `routes/admin.py` | `admin_login.html` / `admin.html` | Token login, import tools, calibration sweep, data maintenance |
| `/fragments/league-content` | `routes/fragments.py` | `fragments/league_content.html` | HTMX swap on league change |
| `/fragments/compare` | `routes/fragments.py` | `fragments/comparison.html` | HTMX swap on team/margin change |
| `/fragments/backtest` | `routes/fragments.py` | `fragments/backtest.html` → `backtest_result.html` | Backtest tab |

Example live URL: `/england/premier-league`.
