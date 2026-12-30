# All setups - 31 Dec 2026, 02:32 Dubai time

## Flags

| Market | Price | Flag | Weekly/monthly zones | Trend M / W / D | EMA20 (D) |
|---|---|---|---|---|---|
| EURUSD | 1.0601 | green | M DZ 1.0182-1.0546 (best) prio - | down / sideways / sideways | 1.0725 |
| GBPUSD | 1.2701 | green | W DZ 1.2561-1.2635 (best) prio AA; M DZ 1.2101-1.2895 (best) prio AA | sideways / down / sideways | 1.2828 |
| USDJPY | 162.45 | none | - | down / up / up | 161.57 |
| USDCHF | 0.86792 | cyan | W SZ 0.88026-0.88505 (best) prio AA | up / up / up | 0.86137 |
| AUDUSD | 0.64733 | green | M DZ 0.64238-0.66177 (best) prio - | sideways / sideways / down | 0.65197 |
| USDCAD | 1.4424 | mixed | W DZ 1.4171-1.434 (best) prio AA; M SZ 1.4375-1.4793 (best) prio - | up / up / up | 1.4363 |
| NZDUSD | 0.5349 | cyan | W SZ 0.54684-0.5506 (average) prio AA | down / down / down | 0.53847 |
| XAUUSD | 3537 | green | W DZ 3250.5-3371.2 (best) prio AA | down / down / down | 3668.2 |
| XAGUSD | 40.65 | green | W DZ 36.96-39.054 (best) prio AA; M DZ 36.055-36.79 (average) prio AA | down / down / down | 43.138 |
| WTI | 77.43 | mixed | M DZ 74.24-90.34 (best) prio AA; W SZ 82.82-88.09 (average) prio - | sideways / sideways / down | 81.055 |
| SP500 | 7331.5 | cyan | W SZ 7580.1-7770.4 (best) prio A | sideways / sideways / sideways | 7289.6 |
| UK100 | 10955 | green | W DZ 10473-10792 (best) prio AAA | up / sideways / up | 10789 |
| JP225 | 61010 | red | W SZ 59290-62158 (best) prio AA; W SZ 62450-64831 (best) prio A | sideways / down / sideways | 60040 |
| BTCUSD | 48810 | cyan | M DZ 38505-42558 (best) prio -; W SZ 59942-65610 (average) prio AA; W DZ 35002-37460 (average) prio A | sideways / sideways / up | 48691 |
| ETHUSD | 1566.9 | none | - | sideways / sideways / up | 1538 |
| BNBUSD | 458.8 | cyan | W SZ 555.1-599.42 (best) prio AA | sideways / down / up | 463.51 |
| ZECUSD | 966.1 | cyan | M DZ 250.12-568.99 (best) prio AA; W SZ 1130.8-1398.1 (best) prio -; M SZ 1251.4-1449.8 (average) prio - | up / down / down | 765.75 |

## Tier A+

_None right now._

## Tier A

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| USDJPY | 12h | Follow the Footprints | 58 | BUY LIMIT 161.95 | 161.53 | 162.81 | 4.04 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: leg-out broke 2+ pivots | 12h zone 161.72-161.95: continuation, base 2, age 5 bars, achievement 3; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| NZDUSD | D (deck) | EMA 8/20 | 56 | SELL STOP 0.5349 | 0.54031 | 0.52409 | - | - | one of the first 3 pull-backs after the EMA cross; no strong opposing zone on its own time frame within 2R; price-action confluence (S/R level, round number); room of 3R or more | - |
| USDJPY | D (deck) | Follow the Footprints | 53 | BUY LIMIT 161.93 | 161.44 | 162.93 | 3.51 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: leg-out broke 2+ pivots | D zone 161.72-161.93: continuation, base 1, age 2 bars, achievement 3; W trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |

## Tier B (passes the rules, fewer enhancers)

_None right now._

## Rejected by the deck's rules

55 candidate setups failed at least one hard rule. Most common reasons:

- 9 x first candle has too much wick (not a leg candle)
- 9 x not formed at the extreme of a pivot
- 8 x formed in a sideways structure
- 6 x not formed inside a best/average weekly or monthly SZ
- 4 x D trend is down: FTF trade not possible
- 4 x anticipated D trend at the zone is down: FTF trade not possible
- 4 x price is not reacting from a best/average weekly or monthly SZ
- 4 x price is coming from the opposing weekly/monthly zone W DZ 3250.5-3371.2 (best)

Near misses (exactly one rule failed):

| Market | TF | Strategy | Side | Failed rule |
|---|---|---|---|---|
| UK100 | 8h | Follow the Footprints | long | only 0.8R to D SZ 10925-11026 (best) (deck needs 2:1 here) |
| WTI | 3h | Engulf | long | first candle has too much wick (not a leg candle) |
| BTCUSD | 6h | Follow the Footprints | long | only 1.2R to 6h SZ 48966-49258 (deck needs 3:1 here) |
| BTCUSD | 12h | Follow the Footprints | long | only 1.2R to 12h SZ 49251-50379 (deck needs 3:1 here) |
| BTCUSD | 3h | Follow the Footprints | long | only 1.2R to 3h SZ 48651-49258 (deck needs 3:1 here) |
| XAGUSD | 3h | Follow the Footprints | short | price is coming from the opposing weekly/monthly zone W DZ 36.96-39.054 (best) |
| NZDUSD | 3h | Follow the Footprints | short | only 0.5R to 3h DZ 0.53427-0.53616 (deck needs 3:1 here) |
| USDCHF | 3h | Follow the Footprints | long | only 0.7R to 3h SZ 0.86771-0.86884 (deck needs 3:1 here) |
| USDCHF | 6h | Follow the Footprints | long | only 0.3R to 6h SZ 0.86753-0.86955 (deck needs 3:1 here) |
| USDCHF | 12h | Follow the Footprints | long | only 1.1R to 12h SZ 0.87089-0.87424 (deck needs 3:1 here) |
| USDJPY | 3h | Follow the Footprints | long | only 2.0R to 3h SZ 162.45-162.79 (deck needs 3:1 here) |
| USDJPY | 6h | Follow the Footprints | long | only 2.1R to 6h SZ 162.46-162.79 (deck needs 3:1 here) |
| NZDUSD | 6h | Rectangle Breakout | short | price is not reacting from a best/average weekly or monthly SZ |
| NZDUSD | 6h | Follow the Footprints | short | only 2.0R to 6h DZ 0.53073-0.53251 (deck needs 3:1 here) |
| BTCUSD | D | EMA 8/20 | short | daily trend is not down (needs LH-LL) |

_Technical screen only, not investment advice._
