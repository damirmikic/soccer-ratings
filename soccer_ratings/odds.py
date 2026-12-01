from __future__ import annotations

from datetime import date, datetime
import math

DEFAULT_RHO = -0.13
DEFAULT_MAX_GOALS = 10
DEFAULT_MARKET_WEIGHT = 0.7

# _base_expected_goals's rating->goals curve: lambda = scale * exp(+-gap / rate).
# These defaults are chosen to match the *old* linear-with-hard-caps curve's
# value and slope at gap=0 (home 1.42, away 1.08, with slopes 1/550 and
# -1/700) so a league with no fitted curve yet behaves the same as before at
# an even matchup — but grows/decays smoothly instead of hitting a wall at
# home=3.2/away=0.30, which is what compressed favorites and inflated draws
# at mismatches (see soccer_ratings.tuning.fit_league_model, which fits
# these four numbers per league via Poisson likelihood on real scorelines).
DEFAULT_HOME_GOAL_SCALE = 1.42
DEFAULT_HOME_GOAL_RATE = 781.0
DEFAULT_AWAY_GOAL_SCALE = 1.08
DEFAULT_AWAY_GOAL_RATE = 756.0

# Numerical safety net only, not the shaping mechanism — a real Premier
# League favorite/longshot gap should never get near these; they exist so a
# pathological rating gap (bad data, an unfit curve) can't send lambda to
# zero or to a value math.exp/math.factorial can't handle.
GOAL_LAMBDA_MIN = 0.05
GOAL_LAMBDA_MAX = 6.5

# Temperature scaling (see apply_temperature): 1.0 leaves the model's
# probabilities untouched.
DEFAULT_TEMPERATURE = 1.0

OUTCOMES = ("home", "draw", "away")


def parse_date(value) -> date | None:
    if isinstance(value, date):
        if isinstance(value, datetime):
            return value.date()
        return value
    if not isinstance(value, str):
        return None
    value = value.strip()
    for fmt in ("%d.%m.%y", "%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def probability_to_decimal_odds(probability: float) -> float:
    if probability <= 0:
        return 0.0
    return round(1.0 / probability, 2)


def _base_expected_goals(
    home_rating: float,
    away_rating: float,
    home_advantage: float = 0.0,
    *,
    home_goal_scale: float = DEFAULT_HOME_GOAL_SCALE,
    home_goal_rate: float = DEFAULT_HOME_GOAL_RATE,
    away_goal_scale: float = DEFAULT_AWAY_GOAL_SCALE,
    away_goal_rate: float = DEFAULT_AWAY_GOAL_RATE,
) -> tuple[float, float]:
    """Map a rating gap onto expected goals, ratings-only (no history blended
    in). This is the same mapping estimate_expected_goals uses before any
    historical/team-goal context is blended in, and it's what
    calculate_match_probabilities builds its score grid from — sharing this
    helper is what keeps the 1X2 market consistent with totals/BTTS/AH,
    which are all derived from the same expected goals.

    The curve is exponential (lambda = scale * exp(+-gap / rate)) rather
    than linear-with-hard-caps: a fixed ceiling on home goals and floor on
    away goals meant a big favorite's win probability could never climb
    past where the cap saturated, no matter how lopsided the real rating
    gap — which is exactly where the model's calibration was worst (see the
    backtest calibration tables: 70-80% predicted landing at 80-90%+
    actual). The exponential form has no such wall; home_goal_scale/rate and
    away_goal_scale/rate are fit per league by
    soccer_ratings.tuning.fit_league_model and read from tuning_params the
    same way home_advantage and rho already are, so an untuned league keeps
    today's shape via the module defaults above.
    """
    rating_gap = home_rating - away_rating + home_advantage
    home_goals = home_goal_scale * math.exp(rating_gap / home_goal_rate)
    away_goals = away_goal_scale * math.exp(-rating_gap / away_goal_rate)
    home_goals = min(GOAL_LAMBDA_MAX, max(GOAL_LAMBDA_MIN, home_goals))
    away_goals = min(GOAL_LAMBDA_MAX, max(GOAL_LAMBDA_MIN, away_goals))
    return home_goals, away_goals


def _dixon_coles_tau(
    home_goals: int,
    away_goals: int,
    lambda_home: float,
    lambda_away: float,
    rho: float,
) -> float:
    """Dixon-Coles (1997) low-score correction, reweighting the four cells
    where independent home/away goals are known to misprice real matches
    relative to the raw Poisson product.
    """
    if home_goals == 0 and away_goals == 0:
        return 1.0 - (lambda_home * lambda_away * rho)
    if home_goals == 0 and away_goals == 1:
        return 1.0 + (lambda_home * rho)
    if home_goals == 1 and away_goals == 0:
        return 1.0 + (lambda_away * rho)
    if home_goals == 1 and away_goals == 1:
        return 1.0 - rho
    return 1.0


def calculate_match_probabilities(
    home_rating: float,
    away_rating: float,
    home_advantage: float = 0.0,
    rho: float = DEFAULT_RHO,
    max_goals: int = DEFAULT_MAX_GOALS,
    *,
    home_goal_scale: float = DEFAULT_HOME_GOAL_SCALE,
    home_goal_rate: float = DEFAULT_HOME_GOAL_RATE,
    away_goal_scale: float = DEFAULT_AWAY_GOAL_SCALE,
    away_goal_rate: float = DEFAULT_AWAY_GOAL_RATE,
) -> dict[str, float]:
    """Derive 1X2 probabilities from a bivariate-Poisson score grid.

    Expected goals come from _base_expected_goals — the same ratings-only
    mapping used for the totals/BTTS/Asian-handicap markets — so the
    moneyline is priced consistently with those markets instead of off a
    separate hand-tuned curve. Draws fall out of the grid itself (they're
    highest when both expected-goal totals are low, and shrink as either
    side's goal expectation grows), with the Dixon-Coles rho term applying
    a further correction at the four low-score cells; soccer_ratings.tuning
    fits rho, and the four home/away_goal_scale/rate curve parameters, per
    league against real history.
    """
    lambda_home, lambda_away = _base_expected_goals(
        home_rating,
        away_rating,
        home_advantage,
        home_goal_scale=home_goal_scale,
        home_goal_rate=home_goal_rate,
        away_goal_scale=away_goal_scale,
        away_goal_rate=away_goal_rate,
    )
    grid = build_score_grid(lambda_home, lambda_away, rho=rho, max_goals=max_goals)
    return {key: round(value, 4) for key, value in grid_outcome_probabilities(grid).items()}


# ---------------------------------------------------------------------------
# Score grid: one joint distribution over scorelines that every market is
# read from, so 1X2, double chance, DNB, Asian handicap, totals and BTTS can
# never disagree with each other.
# ---------------------------------------------------------------------------


def build_score_grid(
    lambda_home: float,
    lambda_away: float,
    rho: float = DEFAULT_RHO,
    max_goals: int = DEFAULT_MAX_GOALS,
) -> list[list[float]]:
    """Normalized Dixon-Coles scoreline grid: grid[h][a] = P(home h, away a).

    Cells are clamped at zero before normalizing: the Dixon-Coles tau for
    0-1/1-0 goes negative when |rho| * lambda > 1, which a strongly
    negative fitted rho plus a big favorite can reach.
    """
    lambda_home = min(GOAL_LAMBDA_MAX, max(GOAL_LAMBDA_MIN, float(lambda_home)))
    lambda_away = min(GOAL_LAMBDA_MAX, max(GOAL_LAMBDA_MIN, float(lambda_away)))
    home_pmf = [_poisson_probability(goals, lambda_home) for goals in range(max_goals + 1)]
    away_pmf = [_poisson_probability(goals, lambda_away) for goals in range(max_goals + 1)]
    grid = [
        [
            max(0.0, p_home * p_away * _dixon_coles_tau(h, a, lambda_home, lambda_away, rho))
            for a, p_away in enumerate(away_pmf)
        ]
        for h, p_home in enumerate(home_pmf)
    ]
    total = sum(sum(row) for row in grid)
    if total <= 0:
        return grid
    return [[cell / total for cell in row] for row in grid]


def _cell_outcome(home_goals: int, away_goals: int) -> str:
    if home_goals > away_goals:
        return "home"
    if home_goals == away_goals:
        return "draw"
    return "away"


def grid_outcome_probabilities(grid: list[list[float]]) -> dict[str, float]:
    totals = {"home": 0.0, "draw": 0.0, "away": 0.0}
    for h, row in enumerate(grid):
        for a, cell in enumerate(row):
            totals[_cell_outcome(h, a)] += cell
    mass = sum(totals.values())
    if mass <= 0:
        return {key: 0.0 for key in OUTCOMES}
    return {key: value / mass for key, value in totals.items()}


def reweight_grid_to_outcomes(
    grid: list[list[float]], target: dict[str, float]
) -> list[list[float]]:
    """Scale every home-win / draw / away-win cell by one factor per outcome
    so the grid's 1X2 marginals equal `target` exactly.

    This is how the history-calibrated 1X2 (which is what the model has
    actually been tuned and backtested on) is pushed into the scoreline
    distribution: within each outcome the relative scoreline shape from the
    goal model is kept, so e.g. extra draw probability lands on 0-0/1-1 in
    the proportions the goal model implies, and the totals/BTTS/handicap
    markets move with it instead of being priced off a different view.
    """
    current = grid_outcome_probabilities(grid)
    factors = {
        key: (float(target.get(key, 0.0)) / current[key]) if current[key] > 1e-12 else 0.0
        for key in OUTCOMES
    }
    reweighted = [
        [cell * factors[_cell_outcome(h, a)] for a, cell in enumerate(row)]
        for h, row in enumerate(grid)
    ]
    total = sum(sum(row) for row in reweighted)
    if total <= 0:
        return grid
    return [[cell / total for cell in row] for row in reweighted]


def grid_expected_goals(grid: list[list[float]]) -> dict[str, float]:
    home = sum(h * cell for h, row in enumerate(grid) for cell in row)
    away = sum(a * cell for row in grid for a, cell in enumerate(row))
    return {"home": round(home, 3), "away": round(away, 3), "total": round(home + away, 3)}


def grid_total_goals_probabilities(grid: list[list[float]], line: float = 2.5) -> dict[str, float]:
    """Over/under `line`; on a whole-number line the push is excluded and
    the remaining two outcomes renormalized (how the bet actually settles)."""
    over = under = 0.0
    for h, row in enumerate(grid):
        for a, cell in enumerate(row):
            if h + a > line:
                over += cell
            elif h + a < line:
                under += cell
    settled = over + under
    if settled <= 0:
        return {"over": 0.0, "under": 0.0}
    return {"over": round(over / settled, 4), "under": round(under / settled, 4)}


def grid_btts_probabilities(grid: list[list[float]]) -> dict[str, float]:
    yes = sum(cell for h, row in enumerate(grid) for a, cell in enumerate(row) if h > 0 and a > 0)
    yes = min(1.0, max(0.0, yes))
    return {"yes": round(yes, 4), "no": round(1.0 - yes, 4)}


def grid_asian_handicap_probabilities(grid: list[list[float]], line: float) -> dict[str, float]:
    """Home side's handicap `line` (e.g. -0.5, -1.0, -1.5). Whole lines can
    push; the push is excluded and the two settling sides renormalized."""
    home = away = 0.0
    for h, row in enumerate(grid):
        for a, cell in enumerate(row):
            margin = h - a + line
            if margin > 0:
                home += cell
            elif margin < 0:
                away += cell
    settled = home + away
    if settled <= 0:
        return {"home": 0.0, "away": 0.0}
    return {"home": round(home / settled, 4), "away": round(away / settled, 4)}


def build_consistent_markets(
    expected_home_goals: float,
    expected_away_goals: float,
    outcome_probabilities: dict[str, float],
    *,
    rho: float = DEFAULT_RHO,
    total_goals_line: float = 2.5,
    handicap_lines: tuple[float, ...] = (-0.5, -1.0, -1.5),
) -> dict:
    """Every derived market from a single scoreline grid.

    The grid starts from the goal model's expected goals (ratings blended
    with league/team scoring history — the best view of *how many* goals)
    and is then reweighted so its 1X2 equals `outcome_probabilities` (the
    calibrated 1X2 — the best view of *who wins*). Totals, BTTS and the
    handicap lines are all read off that one grid.
    """
    grid = build_score_grid(expected_home_goals, expected_away_goals, rho=rho)
    grid = reweight_grid_to_outcomes(grid, outcome_probabilities)
    return {
        "expected_goals": grid_expected_goals(grid),
        "total_goals": grid_total_goals_probabilities(grid, total_goals_line),
        "btts": grid_btts_probabilities(grid),
        "asian_handicap": {line: grid_asian_handicap_probabilities(grid, line) for line in handicap_lines},
    }


def resolve_tuning_params(tuning_params: dict[str, float] | None) -> dict[str, float]:
    """A league's fitted parameters with module defaults filled in — the one
    place the live dashboard, the backtest and the tuning code read them."""
    params = tuning_params or {}
    return {
        "home_advantage": float(params.get("home_advantage") or 0.0),
        "rho": float(params["rho"]) if params.get("rho") is not None else DEFAULT_RHO,
        "weight_scale": float(params.get("weight_scale") if params.get("weight_scale") is not None else 1.5),
        "decay_half_life_days": float(params.get("decay_half_life_days") or 182.5),
        "home_goal_scale": float(params.get("home_goal_scale") or DEFAULT_HOME_GOAL_SCALE),
        "home_goal_rate": float(params.get("home_goal_rate") or DEFAULT_HOME_GOAL_RATE),
        "away_goal_scale": float(params.get("away_goal_scale") or DEFAULT_AWAY_GOAL_SCALE),
        "away_goal_rate": float(params.get("away_goal_rate") or DEFAULT_AWAY_GOAL_RATE),
        "temperature": float(params.get("temperature") or DEFAULT_TEMPERATURE),
    }


def live_outcome_probabilities(
    home_rating: float,
    away_rating: float,
    historical_context: dict[str, float] | None,
    params: dict[str, float],
) -> tuple[dict[str, float], dict[str, float]]:
    """The dashboard's 1X2 pipeline: ratings -> score grid -> temperature ->
    league-history calibration. Returns (after-temperature, final).

    Shared by soccer_ratings.client (live pricing) and
    soccer_ratings.backtest (walk-forward replay), so what is scored is
    exactly what users see.
    """
    base = calculate_match_probabilities(
        float(home_rating),
        float(away_rating),
        home_advantage=params["home_advantage"],
        rho=params["rho"],
        home_goal_scale=params["home_goal_scale"],
        home_goal_rate=params["home_goal_rate"],
        away_goal_scale=params["away_goal_scale"],
        away_goal_rate=params["away_goal_rate"],
    )
    base = apply_temperature(base, params["temperature"])
    final = calibrate_probabilities_with_history(base, historical_context, weight_scale=params["weight_scale"])
    return base, final


def build_odds_from_probabilities(probabilities: dict[str, float]) -> dict[str, float]:
    return {
        key: probability_to_decimal_odds(value) for key, value in probabilities.items()
    }


def build_match_odds(
    home_rating: float,
    away_rating: float,
    home_advantage: float = 0.0,
    rho: float = DEFAULT_RHO,
    *,
    home_goal_scale: float = DEFAULT_HOME_GOAL_SCALE,
    home_goal_rate: float = DEFAULT_HOME_GOAL_RATE,
    away_goal_scale: float = DEFAULT_AWAY_GOAL_SCALE,
    away_goal_rate: float = DEFAULT_AWAY_GOAL_RATE,
) -> dict[str, float]:
    probabilities = calculate_match_probabilities(
        home_rating,
        away_rating,
        home_advantage=home_advantage,
        rho=rho,
        home_goal_scale=home_goal_scale,
        home_goal_rate=home_goal_rate,
        away_goal_scale=away_goal_scale,
        away_goal_rate=away_goal_rate,
    )
    return build_odds_from_probabilities(probabilities)


def calculate_dnb_probabilities(probabilities: dict[str, float]) -> dict[str, float]:
    non_draw_probability = probabilities["home"] + probabilities["away"]
    if non_draw_probability <= 0:
        return {"home": 0.0, "away": 0.0}

    return {
        "home": round(probabilities["home"] / non_draw_probability, 4),
        "away": round(probabilities["away"] / non_draw_probability, 4),
    }


def build_dnb_odds(
    home_rating: float,
    away_rating: float,
    home_advantage: float = 0.0,
    rho: float = DEFAULT_RHO,
    *,
    home_goal_scale: float = DEFAULT_HOME_GOAL_SCALE,
    home_goal_rate: float = DEFAULT_HOME_GOAL_RATE,
    away_goal_scale: float = DEFAULT_AWAY_GOAL_SCALE,
    away_goal_rate: float = DEFAULT_AWAY_GOAL_RATE,
) -> dict[str, float]:
    dnb_probabilities = calculate_dnb_probabilities(
        calculate_match_probabilities(
            home_rating,
            away_rating,
            home_advantage=home_advantage,
            rho=rho,
            home_goal_scale=home_goal_scale,
            home_goal_rate=home_goal_rate,
            away_goal_scale=away_goal_scale,
            away_goal_rate=away_goal_rate,
        )
    )
    return build_odds_from_probabilities(dnb_probabilities)


def estimate_expected_goals(
    home_rating: float,
    away_rating: float,
    historical_context: dict[str, float] | None = None,
    team_goal_context: dict[str, float] | None = None,
    home_advantage: float = 0.0,
    *,
    home_goal_scale: float = DEFAULT_HOME_GOAL_SCALE,
    home_goal_rate: float = DEFAULT_HOME_GOAL_RATE,
    away_goal_scale: float = DEFAULT_AWAY_GOAL_SCALE,
    away_goal_rate: float = DEFAULT_AWAY_GOAL_RATE,
) -> dict[str, float]:
    base_home_goals, base_away_goals = _base_expected_goals(
        home_rating,
        away_rating,
        home_advantage,
        home_goal_scale=home_goal_scale,
        home_goal_rate=home_goal_rate,
        away_goal_scale=away_goal_scale,
        away_goal_rate=away_goal_rate,
    )

    if historical_context:
        effective_sample_size = float(historical_context.get("effective_sample_size", 0.0))
        goal_weight = min(0.45, effective_sample_size / 24.0 * 0.45)
        base_home_goals = _blend(
            base_home_goals,
            float(historical_context["expected_home_goals"]),
            goal_weight,
        )
        base_away_goals = _blend(
            base_away_goals,
            float(historical_context["expected_away_goals"]),
            goal_weight,
        )

    if team_goal_context:
        home_team_samples = float(team_goal_context.get("home_team_home_sample", 0.0))
        away_team_samples = float(team_goal_context.get("away_team_away_sample", 0.0))
        team_weight = min(0.5, (home_team_samples + away_team_samples) / 24.0 * 0.5)

        home_team_attack_view = (
            float(team_goal_context["home_team_home_scored"])
            + float(team_goal_context["away_team_away_conceded"])
        ) / 2.0
        away_team_attack_view = (
            float(team_goal_context["away_team_away_scored"])
            + float(team_goal_context["home_team_home_conceded"])
        ) / 2.0

        base_home_goals = _blend(base_home_goals, home_team_attack_view, team_weight)
        base_away_goals = _blend(base_away_goals, away_team_attack_view, team_weight)

    return {
        "home": round(base_home_goals, 3),
        "away": round(base_away_goals, 3),
        "total": round(base_home_goals + base_away_goals, 3),
    }


def calculate_total_goals_probabilities(
    expected_home_goals: float,
    expected_away_goals: float,
    line: float = 2.5,
) -> dict[str, float]:
    threshold = int(line + 0.5)
    total_lambda = max(0.0, expected_home_goals + expected_away_goals)
    under_probability = sum(_poisson_probability(k, total_lambda) for k in range(threshold))
    over_probability = max(0.0, 1.0 - under_probability)
    return {
        "over": round(over_probability, 4),
        "under": round(under_probability, 4),
    }


def calculate_btts_probabilities(
    expected_home_goals: float,
    expected_away_goals: float,
) -> dict[str, float]:
    home_zero = math.exp(-max(0.0, expected_home_goals))
    away_zero = math.exp(-max(0.0, expected_away_goals))
    yes_probability = (1.0 - home_zero) * (1.0 - away_zero)
    no_probability = max(0.0, 1.0 - yes_probability)
    return {
        "yes": round(yes_probability, 4),
        "no": round(no_probability, 4),
    }


def build_total_goals_odds(expected_home_goals: float, expected_away_goals: float, line: float = 2.5) -> dict[str, float]:
    probabilities = calculate_total_goals_probabilities(expected_home_goals, expected_away_goals, line=line)
    return build_odds_from_probabilities(probabilities)


def build_btts_odds(expected_home_goals: float, expected_away_goals: float) -> dict[str, float]:
    probabilities = calculate_btts_probabilities(expected_home_goals, expected_away_goals)
    return build_odds_from_probabilities(probabilities)


def calculate_double_chance_probabilities(probabilities: dict[str, float]) -> dict[str, float]:
    return {
        "1X": round(min(1.0, probabilities.get("home", 0.0) + probabilities.get("draw", 0.0)), 4),
        "X2": round(min(1.0, probabilities.get("away", 0.0) + probabilities.get("draw", 0.0)), 4),
        "12": round(min(1.0, probabilities.get("home", 0.0) + probabilities.get("away", 0.0)), 4),
    }


def build_double_chance_odds(probabilities: dict[str, float]) -> dict[str, float]:
    return build_odds_from_probabilities(calculate_double_chance_probabilities(probabilities))


def calculate_asian_handicap_probabilities(
    expected_home_goals: float, 
    expected_away_goals: float, 
    match_probabilities: dict[str, float], 
    line: float
) -> dict[str, float]:
    """Calculate probabilities for Asian Handicap markets. 
    line is applied to the home team (e.g. -0.5, -1.0, -1.5).
    """
    if line == 0.0:
        return calculate_dnb_probabilities(match_probabilities)
    
    if line == -0.5:
        # Home must win to cover -0.5
        home_prob = match_probabilities.get("home", 0.0)
        away_prob = min(1.0, match_probabilities.get("draw", 0.0) + match_probabilities.get("away", 0.0))
        return {"home": round(home_prob, 4), "away": round(away_prob, 4)}
        
    if line == 0.5:
        # Home must win or draw to cover +0.5
        home_prob = min(1.0, match_probabilities.get("home", 0.0) + match_probabilities.get("draw", 0.0))
        away_prob = match_probabilities.get("away", 0.0)
        return {"home": round(home_prob, 4), "away": round(away_prob, 4)}

    # For -1.0 and -1.5, we need the probability of a 1-goal margin
    # Using independent Poisson for home and away goals
    total_home = max(0.0, expected_home_goals)
    total_away = max(0.0, expected_away_goals)
    
    # Calculate probability of home winning by exactly 1 goal
    # Sum P(H=k+1, A=k) for k=0 to 15
    home_by_1 = 0.0
    for k in range(16):
        prob_k = _poisson_probability(k, total_away)
        if prob_k < 1e-6 and k > 5:
            break
        home_by_1 += _poisson_probability(k + 1, total_home) * prob_k

    if line == -1.0:
        # Home covers if win by 2+
        # Push if home wins by 1
        # Away covers if draw or away wins
        home_win_prob = match_probabilities.get("home", 0.0)
        home_by_2_plus = max(0.0, home_win_prob - home_by_1)
        away_prob = min(1.0, match_probabilities.get("draw", 0.0) + match_probabilities.get("away", 0.0))
        
        # Normalize without the push
        non_push_prob = home_by_2_plus + away_prob
        if non_push_prob <= 0:
            return {"home": 0.0, "away": 0.0}
            
        return {
            "home": round(home_by_2_plus / non_push_prob, 4),
            "away": round(away_prob / non_push_prob, 4),
        }
        
    if line == -1.5:
        # Home covers if win by 2+
        # Away covers if home wins by 1, draw, or away wins
        home_win_prob = match_probabilities.get("home", 0.0)
        home_by_2_plus = max(0.0, home_win_prob - home_by_1)
        away_prob = min(1.0, match_probabilities.get("draw", 0.0) + match_probabilities.get("away", 0.0) + home_by_1)
        
        return {
            "home": round(home_by_2_plus, 4), 
            "away": round(away_prob, 4)
        }

    return {"home": 0.0, "away": 0.0}


def build_asian_handicap_odds(
    expected_home_goals: float, 
    expected_away_goals: float, 
    match_probabilities: dict[str, float], 
    line: float
) -> dict[str, float]:
    probabilities = calculate_asian_handicap_probabilities(
        expected_home_goals, expected_away_goals, match_probabilities, line
    )
    return build_odds_from_probabilities(probabilities)


def summarize_historical_match_context(
    historical_matches: list[dict],
    target_rating_gap: float,
    bandwidth: float = 120.0,
    target_date: date | str | None = None,
    decay_half_life_days: float = 182.5,
) -> dict[str, float] | None:
    completed_matches = [
        match
        for match in historical_matches
        if match.get("home_goals") is not None
        and match.get("away_goals") is not None
        and match.get("home_rating") is not None
        and match.get("away_rating") is not None
    ]
    if not completed_matches:
        return None

    target_dt = parse_date(target_date)

    weighted_draws = 0.0
    weighted_home_non_draw = 0.0
    weighted_non_draw = 0.0
    weighted_home_goals = 0.0
    weighted_away_goals = 0.0
    weighted_total = 0.0
    local_match_count = 0
    overall_draws = 0

    for match in completed_matches:
        home_goals = int(match["home_goals"])
        away_goals = int(match["away_goals"])
        rating_gap = float(match["home_rating"]) - float(match["away_rating"])
        weight = math.exp(-abs(rating_gap - target_rating_gap) / bandwidth)

        # Apply recency decay if both dates are available
        match_date = match.get("date")
        match_dt = parse_date(match_date)
        if target_dt and match_dt:
            age_days = (target_dt - match_dt).days
            if age_days > 0:
                decay_factor = math.pow(2.0, -age_days / decay_half_life_days)
                weight *= decay_factor

        if abs(rating_gap - target_rating_gap) <= bandwidth:
            local_match_count += 1

        if home_goals == away_goals:
            weighted_draws += weight
            overall_draws += 1
        else:
            weighted_non_draw += weight
            if home_goals > away_goals:
                weighted_home_non_draw += weight

        weighted_home_goals += weight * home_goals
        weighted_away_goals += weight * away_goals
        weighted_total += weight

    if weighted_total <= 0:
        return None

    effective_sample_size = min(len(completed_matches), round(weighted_total, 2))
    draw_rate = weighted_draws / weighted_total
    home_share_non_draw = (
        weighted_home_non_draw / weighted_non_draw if weighted_non_draw > 0 else 0.5
    )

    return {
        "sample_size": len(completed_matches),
        "effective_sample_size": effective_sample_size,
        "local_match_count": local_match_count,
        "draw_rate": round(draw_rate, 4),
        "league_draw_rate": round(overall_draws / len(completed_matches), 4),
        "home_share_non_draw": round(home_share_non_draw, 4),
        "expected_home_goals": round(weighted_home_goals / weighted_total, 3),
        "expected_away_goals": round(weighted_away_goals / weighted_total, 3),
        "expected_total_goals": round((weighted_home_goals + weighted_away_goals) / weighted_total, 3),
    }


def summarize_team_goal_context(
    historical_matches: list[dict],
    home_team: str,
    away_team: str,
) -> dict[str, float] | None:
    completed_matches = [
        match
        for match in historical_matches
        if match.get("home_goals") is not None and match.get("away_goals") is not None
    ]
    if not completed_matches:
        return None

    normalized_home = home_team.strip().casefold()
    normalized_away = away_team.strip().casefold()

    home_team_home_matches = [
        match for match in completed_matches if str(match.get("home_team", "")).strip().casefold() == normalized_home
    ]
    away_team_away_matches = [
        match for match in completed_matches if str(match.get("away_team", "")).strip().casefold() == normalized_away
    ]

    if not home_team_home_matches or not away_team_away_matches:
        return None

    home_team_home_sample = len(home_team_home_matches)
    away_team_away_sample = len(away_team_away_matches)

    return {
        "home_team_home_sample": home_team_home_sample,
        "away_team_away_sample": away_team_away_sample,
        "home_team_home_scored": round(
            sum(int(match["home_goals"]) for match in home_team_home_matches) / home_team_home_sample,
            3,
        ),
        "home_team_home_conceded": round(
            sum(int(match["away_goals"]) for match in home_team_home_matches) / home_team_home_sample,
            3,
        ),
        "away_team_away_scored": round(
            sum(int(match["away_goals"]) for match in away_team_away_matches) / away_team_away_sample,
            3,
        ),
        "away_team_away_conceded": round(
            sum(int(match["home_goals"]) for match in away_team_away_matches) / away_team_away_sample,
            3,
        ),
    }


def calibrate_probabilities_with_history(
    probabilities: dict[str, float],
    historical_context: dict[str, float] | None,
    weight_scale: float = 1.5,
) -> dict[str, float]:
    """weight_scale uniformly scales how much the draw rate and win-share
    blend trust league history versus the ratings-only model. 1.0
    reproduces the original hand-picked weights; soccer_ratings.tuning
    sweeps this value against real history to check whether trusting it
    more or less actually improves accuracy.
    """
    if not historical_context:
        return {key: round(value, 4) for key, value in probabilities.items()}

    effective_sample_size = float(historical_context.get("effective_sample_size", 0.0))
    if effective_sample_size <= 0:
        return {key: round(value, 4) for key, value in probabilities.items()}

    draw_weight = min(1.0, max(0.0, min(0.45, effective_sample_size / 24.0 * 0.45) * weight_scale))
    win_share_weight = min(1.0, max(0.0, min(0.32, effective_sample_size / 24.0 * 0.32) * weight_scale))

    draw_probability = _blend(
        probabilities["draw"],
        float(historical_context["draw_rate"]),
        draw_weight,
    )
    non_draw_probability = max(0.0, 1.0 - draw_probability)

    base_non_draw_probability = probabilities["home"] + probabilities["away"]
    if base_non_draw_probability <= 0:
        base_home_share = 0.5
    else:
        base_home_share = probabilities["home"] / base_non_draw_probability

    calibrated_home_share = _blend(
        base_home_share,
        float(historical_context["home_share_non_draw"]),
        win_share_weight,
    )
    calibrated_home_share = min(0.95, max(0.05, calibrated_home_share))

    home_probability = non_draw_probability * calibrated_home_share
    away_probability = non_draw_probability - home_probability

    return {
        "home": round(home_probability, 4),
        "draw": round(draw_probability, 4),
        "away": round(max(0.0, away_probability), 4),
    }


def blend_with_market(
    model_probabilities: dict[str, float],
    market_probabilities: dict[str, float],
    market_weight: float = DEFAULT_MARKET_WEIGHT,
) -> dict[str, float]:
    """Anchor the model's probabilities to the de-vigged market.

    market_weight is how much of the final probability comes from the
    market (0.0 = pure model, 1.0 = pure market). The market is, empirically,
    close to well-calibrated on its own — this blend uses it to correct
    the model's systematic biases (e.g. underrating home teams, mispricing
    draws) and confidence errors (favorites priced too low) without
    discarding whatever independent signal the ratings still contribute.
    soccer_ratings.backtest reports Brier scores for the raw model, the
    market, and this blend side by side so the weight can be judged against
    real outcomes rather than assumed.
    """
    bounded_weight = min(1.0, max(0.0, market_weight))
    blended = {
        key: _blend(model_probabilities.get(key, 0.0), market_probabilities.get(key, 0.0), bounded_weight)
        for key in OUTCOMES
    }
    total = sum(blended.values())
    if total <= 0:
        return {key: 0.0 for key in OUTCOMES}
    return {key: round(value / total, 4) for key, value in blended.items()}


def apply_temperature(
    probabilities: dict[str, float], temperature: float = DEFAULT_TEMPERATURE
) -> dict[str, float]:
    """Sharpen (temperature < 1) or flatten (temperature > 1) a probability
    triple without ever changing which outcome it favors.

    This is logit temperature scaling — softmax(log(p)/T) — applied
    directly to probabilities instead of round-tripping through log/exp:
    p_i**(1/T) / sum_j(p_j**(1/T)) is the same function. Raising every
    probability to a shared positive power preserves their relative order,
    so temperature scaling can correct a model that is systematically too
    timid or too confident without ever being able to flip a pick.

    soccer_ratings.tuning.fit_league_model fits temperature per league on a
    calibration split, targeting exactly the residual compression the
    exponential goal curve and rho don't reach on their own: the backtest's
    calibration table shows heavy favorites landing under the market's
    actual frequency even after those are fit, and temperature < 1 is what
    sharpens the raw model up to close that gap.
    """
    if temperature <= 0:
        temperature = DEFAULT_TEMPERATURE
    exponent = 1.0 / temperature
    powered = {key: max(0.0, value) ** exponent for key, value in probabilities.items()}
    total = sum(powered.values())
    if total <= 0:
        return {key: round(value, 4) for key, value in probabilities.items()}
    return {key: round(value / total, 4) for key, value in powered.items()}


def apply_shin_margin(probabilities: dict[str, float], margin_percent: float) -> dict[str, object]:
    target_overround = 1.0 + max(0.0, margin_percent) / 100.0
    if target_overround <= 1.0:
        return {
            "probabilities": {key: round(value, 4) for key, value in probabilities.items()},
            "odds": {key: probability_to_decimal_odds(value) for key, value in probabilities.items()},
            "z": 0.0,
            "overround": 1.0,
        }

    max_overround = _calculate_shin_overround(probabilities, 0.999999)
    z = 0.999999 if target_overround >= max_overround else _solve_shin_z(probabilities, target_overround)
    adjusted_probabilities = _calculate_shin_book_probabilities(probabilities, z)

    return {
        "probabilities": adjusted_probabilities,
        "odds": {key: probability_to_decimal_odds(value) for key, value in adjusted_probabilities.items()},
        "z": round(z, 6),
        "overround": round(sum(adjusted_probabilities.values()), 6),
    }


def _blend(base_value: float, target_value: float, weight: float) -> float:
    bounded_weight = min(1.0, max(0.0, weight))
    return (base_value * (1.0 - bounded_weight)) + (target_value * bounded_weight)


def _poisson_probability(goals: int, goal_rate: float) -> float:
    if goal_rate <= 0:
        return 1.0 if goals == 0 else 0.0
    return math.exp(-goal_rate) * (goal_rate**goals) / math.factorial(goals)


def _calculate_shin_book_probabilities(probabilities: dict[str, float], z: float) -> dict[str, float]:
    return {
        key: round(value, 4)
        for key, value in _calculate_shin_book_probabilities_raw(probabilities, z).items()
    }


def _calculate_shin_book_probabilities_raw(probabilities: dict[str, float], z: float) -> dict[str, float]:
    weights = {
        key: math.sqrt(value * (z + (1.0 - z) * value))
        for key, value in probabilities.items()
    }
    scale = sum(weights.values())
    if scale <= 0:
        return {key: 0.0 for key in probabilities}
    return {key: scale * weight for key, weight in weights.items()}


def _calculate_shin_overround(probabilities: dict[str, float], z: float) -> float:
    return sum(_calculate_shin_book_probabilities_raw(probabilities, z).values())


def _solve_shin_z(probabilities: dict[str, float], target_overround: float) -> float:
    low = 0.0
    high = 0.999999
    for _ in range(60):
        mid = (low + high) / 2.0
        overround = _calculate_shin_overround(probabilities, mid)
        if overround < target_overround:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0
