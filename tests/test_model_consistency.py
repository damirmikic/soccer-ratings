import math
import pathlib
import random
import unittest

from jinja2 import Environment, FileSystemLoader

from soccer_ratings.backtest import MARKET_WEIGHT_SWEEP, evaluate_match, run_league_backtest
from soccer_ratings.client import compare_teams_from_ratings
from soccer_ratings.metrics import brier_score, log_loss, ranked_probability_score, score_forecast
from soccer_ratings.odds import (
    apply_temperature,
    build_consistent_markets,
    build_score_grid,
    calculate_match_probabilities,
    calibrate_probabilities_with_history,
    grid_asian_handicap_probabilities,
    grid_outcome_probabilities,
    reweight_grid_to_outcomes,
    summarize_historical_match_context,
)


class MetricsTests(unittest.TestCase):
    def test_perfect_forecast_scores_zero(self) -> None:
        perfect = {"home": 1.0, "draw": 0.0, "away": 0.0}
        self.assertEqual(brier_score(perfect, "home"), 0.0)
        self.assertAlmostEqual(log_loss(perfect, "home"), 0.0)
        self.assertEqual(ranked_probability_score(perfect, "home"), 0.0)

    def test_uniform_forecast(self) -> None:
        uniform = {"home": 1 / 3, "draw": 1 / 3, "away": 1 / 3}
        self.assertAlmostEqual(log_loss(uniform, "draw"), math.log(3))
        self.assertAlmostEqual(brier_score(uniform, "home"), 2 / 3)

    def test_rps_rewards_near_misses(self) -> None:
        # Home won: putting the mass on draw beats putting it on away.
        near = {"home": 0.2, "draw": 0.6, "away": 0.2}
        far = {"home": 0.2, "draw": 0.2, "away": 0.6}
        self.assertLess(ranked_probability_score(near, "home"), ranked_probability_score(far, "home"))
        # Brier can't tell those apart.
        self.assertAlmostEqual(brier_score(near, "home"), brier_score(far, "home"))

    def test_log_loss_clipped_for_zero_probability(self) -> None:
        self.assertTrue(math.isfinite(log_loss({"home": 0.0, "draw": 0.5, "away": 0.5}, "home")))

    def test_score_forecast_keys(self) -> None:
        self.assertEqual(set(score_forecast({"home": 0.5, "draw": 0.3, "away": 0.2}, "away")), {"brier", "log_loss", "rps"})


class ScoreGridTests(unittest.TestCase):
    def test_grid_is_normalized(self) -> None:
        grid = build_score_grid(1.6, 1.1, rho=-0.13)
        self.assertAlmostEqual(sum(map(sum, grid)), 1.0, places=9)

    def test_negative_tau_cells_are_clamped(self) -> None:
        grid = build_score_grid(4.0, 0.3, rho=-0.35)  # 1 + lambda_home * rho < 0
        self.assertTrue(all(cell >= 0 for row in grid for cell in row))

    def test_reweight_hits_target_exactly(self) -> None:
        target = {"home": 0.41, "draw": 0.31, "away": 0.28}
        grid = reweight_grid_to_outcomes(build_score_grid(1.5, 1.2), target)
        for key, value in grid_outcome_probabilities(grid).items():
            self.assertAlmostEqual(value, target[key], places=9)

    def test_whole_line_handicap_excludes_push(self) -> None:
        grid = build_score_grid(1.8, 0.9)
        ah = grid_asian_handicap_probabilities(grid, -1.0)
        self.assertAlmostEqual(ah["home"] + ah["away"], 1.0, places=3)


RATINGS_HOME = [{"team": "Alpha", "rating": 1850.0}, {"team": "Beta", "rating": 1600.0}]
RATINGS_AWAY = [{"team": "Alpha", "rating": 1820.0}, {"team": "Beta", "rating": 1580.0}]


def _history(n: int = 120, seed: int = 4) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        rows.append(
            {
                "date": f"{1 + i % 28:02d}.{1 + (i // 28) % 12:02d}.23",
                "home_team": rng.choice(["Alpha", "Beta", "Gamma"]),
                "away_team": rng.choice(["Alpha", "Beta", "Gamma"]),
                "home_goals": rng.randint(0, 4),
                "away_goals": rng.randint(0, 3),
                "home_rating": rng.uniform(1550, 1900),
                "away_rating": rng.uniform(1550, 1900),
            }
        )
    return rows


class LivePricingConsistencyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.history = _history()
        self.params = {"rho": -0.2, "temperature": 0.9, "weight_scale": 1.2, "home_advantage": 30.0}
        self.result = compare_teams_from_ratings(
            RATINGS_HOME, RATINGS_AWAY, "Alpha", "Beta", margin_percent=0.0,
            historical_matches=self.history, tuning_params=self.params,
        )

    def test_1x2_unchanged_from_previous_pipeline(self) -> None:
        base = calculate_match_probabilities(1850.0, 1580.0, home_advantage=30.0, rho=-0.2)
        base = apply_temperature(base, 0.9)
        context = summarize_historical_match_context(self.history, target_rating_gap=270.0)
        expected = calibrate_probabilities_with_history(base, context, weight_scale=1.2)
        self.assertEqual(self.result["probabilities"], expected)
        self.assertEqual(self.result["base_probabilities"], base)

    def test_half_goal_handicap_equals_1x2(self) -> None:
        p = self.result["probabilities"]
        ah = self.result["ah_05_probabilities"]
        self.assertAlmostEqual(ah["home"], p["home"], places=3)
        self.assertAlmostEqual(ah["away"], p["draw"] + p["away"], places=3)

    def test_bigger_handicap_is_harder_to_cover(self) -> None:
        self.assertGreater(self.result["ah_05_probabilities"]["home"], self.result["ah_15_probabilities"]["home"])

    def test_goal_markets_are_valid_distributions(self) -> None:
        for key in ("total_goals_probabilities", "btts_probabilities", "ah_10_probabilities", "ah_15_probabilities"):
            self.assertAlmostEqual(sum(self.result[key].values()), 1.0, places=3, msg=key)

    def test_double_chance_prices_come_from_1x2(self) -> None:
        p = self.result["probabilities"]
        self.assertAlmostEqual(self.result["dc_probabilities"]["1X"], p["home"] + p["draw"], places=3)
        for key, prob in self.result["dc_probabilities"].items():
            self.assertGreater(self.result["dc_odds"][key], 1.0, key)
            self.assertAlmostEqual(self.result["dc_odds"][key], round(1 / prob, 2), places=2)

    def test_double_chance_margin_odds_shorter_than_fair(self) -> None:
        priced = compare_teams_from_ratings(
            RATINGS_HOME, RATINGS_AWAY, "Alpha", "Beta", margin_percent=5.0,
            historical_matches=self.history, tuning_params=self.params,
        )
        for key in ("1X", "X2", "12"):
            self.assertGreater(priced["market_dc_odds"][key], 1.0)
            self.assertLess(priced["market_dc_odds"][key], priced["dc_odds"][key])

    def test_expected_goals_match_reported_grid(self) -> None:
        markets = build_consistent_markets(
            self.result["goal_model_expected_goals"]["home"],
            self.result["goal_model_expected_goals"]["away"],
            self.result["probabilities"],
            rho=-0.2,
        )
        self.assertEqual(markets["expected_goals"], self.result["expected_goals"])
        self.assertEqual(markets["total_goals"], self.result["total_goals_probabilities"])


def _backtest_matches(n: int = 60, seed: int = 11) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        home, away = rng.uniform(1500, 1900), rng.uniform(1500, 1900)
        rows.append(
            {
                "date": f"{1 + i % 28:02d}.{1 + i // 28:02d}.23",
                "competition": "L1",
                "home_team": f"H{i}",
                "away_team": f"A{i}",
                "home_rating": home,
                "away_rating": away,
                "home_goals": rng.randint(0, 4),
                "away_goals": rng.randint(0, 3),
                "home_odds": round(rng.uniform(1.5, 3.5), 2),
                "draw_odds": round(rng.uniform(3.0, 4.0), 2),
                "away_odds": round(rng.uniform(2.0, 6.0), 2),
                "result": "",
            }
        )
    return rows


class WalkForwardBacktestTests(unittest.TestCase):
    def test_first_match_live_equals_recalibrated(self) -> None:
        result = run_league_backtest(_backtest_matches())
        first = min(result["matches"], key=lambda row: (row["date"][3:5], row["date"][:2]))
        self.assertEqual(first["history_sample_size"], 0)
        self.assertEqual(first["live_model_probabilities"], first["recalibrated_probabilities"])

    def test_future_results_do_not_change_past_predictions(self) -> None:
        matches = _backtest_matches()
        before = {row["home_team"]: row["live_model_probabilities"] for row in run_league_backtest(matches)["matches"]}
        # Rewrite the last month's results.
        changed = [dict(m, home_goals=0, away_goals=5) if m["date"].endswith(".03.23") else m for m in matches]
        after = {row["home_team"]: row["live_model_probabilities"] for row in run_league_backtest(changed)["matches"]}
        for match in matches:
            if not match["date"].endswith(".03.23"):
                self.assertEqual(before[match["home_team"]], after[match["home_team"]], match["date"])

    def test_history_is_used_once_available(self) -> None:
        result = run_league_backtest(_backtest_matches())
        later = [row for row in result["matches"] if row["history_sample_size"] > 20]
        self.assertTrue(later)
        self.assertTrue(any(row["live_model_probabilities"] != row["recalibrated_probabilities"] for row in later))

    def test_scoreboard_and_sweep(self) -> None:
        result = run_league_backtest(_backtest_matches())
        self.assertEqual([row["key"] for row in result["scoreboard"]], ["live", "blended", "recalibrated", "raw", "market"])
        for row in result["scoreboard"]:
            self.assertEqual({"brier", "log_loss", "rps"} <= set(row), True)
        sweep = result["market_weight_sweep"]
        self.assertEqual([entry["market_weight"] for entry in sweep], list(MARKET_WEIGHT_SWEEP))
        best = min(sweep, key=lambda entry: entry["log_loss"])
        self.assertEqual(result["best_market_weight"], best["market_weight"])
        self.assertEqual(sum(entry["is_best"] for entry in sweep), 1)
        # Weight 1.0 is the market itself.
        market = next(row for row in result["scoreboard"] if row["key"] == "market")
        self.assertAlmostEqual(sweep[-1]["log_loss"], market["log_loss"], places=3)

    def test_blend_is_built_on_live_model(self) -> None:
        context = {"effective_sample_size": 50, "draw_rate": 0.4, "home_share_non_draw": 0.4, "sample_size": 50}
        match = _backtest_matches(1)[0]
        with_history = evaluate_match(match, history_context=context, market_weight=0.0)
        self.assertEqual(with_history["model_probabilities"]["draw"], with_history["live_model_probabilities"]["draw"])
        self.assertNotEqual(with_history["live_model_probabilities"], with_history["recalibrated_probabilities"])

    def test_template_renders_new_sections(self) -> None:
        result = run_league_backtest(_backtest_matches())
        result["history_source"] = "postgres"
        templates = pathlib.Path(__file__).resolve().parent.parent / "soccer_ratings" / "templates"
        html = Environment(loader=FileSystemLoader(str(templates))).get_template(
            "fragments/backtest_result.html"
        ).render(b=result)
        self.assertIn("Forecast scoreboard", html)
        self.assertIn("Log-loss", html)
        self.assertIn("Best weight by log-loss", html)


if __name__ == "__main__":
    unittest.main()
