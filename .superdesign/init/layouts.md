# Layouts

Single base page `soccer_ratings/templates/index.html` contains the whole app shell inline: <head> (SEO meta, fonts, HTMX, style.css), brand header with logo SVG, breadcrumbs include, hero (H1 + subtitle + KPI stats + dark 'Quick view' card), continent/country/league selector row (HTMX), `#league-content` swap target, and the site footer (Top leagues / Continents / About + copyright with Insights/Admin links). `insights.html`, `admin.html`, `admin_login.html` are standalone pages that copy the same head/brand pattern (no template inheritance).

### `soccer_ratings/templates/index.html`

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#e11d2e">
  <meta name="author" content="ratings1x2">
  {% if selected_league_name %}
  {% set page_title = selected_league_name ~ " ratings & odds – ratings1x2" %}
  {% set page_description = "Home and away ratings, implied 1X2/DNB/O-U/BTTS odds for " ~ selected_league_name ~ "." %}
  {% else %}
  {% set page_title = "ratings1x2 — Soccer Ratings, Match Odds & League Analysis" %}
  {% set page_description = "Home and away soccer ratings by league. View implied 1X2, Draw No Bet (DNB), over/under, and both teams to score (BTTS) match odds based on historical performance." %}
  {% endif %}
  <title>{{ page_title }}</title>
  <meta name="description" content="{{ page_description }}">
  <link rel="canonical" href="{{ canonical_url }}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="ratings1x2">
  <meta property="og:title" content="{{ page_title }}">
  <meta property="og:description" content="{{ page_description }}">
  <meta property="og:url" content="{{ request.url }}">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="{{ page_title }}">
  <meta name="twitter:description" content="{{ page_description }}">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Barlow:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/static/style.css?v=2">
  <script src="https://unpkg.com/htmx.org@2.0.3" integrity="sha384-0895/pl2MU10Hqc6jd4RvrthNlDiE9U1tWmX7WRESftEDRosgxNsQG/Ze9YMRzHq" crossorigin="anonymous"></script>
  <style>
    .htmx-indicator { display: none; }
    .htmx-request .htmx-indicator { display: inline; }
    .htmx-request.htmx-indicator { display: inline; }
    #league-content { min-height: 40px; }
    #league-loading {
      display: none;
      padding: 32px 20px;
      color: var(--muted);
      font-size: 14px;
    }
    .htmx-request #league-loading { display: block; }
    .htmx-request #league-content > *:not(#league-loading) { opacity: 0.4; pointer-events: none; }
  </style>
  <!-- JSON-LD Structured Data -->
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": "WebSite",
    "name": "ratings1x2",
    "url": "{{ (request.base_url | string).rstrip('/') }}/",
    "description": "Home and away soccer ratings by league, with implied 1X2, DNB, over/under, and BTTS match odds.",
    "potentialAction": {
      "@type": "SearchAction",
      "target": "{{ (request.base_url | string).rstrip('/') }}/?q={search_term_string}",
      "query-input": "required name=search_term_string"
    }
  }
  </script>

  {% if selected_league_name %}
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": "SportsLeague",
    "name": "{{ selected_league_name }}",
    "url": "{{ request.url }}",
    "description": "Home and away ratings, implied 1X2/DNB/O-U/BTTS odds for {{ selected_league_name }}."
  }
  </script>
  {% endif %}

  {% if selected_country_name %}
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    "itemListElement": [
      {
        "@type": "ListItem",
        "position": 1,
        "name": "Home",
        "item": "{{ (request.base_url | string).rstrip('/') }}/"
      }
      {% set pos = 2 %}
      {% if selected_continent %}
      ,{
        "@type": "ListItem",
        "position": {{ pos }},
        "name": "{{ selected_continent }}",
        "item": "{{ (request.base_url | string).rstrip('/') ~ build_share_url(continent=selected_continent) }}"
      }
      {% set pos = pos + 1 %}
      {% endif %}
      ,{
        "@type": "ListItem",
        "position": {{ pos }},
        "name": "{{ selected_country_name }}",
        "item": "{{ (request.base_url | string).rstrip('/') ~ build_share_url(country=selected_country) }}"
      }
      {% if selected_league_name %}
      {% set pos = pos + 1 %}
      ,{
        "@type": "ListItem",
        "position": {{ pos }},
        "name": "{{ selected_league_name }}",
        "item": "{{ request.url }}"
      }
      {% endif %}
    ]
  }
  </script>
  {% endif %}
</head>
<body>
  <noscript>
    <div style="background: #fee2e2; color: #991b1b; padding: 12px; text-align: center; font-weight: 500; border-bottom: 1px solid #fca5a5; font-size: 14px; font-family: sans-serif;">
      JavaScript is disabled. ratings1x2 requires JavaScript for fully interactive comparison and backtesting, but all league ratings tables, statistics, and history updates are fully rendered below for search engines and offline viewing.
    </div>
  </noscript>
  <main class="shell">
    <header class="brand-header">
      <div class="brand-logo-container">
        <div class="brand-logo-row">
          <!-- Custom 1X2 Bar Chart SVG Icon -->
          <svg class="brand-chart-icon" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect x="4" y="16" width="6" height="12" rx="1.5" fill="url(#grad-1)"/>
            <rect x="13" y="6" width="6" height="22" rx="1.5" fill="url(#grad-x)"/>
            <rect x="22" y="11" width="6" height="17" rx="1.5" fill="url(#grad-2)"/>
            <defs>
              <linearGradient id="grad-1" x1="4" y1="16" x2="10" y2="28" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#ef233c" />
                <stop offset="100%" stop-color="#d90429" />
              </linearGradient>
              <linearGradient id="grad-x" x1="13" y1="6" x2="19" y2="28" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#94a3b8" />
                <stop offset="100%" stop-color="#475569" />
              </linearGradient>
              <linearGradient id="grad-2" x1="22" y1="11" x2="28" y2="28" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#0ea5e9" />
                <stop offset="100%" stop-color="#0284c7" />
              </linearGradient>
            </defs>
          </svg>
          <span class="brand-wordmark">ratings1x2</span>
        </div>
        <span class="brand-tagline">soccer match ratings</span>
      </div>
    </header>

    {% include "fragments/breadcrumbs.html" %}

    <section class="hero">
      <div class="hero-main">
        <div>
          <h1>Home and away ratings by league.</h1>
          <p class="subtitle">
            Choose a country and league, then compare venue splits side by side.
          </p>
        </div>
        <div class="metric-strip">
          <div class="metric">
            <span class="metric-label">Continents</span>
            <span class="metric-value">{{ continents | length }}</span>
          </div>
          <div class="metric">
            <span class="metric-label">Countries</span>
            <span class="metric-value">{{ total_countries }}</span>
          </div>
          <div class="metric">
            <span class="metric-label">Status</span>
            <span class="metric-value" id="status-metric">{% if league_url %}Live{% else %}Ready{% endif %}</span>
          </div>
        </div>
      </div>
      <aside class="hero-card">
        <strong>Quick View</strong>
        <p>
          Compare club strength at home versus away without leaving the dashboard.
        </p>
      </aside>
    </section>

    <section class="controls">
      <!-- Continent filter: reloads country options via HTMX -->
      <div class="control">
        <label for="continent">Continent</label>
        <select id="continent" name="continent"
          hx-get="/fragments/country-options"
          hx-trigger="change"
          hx-target="#country"
          hx-swap="innerHTML"
          hx-on:htmx:after-swap="resetLeagueContent()">
          <option value="">All Continents</option>
          {% for continent in continents %}
          <option value="{{ continent }}"{% if continent == selected_continent %} selected{% endif %}>{{ continent }}</option>
          {% endfor %}
        </select>
      </div>

      <!-- Country select: populated server-side on load, updated via HTMX on continent change -->
      <div class="control">
        <label for="country">Country</label>
        <select id="country" name="country_url"
          hx-get="/fragments/league-options"
          hx-trigger="change"
          hx-target="#league"
          hx-swap="innerHTML"
          hx-on:htmx:after-swap="resetLeagueContent()">
          {% include "fragments/country_options.html" %}
        </select>
      </div>

      <!-- League select: populated by HTMX when country changes, triggers full league content load -->
      <div class="control">
        <label for="league">League</label>
        <select id="league" name="league_url"
          hx-get="/fragments/league-content"
          hx-trigger="change"
          hx-include="#country"
          hx-target="#league-content"
          hx-swap="innerHTML"
          hx-indicator="#league-content">
          {% if leagues %}
          {% include "fragments/league_options.html" %}
          {% else %}
          <option value="">Select a country first</option>
          {% endif %}
        </select>
      </div>
    </section>

    <!-- League content: server-rendered when a shareable link selects a league, otherwise replaced by HTMX -->
    <div id="league-content">
      {% if league_url %}
      {% include "fragments/league_content.html" %}
      {% else %}
      <div id="league-loading">Loading league data&hellip;</div>
      <div class="history-cache" style="opacity:0.3;">
        <div class="history-cache-meta">Select a league to view history status.</div>
        <div class="history-cache-meta"></div>
      </div>
      <div class="league-stats" style="opacity:0.3;">
        <div class="league-stat"><strong>Matches</strong><span>-</span></div>
        <div class="league-stat"><strong>Avg Goals</strong><span>-</span></div>
        <div class="league-stat"><strong>Avg Home</strong><span>-</span></div>
        <div class="league-stat"><strong>Avg Away</strong><span>-</span></div>
        <div class="league-stat"><strong>Home Win %</strong><span>-</span></div>
        <div class="league-stat"><strong>Draw %</strong><span>-</span></div>
        <div class="league-stat"><strong>Away Win %</strong><span>-</span></div>
      </div>
      {% endif %}
    </div>
  </main>

  <footer class="app-footer">
    <div class="footer-grid">
      <div class="footer-section">
        <h3>Top Leagues</h3>
        <ul>
          <li><a href="/england/premier-league">Premier League</a></li>
          <li><a href="/spain/la-liga">La Liga</a></li>
          <li><a href="/germany/bundesliga">Bundesliga</a></li>
          <li><a href="/italy/serie-a">Serie A</a></li>
          <li><a href="/france/ligue-1">Ligue 1</a></li>
        </ul>
      </div>
      <div class="footer-section">
        <h3>Continents</h3>
        <ul>
          <li><a href="{{ build_share_url(continent='Europe') }}">Europe</a></li>
          <li><a href="{{ build_share_url(continent='Americas') }}">Americas</a></li>
          <li><a href="{{ build_share_url(continent='Asia') }}">Asia</a></li>
          <li><a href="{{ build_share_url(continent='Africa') }}">Africa</a></li>
          <li><a href="{{ build_share_url(continent='Oceania') }}">Oceania</a></li>
        </ul>
      </div>
      <div class="footer-section footer-about">
        <h3>About ratings1x2</h3>
        <p>
          ratings1x2 is a premium soccer analytics dashboard offering comprehensive home and away ratings for major leagues worldwide. We provide historical ratings, round-by-round fixture projections, and implied match odds (1X2, Draw No Bet, Over/Under, and Both Teams to Score) derived using Elo and decay calibration sweeps.
        </p>
      </div>
    </div>
    <div class="footer-bottom">
      <p>&copy; 2026 ratings1x2. All rights reserved. | <a href="/insights" class="market-meta">Insights</a> | <a href="/admin" class="market-meta">Admin</a></p>
    </div>
  </footer>

  <script src="/static/app.js?v=2"></script>
  <script>
    function resetLeagueContent() {
      const el = document.getElementById("league-content");
      if (el) el.innerHTML = "";
      document.getElementById("status-metric").textContent = "Ready";
    }

    document.getElementById("league").addEventListener("htmx:beforeRequest", function () {
      document.getElementById("status-metric").textContent = "Loading…";
    });
    document.getElementById("league").addEventListener("htmx:afterSettle", function () {
      document.getElementById("status-metric").textContent = "Live";
    });

    // Surface auth / rate-limit / server errors instead of failing silently.
    document.body.addEventListener("htmx:responseError", function (e) {
      const target = e.detail.target;
      if (!target) return;
      let message = "Request failed (" + e.detail.xhr.status + ")";
      try {
        const parsed = JSON.parse(e.detail.xhr.responseText);
        if (parsed && parsed.detail) message = parsed.detail;
      } catch (err) { /* non-JSON body, keep generic message */ }
      target.textContent = message;
    });
  </script>
</body>
</html>
```
