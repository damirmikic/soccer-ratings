import random
import time
import unittest

from soccer_ratings.matchkeys import chronological_key
from soccer_ratings.odds import summarize_historical_match_context
from soccer_ratings.walkforward import walk_forward_history_contexts


def _random_matches(n: int, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    matches = []
    for i in range(n):
        day = 1 + (i // 5) % 28
        month = 1 + (i // 140) % 12
        year = 20 + i // 1680
        matches.append(
            {
                "date": f"{day:02d}.{month:02d}.{year:02d}",
                "home_team": f"T{rng.randint(0, 19)}",
                "away_team": f"T{rng.randint(0, 19)}",
                "home_goals": rng.randint(0, 4),
                "away_goals": rng.randint(0, 3),
                # Coarse ratings so equal gaps (shared Fenwick slots) occur.
                "home_rating": float(rng.randrange(1400, 1800, 25)),
                "away_rating": float(rng.randrange(1400, 1800, 25)),
            }
        )
    rng.shuffle(matches)
    return matches


class WalkForwardContextTests(unittest.TestCase):
    def test_matches_brute_force_summary(self) -> None:
        matches = _random_matches(400)
        # Unplayed fixture and a row without ratings mixed in.
        matches.append({"date": "15.06.21", "home_rating": 1500.0, "away_rating": 1600.0, "home_goals": None, "away_goals": None})
        matches.append({"date": "16.06.21", "home_rating": None, "away_rating": None, "home_goals": 1, "away_goals": 0})
        fast = walk_forward_history_contexts(matches)

        for index, match in enumerate(matches):
            if match.get("home_rating") is None:
                self.assertIsNone(fast[index])
                continue
            key = chronological_key(match["date"])
            prior = [m for m in matches if chronological_key(m.get("date")) < key]
            gap = match["home_rating"] - match["away_rating"]
            slow = summarize_historical_match_context(prior, target_rating_gap=gap)
            if slow is None:
                self.assertIsNone(fast[index], index)
                continue
            self.assertIsNotNone(fast[index], index)
            for field in ("draw_rate", "home_share_non_draw"):
                self.assertAlmostEqual(fast[index][field], slow[field], places=4, msg=(index, field))
            self.assertAlmostEqual(
                fast[index]["effective_sample_size"], slow["effective_sample_size"], places=1, msg=index
            )

    def test_same_day_matches_do_not_see_each_other(self) -> None:
        matches = [
            {"date": "01.01.24", "home_rating": 1500.0, "away_rating": 1500.0, "home_goals": 1, "away_goals": 1},
            {"date": "01.01.24", "home_rating": 1500.0, "away_rating": 1500.0, "home_goals": 2, "away_goals": 0},
            {"date": "02.01.24", "home_rating": 1500.0, "away_rating": 1500.0, "home_goals": 0, "away_goals": 0},
        ]
        contexts = walk_forward_history_contexts(matches)
        self.assertIsNone(contexts[0])
        self.assertIsNone(contexts[1])
        self.assertEqual(contexts[2]["sample_size"], 2)
        self.assertEqual(contexts[2]["draw_rate"], 0.5)

    def test_large_league_is_fast(self) -> None:
        matches = _random_matches(4000, seed=3)
        started = time.perf_counter()
        walk_forward_history_contexts(matches)
        self.assertLess(time.perf_counter() - started, 3.0)


if __name__ == "__main__":
    unittest.main()
