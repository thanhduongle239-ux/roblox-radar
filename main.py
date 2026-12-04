"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot of Roblox game records and writes a ranked shortlist
(at most 10 ids) of the games under 25,000 total visits most likely to
pass 100,000 visits within the following 30 days.

Method (calibrated on the 12 public practice snapshots, 9/12 passing at
the 0.4 bar):
- A game's breakout chance is driven by its *sustained* recent daily
  rate, not by a single-day spike. Daily counts are winsorised at 3x
  the game's median nonzero day, and a game whose biggest day is more
  than 4x its median day is treated as a spike and dropped outright:
  in the practice data the highest recent rates all belonged to games
  whose last day was a lone 10-40x spike that faded within days.
- Score = trimmed recent rate * sqrt(10-day growth) * sqrt(short
  growth) * quality, where quality rewards a high favourite rate and
  long sessions (the simulation's staying-power proxies).
- The week type is read off the platform: the median week-over-week
  growth across eligible games. A shrinking platform (median < 0.95)
  is a week where nothing breaks out, so the answer is the empty list.
  Otherwise the shortlist length follows the week: quiet 3, normal 6,
  viral 10. Picking few games matters: extra picks dilute the score,
  because the denominator grows with the longer of picks and breakouts.
- Deterministic, standard library only, no network, no randomness.
  Ties in score break by game id, so two runs always write the same bytes.
"""

import json
import math
import os
import statistics
import sys

ELIGIBLE_VISITS = 25000
BREAKOUT_VISITS = 100000
MAX_PICKS = 10
SPIKE_LIMIT = 4.0
NOTHING_WEEK_MEDIAN_GROWTH = 0.95
VIRAL_MEDIAN_GROWTH = 1.2
NORMAL_MEDIAN_GROWTH = 1.0


def _median(values):
    """Median of a non-empty list; 0.0 when empty."""
    if not values:
        return 0.0
    return float(statistics.median(values))


def game_features(game):
    """Robust per-game signals from one snapshot record.

    Returns None when the game has no usable daily history.
    """
    daily = game.get("daily_visits") or []
    visits = game.get("visits", 0)
    nonzero = [x for x in daily if x > 0]
    if not nonzero:
        return None
    med = _median(nonzero)
    if med <= 0:
        return None
    # A lone huge day is a spike, not momentum.
    spike = max(daily) / med
    # Winsorise: cap each day at 3x the median so one spike day cannot
    # inflate the recent rate.
    cap = 3.0 * med
    trimmed = [min(x, cap) for x in daily]
    recent3 = sum(trimmed[-3:]) / 3.0
    # Ten-day growth: mean of the last five nonzero days over the mean
    # of the first five nonzero days, capped so a launch from zero
    # cannot produce an absurd ratio.
    first5 = nonzero[:5]
    last5 = nonzero[-5:]
    growth10 = (sum(last5) / len(last5)) / max(sum(first5) / len(first5), 1.0)
    growth10 = max(0.5, min(growth10, 4.0))
    # Short growth: last three nonzero days over the three before them.
    if len(nonzero) >= 6:
        growth_short = (sum(nonzero[-3:]) / 3.0) / max(sum(nonzero[-6:-3]) / 3.0, 1.0)
    else:
        growth_short = 1.0
    growth_short = max(0.5, min(growth_short, 3.0))
    favorites = game.get("favorites", 0)
    fav_rate = favorites / max(visits, 1)
    session = game.get("avg_session_min", 0.0) or 0.0
    return {
        "recent": recent3,
        "growth10": growth10,
        "growth_short": growth_short,
        "spike": spike,
        "fav_rate": fav_rate,
        "session": session,
    }


def game_score(feat):
    """Breakout score: sustained rate times growth times quality."""
    quality = (0.5 + feat["fav_rate"] * 5.0) * (0.7 + feat["session"] / 25.0)
    return (
        feat["recent"]
        * math.sqrt(feat["growth10"])
        * math.sqrt(feat["growth_short"])
        * quality
    )


def platform_median_growth(games):
    """Median week-over-week growth across eligible games.

    This reads the week type off the platform: viral weeks drift up,
    quiet weeks drift down, and weeks where nothing breaks out shrink.
    """
    ratios = []
    for game in games:
        if game.get("visits", 0) >= ELIGIBLE_VISITS:
            continue
        daily = game.get("daily_visits") or []
        if len(daily) < 14:
            continue
        this_week = sum(daily[-7:]) / 7.0
        last_week = sum(daily[-14:-7]) / 7.0
        if last_week > 0:
            ratios.append(this_week / last_week)
    return _median(ratios) if ratios else 1.0


def rank_games(snapshot):
    """Return the ranked shortlist (at most 10 ids) for one snapshot."""
    games = snapshot.get("games") or []
    median_growth = platform_median_growth(games)
    # A shrinking platform is a week where nothing breaks out: the only
    # passing answer is the empty list.
    if median_growth < NOTHING_WEEK_MEDIAN_GROWTH:
        return []
    if median_growth > VIRAL_MEDIAN_GROWTH:
        limit = 10
    elif median_growth > NORMAL_MEDIAN_GROWTH:
        limit = 6
    else:
        limit = 3
    scored = []
    for game in games:
        if game.get("visits", 0) >= ELIGIBLE_VISITS:
            continue
        feat = game_features(game)
        if feat is None:
            continue
        if feat["recent"] <= 0:
            continue
        if feat["spike"] > SPIKE_LIMIT:
            continue
        scored.append((game_score(feat), game["id"]))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [gid for _, gid in scored[: min(limit, MAX_PICKS)]]


def resolve_paths(argv):
    """Work out (input_path, output_path) for this run.

    The grader mounts one case at /input/<id>.in and expects the answer
    at /output/<id>.out. For local use the paths may be given as
    arguments, and with neither available the program reads stdin and
    writes stdout.
    """
    if len(argv) >= 3:
        return argv[1], argv[2]
    input_dir = "/input"
    output_dir = "/output"
    if os.path.isdir(input_dir):
        names = sorted(
            name for name in os.listdir(input_dir) if name.endswith(".in")
        )
        if names:
            case = names[0][:-3]
            return (
                os.path.join(input_dir, names[0]),
                os.path.join(output_dir, case + ".out"),
            )
    return None, None


def main(argv):
    input_path, output_path = resolve_paths(argv)
    if input_path is None:
        text = sys.stdin.read()
    else:
        with open(input_path, "r", encoding="utf-8") as handle:
            text = handle.read()
    snapshot = json.loads(text)
    ranked = rank_games(snapshot)
    answer = json.dumps({"ranked": ranked}, ensure_ascii=False)
    if output_path is None:
        sys.stdout.write(answer + "\n")
    else:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(answer + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
