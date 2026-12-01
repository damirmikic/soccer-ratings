# Extractable components

## SiteHeader
- Source: `soccer_ratings/templates/index.html` (brand block)
- Category: layout
- Description: ratings1x2 logo (three 1/X/2 bars) + "Soccer match ratings" tagline
- Extractable props: none
- Hardcoded: logo SVG, wordmark, tagline

## Breadcrumbs
- Source: `soccer_ratings/templates/fragments/breadcrumbs.html`
- Category: layout
- Description: Home / Continent / Country / League trail
- Extractable props: items (list), current (string)

## SiteFooter
- Source: `soccer_ratings/templates/index.html` (footer)
- Category: layout
- Description: Top leagues, Continents, About text, copyright + Insights/Admin links
- Extractable props: none

## LeagueSelector
- Source: `soccer_ratings/templates/index.html` (`.controls`)
- Category: basic
- Description: Continent / Country / League labelled selects (HTMX cascading)
- Extractable props: continent, country, league (selected values)

## StatTile
- Source: `.stat` / `.league-stat` in `index.html`, `league_content.html`
- Category: basic
- Description: Small uppercase label + large value KPI tile
- Extractable props: label, value

## TabBar
- Source: `league_content.html` (`.tabs` / `.tab-btn`)
- Category: basic
- Description: Single Match / Multi Match / Backtest pill tabs, active = red gradient
- Extractable props: activeTab ("single" | "multi" | "backtest")

## RatingsTable
- Source: `league_content.html` (Home Ratings / Away Ratings panels)
- Category: basic
- Description: Panel with title, team count, sortable Rank/Team/Rating table
- Extractable props: title, teamCount, highlightedTeam

## OddsCard
- Source: `soccer_ratings/templates/fragments/comparison.html`
- Category: basic
- Description: Market block (1X2 / DNB / DC / O-U / BTTS / AH) showing probability, fair odds and margin odds
- Extractable props: market, selections
