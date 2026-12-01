# Components

Stack: FastAPI + Jinja2 server-rendered templates, HTMX 2.0.3 (unpkg) for partial swaps, vanilla JS (`soccer_ratings/static/app.js`), one hand-written stylesheet (`soccer_ratings/static/style.css`, no Tailwind, no component library). Fonts: Inter (body) + Barlow (display) from Google Fonts.

There are no component files; reusable UI is Jinja fragments under `soccer_ratings/templates/fragments/` styled by shared CSS classes. Shared class vocabulary: `.shell` (page card), `.hero`, `.eyebrow`, `.brand`, `.stats`/`.stat` (KPI tiles), `.controls`/`.field` (labelled selects), `.league-stats`/`.league-stat`, `.tabs`/`.tab-btn`, `.panel`, `.table-wrap` + `table` (sortable rating tables), `.summary-card`/`.multi-summary`, `.market-meta` (muted helper text), `.btn-action`, `.is-positive`/`.is-negative`, `.edge-pos`/`.edge-neg`/`.is-value-bet`.

## Fragments (full source)

### `soccer_ratings/templates/fragments/breadcrumbs.html`

```html
<nav aria-label="breadcrumb" class="breadcrumbs">
  <ol>
    <li>
      <a href="/">Home</a>
    </li>
    {% if selected_continent %}
    <li>
      <a href="{{ build_share_url(continent=selected_continent) }}">{{ selected_continent }}</a>
    </li>
    {% endif %}
    {% if selected_country_name %}
    <li>
      <a href="{{ build_share_url(country=selected_country) }}">{{ selected_country_name }}</a>
    </li>
    {% endif %}
    {% if selected_league_name %}
    <li>
      <span aria-current="page">{{ selected_league_name }}</span>
    </li>
    {% endif %}
  </ol>
</nav>
```

### `soccer_ratings/templates/fragments/comparison.html`

```html
{% set hc = d.historical_context %}
{% set tgc = d.team_goal_context %}
{% set h2h = d.head_to_head %}
{% set home_form = d.home_form %}
{% set away_form = d.away_form %}

<div class="match-card">
  <div class="match-card-meta">
    <span>Gap {{ "%.0f"|format(d.rating_gap) }}</span>
    <span>Margin {{ "%.2f"|format(d.margin_percent) }}%</span>
    <span>Overround {{ "%.1f"|format(d.shin.overround * 100) }}%</span>
    {% if hc %}
    <span>{{ d.history_source }} &middot; {{ hc.sample_size }} matches</span>
    <span>xG {{ "%.2f"|format(d.expected_goals.home) }}&ndash;{{ "%.2f"|format(d.expected_goals.away) }}</span>
    {% else %}
    <span>Rating-only model</span>
    {% endif %}
  </div>

  <div class="match-card-teams">
    <span class="match-card-team">{{ d.home_team.team }}</span>
    <span class="match-card-team">{{ d.away_team.team }}</span>
  </div>

  <div class="match-card-odds">
    <div class="odds-pill">
      <span class="odds-pill-label">1</span>
      <span class="odds-pill-value">{{ "%.2f"|format(d.market_odds.home) }}</span>
      <span class="odds-pill-prob">{{ "%.0f"|format(d.probabilities.home * 100) }}%</span>
    </div>
    <div class="odds-pill">
      <span class="odds-pill-label">X</span>
      <span class="odds-pill-value">{{ "%.2f"|format(d.market_odds.draw) }}</span>
      <span class="odds-pill-prob">{{ "%.0f"|format(d.probabilities.draw * 100) }}%</span>
    </div>
    <div class="odds-pill">
      <span class="odds-pill-label">2</span>
      <span class="odds-pill-value">{{ "%.2f"|format(d.market_odds.away) }}</span>
      <span class="odds-pill-prob">{{ "%.0f"|format(d.probabilities.away * 100) }}%</span>
    </div>

    <div class="odds-pill-divider"></div>

    <div class="odds-pill">
      <span class="odds-pill-label">DNB 1</span>
      <span class="odds-pill-value">{{ "%.2f"|format(d.market_dnb_odds.home) }}</span>
      <span class="odds-pill-prob">{{ "%.0f"|format(d.dnb_probabilities.home * 100) }}%</span>
    </div>
    <div class="odds-pill">
      <span class="odds-pill-label">DNB 2</span>
      <span class="odds-pill-value">{{ "%.2f"|format(d.market_dnb_odds.away) }}</span>
      <span class="odds-pill-prob">{{ "%.0f"|format(d.dnb_probabilities.away * 100) }}%</span>
    </div>

    <div class="odds-pill-divider"></div>

    <div class="odds-pill">
      <span class="odds-pill-label">O 2.5</span>
      <span class="odds-pill-value">{{ "%.2f"|format(d.market_total_goals_odds.over) }}</span>
      <span class="odds-pill-prob">{{ "%.0f"|format(d.total_goals_probabilities.over * 100) }}%</span>
    </div>
    <div class="odds-pill">
      <span class="odds-pill-label">U 2.5</span>
      <span class="odds-pill-value">{{ "%.2f"|format(d.market_total_goals_odds.under) }}</span>
      <span class="odds-pill-prob">{{ "%.0f"|format(d.total_goals_probabilities.under * 100) }}%</span>
    </div>

    <div class="odds-pill-divider"></div>

    <div class="odds-pill">
      <span class="odds-pill-label">BTTS Y</span>
      <span class="odds-pill-value">{{ "%.2f"|format(d.market_btts_odds.yes) }}</span>
      <span class="odds-pill-prob">{{ "%.0f"|format(d.btts_probabilities.yes * 100) }}%</span>
    </div>
    <div class="odds-pill">
      <span class="odds-pill-label">BTTS N</span>
      <span class="odds-pill-value">{{ "%.2f"|format(d.market_btts_odds.no) }}</span>
      <span class="odds-pill-prob">{{ "%.0f"|format(d.btts_probabilities.no * 100) }}%</span>
    </div>
  </div>

  {% if tgc %}
  <div class="match-card-goal-profiles">
    <div class="match-card-goal-profile">
      <strong>{{ d.home_team.team }}</strong>
      {{ "%.2f"|format(tgc.home_team_home_scored) }} scored &middot; {{ "%.2f"|format(tgc.home_team_home_conceded) }} conceded
      <small>({{ tgc.home_team_home_sample }} matches)</small>
    </div>
    <div class="match-card-goal-profile">
      <strong>{{ d.away_team.team }}</strong>
      {{ "%.2f"|format(tgc.away_team_away_scored) }} scored &middot; {{ "%.2f"|format(tgc.away_team_away_conceded) }} conceded
      <small>({{ tgc.away_team_away_sample }} matches)</small>
    </div>
  </div>
  {% endif %}

  {% if home_form or away_form %}
  <div class="form-guide">
    {% for form, team_name in [(home_form, d.home_team.team), (away_form, d.away_team.team)] %}
    <div class="form-guide-team">
      <strong>{{ team_name }}</strong>
      {% if form %}
      <div class="form-strip">
        {% for m in form.matches | reverse %}
        <span class="form-badge form-badge-{{ m.result | lower }}" title="{{ m.date }} vs {{ m.opponent }} ({{ m.venue }}) {{ m.goals_for }}-{{ m.goals_against }}">{{ m.result }}</span>
        {% endfor %}
      </div>
      <small>{{ form.wins }}W-{{ form.draws }}D-{{ form.losses }}L over last {{ form.sample_size }} &middot; {{ "%.2f"|format(form.avg_goals_for) }} scored / {{ "%.2f"|format(form.avg_goals_against) }} conceded</small>
      {% else %}
      <small>No recent completed matches on record.</small>
      {% endif %}
    </div>
    {% endfor %}
  </div>
  {% endif %}

  <div class="head-to-head">
    <div class="head-to-head-header">
      <h3>Head-to-Head</h3>
      {% if h2h %}
      <span class="market-meta">
        {{ h2h.wins }}W-{{ h2h.draws }}D-{{ h2h.losses }}L for {{ d.home_team.team }} over last {{ h2h.sample_size }} meeting{{ "s" if h2h.sample_size != 1 else "" }}
        &middot; avg {{ "%.2f"|format(h2h.avg_goals_for) }}-{{ "%.2f"|format(h2h.avg_goals_against) }} goals
      </span>
      {% endif %}
    </div>
    {% if h2h %}
    <div class="table-wrap" style="max-height:260px;">
      <table>
        <thead>
          <tr>
            <th>Date</th>
            <th class="col-match">Match</th>
            <th class="col-score">Score</th>
            <th class="col-odds col-group-1" title="Home win odds at time of match">Home</th>
            <th class="col-odds col-group-x" title="Draw odds at time of match">Draw</th>
            <th class="col-odds col-group-2" title="Away win odds at time of match">Away</th>
          </tr>
        </thead>
        <tbody>
          {% for m in h2h.matches %}
          <tr>
            <td class="col-date">{{ m.date }}</td>
            <td class="col-match">{{ m.home_team }} vs {{ m.away_team }}</td>
            <td class="col-score">{{ m.result or "-" }}</td>
            <td class="col-odds col-group-1">{{ "%.2f"|format(m.home_odds) if m.home_odds is not none else "-" }}</td>
            <td class="col-odds col-group-x">{{ "%.2f"|format(m.draw_odds) if m.draw_odds is not none else "-" }}</td>
            <td class="col-odds col-group-2">{{ "%.2f"|format(m.away_odds) if m.away_odds is not none else "-" }}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>

    </div>
    <div class="market-meta" style="margin-top:8px;">
      Current market: 1 {{ "%.2f"|format(d.market_odds.home) }} &middot; X {{ "%.2f"|format(d.market_odds.draw) }} &middot; 2 {{ "%.2f"|format(d.market_odds.away) }}
    </div>
    {% else %}
    <div class="market-meta">No previous meetings found in the stored history for these two teams.</div>
    {% endif %}
  </div>
</div>
```

### `soccer_ratings/templates/fragments/backtest.html`

```html
{% set b = backtest %}
<p class="matchup-subtitle" style="margin-bottom:14px;">
  Replays every completed match stored for this league through the ratings-only model
  and compares it against the bookmaker odds recorded at the time.
</p>
<div id="backtest-form" class="matchup-controls">
  <input type="hidden" name="league_url" value="{{ b.league_url }}">
  <div class="control">
    <label for="backtest-edge">Value edge threshold (relative %)</label>
    <input id="backtest-edge" name="edge_threshold" type="number" min="0" step="1" value="{{ b.edge_threshold_percent }}"
      hx-get="/fragments/backtest"
      hx-trigger="change delay:400ms"
      hx-target="#backtest-result"
      hx-swap="innerHTML"
      hx-include="#backtest-form"
      hx-indicator="#backtest-spinner">
  </div>
  <div class="control">
    <label for="backtest-stake">Flat stake (units)</label>
    <input id="backtest-stake" name="stake" type="number" min="0.1" step="0.5" value="{{ b.stake }}"
      hx-get="/fragments/backtest"
      hx-trigger="change delay:400ms"
      hx-target="#backtest-result"
      hx-swap="innerHTML"
      hx-include="#backtest-form"
      hx-indicator="#backtest-spinner">
  </div>
  <div class="control">
    <label for="backtest-market-weight">Market weight (0&ndash;1)</label>
    <input id="backtest-market-weight" name="market_weight" type="number" min="0" max="1" step="0.05" value="{{ b.market_weight }}"
      hx-get="/fragments/backtest"
      hx-trigger="change delay:400ms"
      hx-target="#backtest-result"
      hx-swap="innerHTML"
      hx-include="#backtest-form"
      hx-indicator="#backtest-spinner">
  </div>
</div>
<div class="market-meta" style="margin:8px 0 14px;">
  Market weight: how much of the reported probability comes from the de-vigged market versus the
  ratings-only model (0 = pure model, 1 = pure market). Edge threshold: a <em>relative</em> edge
  against the raw (vigged) price actually on offer &mdash; model_p / raw_implied_p &minus; 1 &mdash;
  since that's what you'd actually pay, and a flat percentage-point gap means very different
  things at a 10% price versus a 70% one.
  <span id="backtest-spinner" class="htmx-indicator">Recalculating&hellip;</span>
</div>
<div id="backtest-result">
  {% include "fragments/backtest_result.html" %}
</div>
```
