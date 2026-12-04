[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/thanhduongle239-ux/roblox-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/thanhduongle239-ux/roblox-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

# Roblox Radar — Rank the Next Roblox Breakout

A deterministic, standard-library-only Python program built for the Make.fun
bounty **"Undervisited Radar: Rank the Next Roblox Breakout"**
(`u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4`, $500, 15 paid
places, entries close 2026-12-06 20:00 UTC).

It reads one JSON snapshot of Roblox game records and writes a ranked
shortlist (at most 10 game ids) of the games under 25,000 total visits most
likely to pass 100,000 visits within the following 30 days.

## How to run

Python 3.13, no dependencies, no network.

```bash
# Grade-style: read /input/<id>.in, write /output/<id>.out
python3 main.py

# Explicit paths (local testing)
python3 main.py examples/p01.in /tmp/p01.out

# Or pipe a snapshot through stdin/stdout
python3 main.py < snapshot.json
```

Runs in ~0.05s per snapshot (cap is 2s).

## How it works

Calibrated on the 12 public practice snapshots (9/12 pass at the 0.4 bar,
plus the worked example at a perfect score):

- **Sustained rate, not spikes.** Daily counts are winsorised at 3x the
  game's median nonzero day, and a game whose biggest day is more than 4x
  its median day is dropped outright. In the practice data the highest
  recent rates all belonged to games whose last day was a lone 10–40x
  spike that faded within days, while true breakouts grew steadily.
- **Score** = trimmed recent rate × √(10-day growth) × √(short growth) ×
  quality, where quality rewards a high favourite rate and long sessions
  (the simulation's staying-power proxies).
- **Week type from the platform.** The median week-over-week growth across
  eligible games reads the week: a shrinking platform (median < 0.95) is a
  week where nothing breaks out, so the answer is the empty list (the only
  passing answer there). Otherwise the shortlist length follows the week:
  quiet 3, normal 6, viral 10. Picking few games matters, because extra
  picks dilute the score — the denominator grows with the longer of picks
  and breakouts.

## Bounty

- Competition: https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4
- Reward: $500 USDC (15 places, 1st $151), deadline 2026-12-06 20:00 UTC.
- Entry: `main.py` at the repository root, run by Python 3.13.
