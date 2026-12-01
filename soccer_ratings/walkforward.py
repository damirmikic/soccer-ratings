"""Fast leak-free replay of the league-history context.

The live dashboard calibrates each 1X2 with
odds.summarize_historical_match_context: every past league match weighted
by exp(-|gap_i - gap| / bandwidth), where gap is the home-minus-away
rating difference. Scoring that pipeline honestly means rebuilding the
context for every match from only the matches *before* it — calling the
O(n) summary n times is O(n^2), ~20s for a 3,000-match league, too slow
for a web request.

The kernel splits at the target gap g:
    exp(-|x - g| / b) = exp(-g/b) * exp(x/b)    for x <= g
                      = exp(g/b)  * exp(-x/b)   for x >  g
so with every match's gap known up front, two Fenwick (binary indexed)
trees over gap rank — one accumulating exp(x/b)-weighted counts, one
exp(-x/b)-weighted — answer each query in O(log n) as matches are added in
date order. Output is numerically the same as the O(n) summary (verified
in tests/test_walkforward.py).
"""
from __future__ import annotations

import bisect
import math

from .matchkeys import chronological_key

# Indices into each Fenwick node's accumulator.
_TOTAL, _DRAWS, _HOME_NON_DRAW, _NON_DRAW = range(4)


class _Fenwick:
    def __init__(self, size: int) -> None:
        self._size = size
        self._tree = [[0.0, 0.0, 0.0, 0.0] for _ in range(size + 1)]

    def add(self, index: int, values: tuple[float, float, float, float]) -> None:
        i = index + 1
        while i <= self._size:
            node = self._tree[i]
            for k in range(4):
                node[k] += values[k]
            i += i & -i

    def prefix(self, count: int) -> list[float]:
        """Sum of the first `count` positions."""
        result = [0.0, 0.0, 0.0, 0.0]
        i = count
        while i > 0:
            node = self._tree[i]
            for k in range(4):
                result[k] += node[k]
            i -= i & -i
        return result


def _is_completed_with_ratings(match: dict) -> bool:
    return (
        match.get("home_goals") is not None
        and match.get("away_goals") is not None
        and match.get("home_rating") is not None
        and match.get("away_rating") is not None
    )


def walk_forward_history_contexts(
    matches: list[dict],
    bandwidth: float = 120.0,
) -> list[dict | None]:
    """For each match (in the given order's positions), the history context
    built from matches played on strictly earlier dates — the fields
    odds.calibrate_probabilities_with_history reads (draw_rate,
    home_share_non_draw, effective_sample_size), computed exactly as
    summarize_historical_match_context would without a target date (which
    is how the live dashboard calls it).

    Same-day matches never see each other's results. Matches without a
    rating get None.
    """
    gaps = [
        float(m["home_rating"]) - float(m["away_rating"]) if _is_completed_with_ratings(m) else None
        for m in matches
    ]
    sorted_gaps = sorted(g for g in gaps if g is not None)
    size = len(sorted_gaps)
    # Center the exponent so exp() stays well inside double range.
    center = sorted_gaps[size // 2] if size else 0.0
    below = _Fenwick(size)  # weighted by exp((x - c)/b), queried for x <= g
    above = _Fenwick(size)  # weighted by exp(-(x - c)/b), queried for x > g

    order = sorted(range(len(matches)), key=lambda i: chronological_key(matches[i].get("date")))
    contexts: list[dict | None] = [None] * len(matches)
    inserted = 0
    used_slots: dict[float, int] = {}

    position = 0
    while position < len(order):
        # One date at a time: query everything on this date, then insert it.
        date_key = chronological_key(matches[order[position]].get("date"))
        group_end = position
        while group_end < len(order) and chronological_key(matches[order[group_end]].get("date")) == date_key:
            group_end += 1
        group = order[position:group_end]

        for i in group:
            match = matches[i]
            # Unplayed fixtures still get a context (that's how an upcoming
            # match is priced); only a missing rating rules a row out.
            if inserted == 0 or match.get("home_rating") is None or match.get("away_rating") is None:
                continue
            g = float(match["home_rating"]) - float(match["away_rating"])
            split = bisect.bisect_right(sorted_gaps, g)
            low = below.prefix(split)
            high_all = above.prefix(size)
            high_le = above.prefix(split)
            scale_low = math.exp(-(g - center) / bandwidth)
            scale_high = math.exp((g - center) / bandwidth)
            sums = [
                low[k] * scale_low + (high_all[k] - high_le[k]) * scale_high
                for k in range(4)
            ]
            total = sums[_TOTAL]
            if total <= 0:
                contexts[i] = None
                continue
            contexts[i] = {
                "sample_size": inserted,
                "effective_sample_size": min(inserted, round(total, 2)),
                "draw_rate": round(sums[_DRAWS] / total, 4),
                "home_share_non_draw": round(
                    sums[_HOME_NON_DRAW] / sums[_NON_DRAW] if sums[_NON_DRAW] > 0 else 0.5, 4
                ),
            }

        for i in group:
            g = gaps[i]
            if g is None:
                continue
            # Equal gaps share a sorted value; give each its own slot.
            first = bisect.bisect_left(sorted_gaps, g)
            slot = first + used_slots.get(g, 0)
            used_slots[g] = used_slots.get(g, 0) + 1
            home_goals = int(matches[i]["home_goals"])
            away_goals = int(matches[i]["away_goals"])
            is_draw = 1.0 if home_goals == away_goals else 0.0
            home_win = 1.0 if home_goals > away_goals else 0.0
            flags = (1.0, is_draw, home_win, 1.0 - is_draw)
            w_below = math.exp((g - center) / bandwidth)
            w_above = math.exp(-(g - center) / bandwidth)
            below.add(slot, tuple(f * w_below for f in flags))
            above.add(slot, tuple(f * w_above for f in flags))
            inserted += 1

        position = group_end

    return contexts
