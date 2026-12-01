# Pages

## /{country}/{league} (League dashboard — primary page)
Entry: `soccer_ratings/templates/index.html`
Dependencies:
- `soccer_ratings/templates/fragments/breadcrumbs.html`
- `soccer_ratings/templates/fragments/country_options.html`
- `soccer_ratings/templates/fragments/league_options.html`
- `soccer_ratings/templates/fragments/league_content.html`
  - `soccer_ratings/templates/fragments/comparison.html`
  - `soccer_ratings/templates/fragments/backtest.html`
    - `soccer_ratings/templates/fragments/backtest_result.html`
  - `soccer_ratings/templates/fragments/history_status.html`
- `soccer_ratings/static/style.css`
- `soccer_ratings/static/app.js` (sorting, filter, multi-match rows, CSV export)

## / (Home — selector only)
Entry: `soccer_ratings/templates/index.html` (same as above, no league content)

## /insights
Entry: `soccer_ratings/templates/insights.html`
- `soccer_ratings/static/style.css`

## /admin
Entry: `soccer_ratings/templates/admin.html` (login: `admin_login.html`)
- `soccer_ratings/templates/fragments/admin_league_panel.html`
- `soccer_ratings/templates/fragments/import_job_status.html`
- `soccer_ratings/templates/fragments/calibration_sweep_status.html`
- `soccer_ratings/templates/fragments/dedupe_history_result.html`
- `soccer_ratings/static/style.css`

## League content fragment (full source, for page reproduction)

```html
{% set home_count = home | length %}
{% set away_count = away | length %}
{% set country_url = country_url | default("") %}
{% set selected_home = selected_home | default("") %}
{% set selected_away = selected_away | default("") %}
{% set margin_percent = margin_percent | default(0.0) %}
{% set ratings_fetched_at = ratings_fetched_at | default(None) %}
{% set ratings_source = ratings_source | default("live") %}

<!-- Data freshness -->
<div class="freshness-banner">
  {% if ratings_fetched_at %}
  <span class="freshness-dot"></span>
  <span>Ratings updated {{ ratings_fetched_at | relative_time }}</span>
  {% else %}
  <span class="freshness-dot is-live"></span>
  <span>Live data &mdash; not yet cached in the database</span>
  {% endif %}
</div>

<!-- History cache status (read-only; import/cache actions live on /admin) -->
<div class="history-cache">
  <div id="history-status-inner">
    {% if history_status and history_status.cached %}
    <div class="history-cache-meta">
      Cached: {{ history_status.deduped_match_count }} deduped matches from {{ history_status.team_count }} teams ({{ history_status.raw_match_count }} raw).
    </div>
    <div class="history-cache-meta">{{ history_status.cache_path or "" }}</div>
    {% else %}
    <div class="history-cache-meta">No cached league history dataset for this league yet.</div>
    <div class="history-cache-meta"></div>
    {% endif %}
  </div>
</div>

<!-- League stats strip -->
<div class="league-stats">
  <div class="league-stat">
    <strong>Matches</strong>
    <span>{% if league_stats %}{{ league_stats.matches }}{% else %}-{% endif %}</span>
  </div>
  <div class="league-stat">
    <strong>Avg Goals</strong>
    <span>{% if league_stats %}{{ "%.2f"|format(league_stats.avg_goals) }}{% else %}-{% endif %}</span>
  </div>
  <div class="league-stat">
    <strong>Avg Home</strong>
    <span>{% if league_stats %}{{ "%.2f"|format(league_stats.avg_home_goals) }}{% else %}-{% endif %}</span>
  </div>
  <div class="league-stat">
    <strong>Avg Away</strong>
    <span>{% if league_stats %}{{ "%.2f"|format(league_stats.avg_away_goals) }}{% else %}-{% endif %}</span>
  </div>
  <div class="league-stat">
    <strong>Home Win %</strong>
    <span>{% if league_stats %}{{ "%.1f"|format(league_stats.home_win_pct) }}%{% else %}-{% endif %}</span>
  </div>
  <div class="league-stat">
    <strong>Draw %</strong>
    <span>{% if league_stats %}{{ "%.1f"|format(league_stats.draw_pct) }}%{% else %}-{% endif %}</span>
  </div>
  <div class="league-stat">
    <strong>Away Win %</strong>
    <span>{% if league_stats %}{{ "%.1f"|format(league_stats.away_win_pct) }}%{% else %}-{% endif %}</span>
  </div>
</div>

<!-- Match comparison -->
<section class="matchup">
  <div class="tabs">
    <button class="tab-button is-active" data-tab-target="single">Single Match</button>
    <button class="tab-button" data-tab-target="multi">Multi Match</button>
    <button class="tab-button" data-tab-target="backtest">Backtest</button>
  </div>
  <div class="matchup-header">
    <h2>Team Comparison</h2>
    <span class="matchup-subtitle">Select teams to calculate odds, or build a full round of fixtures.</span>
  </div>

  <!-- Single match tab -->
  <div class="tab-panel is-active" data-tab-panel="single">
    <div class="matchup-body">
      <div id="comparison-form">
        <input type="hidden" name="league_url" value="{{ league_url }}">
        <input type="hidden" name="country_url" value="{{ country_url }}">
        <div class="matchup-controls">
          <div class="control">
            <label for="home-team">Home Team</label>
            <select id="home-team" name="home_team"
              hx-get="/fragments/compare"
              hx-trigger="change"
              hx-target="#comparison-result"
              hx-include="#comparison-form"
              hx-indicator="#compare-spinner">
              <option value="">Choose home team</option>
              {% for t in home %}
              <option value="{{ t.team }}"{% if t.team == selected_home %} selected{% endif %}>{{ t.team }}</option>
              {% endfor %}
            </select>
          </div>
          <div class="control">
            <label for="away-team">Away Team</label>
            <select id="away-team" name="away_team"
              hx-get="/fragments/compare"
              hx-trigger="change"
              hx-target="#comparison-result"
              hx-include="#comparison-form"
              hx-indicator="#compare-spinner">
              <option value="">Choose away team</option>
              {% for t in away %}
              <option value="{{ t.team }}"{% if t.team == selected_away %} selected{% endif %}>{{ t.team }}</option>
              {% endfor %}
            </select>
          </div>
          <div class="control">
            <label for="margin">Margin %</label>
            <input id="margin" name="margin" type="number" min="0" step="0.1" value="{{ margin_percent }}"
              hx-get="/fragments/compare"
              hx-trigger="change delay:400ms"
              hx-target="#comparison-result"
              hx-include="#comparison-form"
              hx-indicator="#compare-spinner">
          </div>
        </div>
        <div class="market-meta" style="margin-top:8px;">
          <span id="compare-spinner" class="htmx-indicator">Calculating&hellip;</span>
        </div>
      </div>
      <div class="market-groups" id="comparison-result">
        {% if d %}{% include "fragments/comparison.html" %}{% endif %}
      </div>
    </div>
  </div>

  <!-- Multi match tab (JS-driven, reads data from script tag below) -->
  <div class="tab-panel" data-tab-panel="multi">
    <div class="multi-body">
      <div class="multi-toolbar">
        <div class="control">
          <label for="multi-margin">Multi Margin %</label>
          <input id="multi-margin" type="number" min="0" step="0.1" value="0.0">
        </div>
        <button type="button" id="multi-export-csv">Export CSV</button>
      </div>
      <div class="multi-list" id="multi-list">
        <div class="empty">
          <strong>No rows yet</strong>
          Rows will be created automatically from the league size.
        </div>
      </div>
      <div class="multi-summary">
        <div class="summary-card"><strong>Rows Created</strong><span id="multi-rows-created">0</span></div>
        <div class="summary-card"><strong>Rows Ready</strong><span id="multi-rows-ready">0</span></div>
        <div class="summary-card"><strong>Margin</strong><span id="multi-margin-display">0.00%</span></div>
      </div>
      <div class="multi-help" id="multi-help">Each row shows 1X2, DNB, O/U 2.5, and BTTS prices for one matchup.</div>
    </div>
  </div>

  <!-- Backtest tab: replays stored history through the model vs the market -->
  <div class="tab-panel" data-tab-panel="backtest">
    {% if backtest %}{% include "fragments/backtest.html" %}{% else %}
    <div class="empty"><strong>No data</strong>Backtest unavailable for this league yet.</div>
    {% endif %}
  </div>
</section>

<!-- Data for the multi-match JS builder -->
<script type="application/json" id="league-data">
  {{ {"league_url": league_url, "home": home, "away": away} | tojson }}
</script>

<!-- Rating tables -->
<div class="control team-filter-control">
  <label for="team-filter">Filter teams</label>
  <input type="search" id="team-filter" placeholder="Type a team name&hellip;" autocomplete="off">
</div>

<section class="panes">
  <article class="pane">
    <div class="pane-header">
      <h2>Home Ratings</h2>
      <span class="count">{{ home_count }} teams</span>
    </div>
    <div>
      {% if home %}
      <div class="table-wrap">
        <table data-role="home-ratings">
          <caption>Home team ratings and rankings based on historical performance.</caption>
          <thead>
            <tr>
              <th data-sort-key="rank" scope="col">Rank</th>
              <th data-sort-key="team" scope="col" class="col-match">Team</th>
              <th data-sort-key="rating" scope="col">Rating</th>
            </tr>
          </thead>
          <tbody>
            {% for t in home %}
            <tr data-team="{{ t.team }}">
              <td data-cell="rank">{{ t.rank }}</td>
              <td data-cell="team" class="col-match">{{ t.team }}</td>
              <td data-cell="rating">{{ "%.2f"|format(t.rating) }}</td>
            </tr>
            {% endfor %}
          </tbody>
        </table>

      </div>
      {% else %}
      <div class="empty"><strong>No data</strong>No home ratings available.</div>
      {% endif %}
    </div>
  </article>
  <article class="pane">
    <div class="pane-header">
      <h2>Away Ratings</h2>
      <span class="count">{{ away_count }} teams</span>
    </div>
    <div>
      {% if away %}
      <div class="table-wrap">
        <table data-role="away-ratings">
          <caption>Away team ratings and rankings based on historical performance.</caption>
          <thead>
            <tr>
              <th data-sort-key="rank" scope="col">Rank</th>
              <th data-sort-key="team" scope="col" class="col-match">Team</th>
              <th data-sort-key="rating" scope="col">Rating</th>
            </tr>
          </thead>
          <tbody>
            {% for t in away %}
            <tr data-team="{{ t.team }}">
              <td data-cell="rank">{{ t.rank }}</td>
              <td data-cell="team" class="col-match">{{ t.team }}</td>
              <td data-cell="rating">{{ "%.2f"|format(t.rating) }}</td>
            </tr>
            {% endfor %}
          </tbody>
        </table>

      </div>
      {% else %}
      <div class="empty"><strong>No data</strong>No away ratings available.</div>
      {% endif %}
    </div>
  </article>
</section>
```
