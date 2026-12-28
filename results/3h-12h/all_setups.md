# All setups - 28 Dec 2026, 09:12 Dubai time

## Flags

| Market | Price | Flag | Weekly/monthly zones | Trend M / W / D | EMA20 (D) |
|---|---|---|---|---|---|
| EURUSD | 1.0691 | red | W SZ 1.0786-1.09 (average) prio AA | down / sideways / sideways | 1.0758 |
| GBPUSD | 1.2771 | green | M DZ 1.2101-1.2895 (best) prio AA | sideways / down / sideways | 1.2862 |
| USDJPY | 162.21 | none | - | down / up / up | 161.21 |
| USDCHF | 0.8643 | cyan | W DZ 0.82846-0.83958 (best) prio AAA; W SZ 0.88026-0.88505 (best) prio AA | up / up / up | 0.85936 |
| AUDUSD | 0.65015 | green | M DZ 0.64238-0.66177 (best) prio - | sideways / sideways / down | 0.6529 |
| USDCAD | 1.4351 | mixed | W DZ 1.4171-1.434 (best) prio AA; M SZ 1.4375-1.4793 (best) prio - | up / up / up | 1.4351 |
| NZDUSD | 0.53755 | cyan | W SZ 0.54684-0.5506 (average) prio AA | down / down / down | 0.53924 |
| XAUUSD | 3622.6 | cyan | W DZ 3250.5-3371.2 (best) prio AA; M DZ 2949.7-3342.3 (best) prio A | down / down / sideways | 3704.5 |
| XAGUSD | 42.245 | green | W DZ 36.96-39.054 (best) prio AA | down / down / down | 43.77 |
| WTI | 81.06 | mixed | M DZ 74.24-90.34 (best) prio AA; W SZ 82.82-88.09 (average) prio - | sideways / sideways / down | 81.888 |
| SP500 | 7434.8 | red | W SZ 7580.1-7770.4 (best) prio A | sideways / sideways / down | 7264 |
| UK100 | 10946 | green | W DZ 10473-10792 (best) prio AAA | up / sideways / up | 10772 |
| JP225 | 60066 | red | W SZ 59290-62158 (best) prio AA; W SZ 62450-64831 (best) prio A | sideways / down / sideways | 59967 |
| BTCUSD | 48297 | cyan | M DZ 38505-42558 (best) prio -; W SZ 59942-65610 (average) prio AA; W DZ 35002-37460 (average) prio A | sideways / sideways / up | 48739 |
| ETHUSD | 1557.1 | none | - | sideways / sideways / up | 1534.5 |
| BNBUSD | 459.3 | cyan | W SZ 555.1-599.42 (best) prio AA | sideways / down / up | 464.33 |
| ZECUSD | 788.2 | cyan | W DZ 451.75-548.21 (best) prio AA; M DZ 250.12-568.99 (best) prio AA; W SZ 1130.8-1398.1 (best) prio - | up / down / down | 748.62 |

## Tier A+

_None right now._

## Tier A

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| UK100 | 3h | Inside Candle | 67 | BUY LIMIT 10921 (deeper; pattern entry 10955 has <2R room) | 10920 | 10925 | 0 | W DZ 10473-10792 (best) prio AAA | best-quality weekly/monthly zone; zone priority AAA (2 price-action concepts); formed after a breakout of, or right at, a pivot level; no strong opposing zone on its own time frame within 2R | mother and inside highs are almost equal: entry above both |
| NZDUSD | D (deck) | Follow the Footprints | 61 | SELL LIMIT 0.54136 | 0.54667 | 0.53075 | - | W SZ 0.54684-0.5506 (average) prio AA | weekly/monthly zone (average); zone priority AA (1 price-action concept); weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down | D zone 0.54136-0.5449: reversal, base 1, age 14 bars, achievement 3; W trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |

## Tier B (passes the rules, fewer enhancers)

_None right now._

## Rejected by the deck's rules

65 candidate setups failed at least one hard rule. Most common reasons:

- 11 x D trend is down: FTF trade not possible
- 11 x anticipated D trend at the zone is down: FTF trade not possible
- 10 x not formed at the extreme of a pivot
- 10 x no best/average weekly/monthly DZ to react from and weekly/monthly trend is not up
- 9 x anticipated D trend at the zone is up: FTF trade not possible
- 8 x not formed inside a best/average weekly or monthly SZ
- 7 x price is not reacting from a best/average weekly or monthly SZ
- 7 x D trend is up: FTF trade not possible

Near misses (exactly one rule failed):

| Market | TF | Strategy | Side | Failed rule |
|---|---|---|---|---|
| UK100 | 8h | Follow the Footprints | long | only 0.7R to D SZ 10925-11026 (best) (deck needs 2:1 here) |
| BTCUSD | 6h | Follow the Footprints | long | only 1.4R to 6h SZ 49657-50667 (deck needs 3:1 here) |
| BTCUSD | 12h | Follow the Footprints | long | only 1.9R to 12h SZ 51039-55004 (deck needs 3:1 here) |
| BTCUSD | 3h | Follow the Footprints | long | only 1.4R to 3h SZ 49251-49904 (deck needs 3:1 here) |
| BTCUSD | 3h | Rectangle Breakout | short | price is not reacting from a best/average weekly or monthly SZ |
| NZDUSD | 6h | Trendline Breakout | short | price is not reacting from a best/average weekly or monthly SZ |
| USDJPY | 6h | Follow the Footprints | long | only 0.0R to D SZ 161.8-162.26 (average) (deck needs 2:1 here) |
| NZDUSD | 3h | Trendline Breakout | short | price is not reacting from a best/average weekly or monthly SZ |
| USDCHF | 3h | Trendline Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| USDJPY | 3h | Follow the Footprints | long | only 0.0R to D SZ 161.8-162.26 (average) (deck needs 2:1 here) |
| XAUUSD | D | Follow the Footprints | short | only 2.1R to D DZ 3422.2-3451.8 (deck needs 3:1 here) |
| USDJPY | 3h | Rectangle Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| NZDUSD | 3h | Follow the Footprints | short | only 1.9R to 3h DZ 0.53608-0.53648 (deck needs 3:1 here) |
| BTCUSD | D | EMA 8/20 | short | daily trend is not down (needs LH-LL) |
| XAUUSD | 8h | Follow the Footprints | short | only 1.4R to D DZ 3578.8-3692.8 (best) (deck needs 2:1 here) |

_Technical screen only, not investment advice._
