"""Proper scoring rules for 1X2 probability forecasts.

All three are "lower is better" and are averaged per match:

- Brier: squared error summed over the three outcomes (0 = perfect, 2 = worst).
- Log-loss: -ln(p assigned to what happened). Punishes confident misses
  much harder than Brier, which is what you want when the probabilities are
  turned into prices — quoting 1.05 on something that loses is a disaster
  Brier barely notices.
- RPS (ranked probability score): treats outcomes as ordered
  home < draw < away, so predicting a draw when the home side won is
  scored as "closer" than predicting an away win. The standard metric in
  football forecasting literature.
"""
from __future__ import annotations

import math

OUTCOMES = ("home", "draw", "away")
LOG_LOSS_EPSILON = 1e-6
METRICS = ("brier", "log_loss", "rps")


def brier_score(probabilities: dict[str, float], outcome: str) -> float:
    return sum(
        (float(probabilities.get(key, 0.0)) - (1.0 if key == outcome else 0.0)) ** 2
        for key in OUTCOMES
    )


def log_loss(probabilities: dict[str, float], outcome: str) -> float:
    probability = float(probabilities.get(outcome, 0.0))
    return -math.log(min(1.0, max(LOG_LOSS_EPSILON, probability)))


def ranked_probability_score(probabilities: dict[str, float], outcome: str) -> float:
    cumulative_forecast = 0.0
    cumulative_observed = 0.0
    total = 0.0
    for key in OUTCOMES[:-1]:
        cumulative_forecast += float(probabilities.get(key, 0.0))
        cumulative_observed += 1.0 if key == outcome else 0.0
        total += (cumulative_forecast - cumulative_observed) ** 2
    return total / (len(OUTCOMES) - 1)


def score_forecast(probabilities: dict[str, float], outcome: str) -> dict[str, float]:
    return {
        "brier": round(brier_score(probabilities, outcome), 4),
        "log_loss": round(log_loss(probabilities, outcome), 4),
        "rps": round(ranked_probability_score(probabilities, outcome), 4),
    }


def average_scores(rows: list[dict[str, float]]) -> dict[str, float] | None:
    if not rows:
        return None
    return {
        metric: round(sum(row[metric] for row in rows) / len(rows), 4)
        for metric in METRICS
    }
