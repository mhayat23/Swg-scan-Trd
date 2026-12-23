# All setups - 2026-12-23 21:43 UTC

## Flags

| Market | Price | Flag | Weekly/monthly zones | Trend M / W / D | EMA20 (D) |
|---|---|---|---|---|---|
| EURUSD | 1.0679 | red | W SZ 1.0786-1.09 (average) prio AA | down / sideways / down | 1.0786 |
| GBPUSD | 1.2751 | green | W DZ 1.2561-1.2635 (best) prio AA; M DZ 1.2101-1.2895 (best) prio AA | sideways / down / down | 1.29 |
| USDJPY | 161.83 | none | - | down / up / up | 160.98 |
| USDCHF | 0.86555 | cyan | W DZ 0.82846-0.83958 (best) prio AA; W SZ 0.88026-0.88505 (best) prio AA | up / up / up | 0.85823 |
| AUDUSD | 0.6507 | green | M DZ 0.64238-0.66177 (best) prio - | sideways / sideways / down | 0.65333 |
| USDCAD | 1.4366 | mixed | W DZ 1.4171-1.434 (best) prio AA; M SZ 1.4384-1.4793 (best) prio - | up / up / sideways | 1.4353 |
| NZDUSD | 0.53775 | cyan | W SZ 0.54684-0.5506 (average) prio AA | down / down / down | 0.53919 |
| XAUUSD | 3635.5 | cyan | W DZ 3250.5-3371.2 (best) prio AA; M DZ 2949.7-3342.3 (best) prio A | down / down / sideways | 3718.1 |
| XAGUSD | 42.155 | green | W DZ 36.96-39.054 (best) prio AA | down / down / down | 44.057 |
| WTI | 81.39 | mixed | M DZ 74.24-90.34 (best) prio AA; W SZ 82.82-88.09 (average) prio - | sideways / sideways / down | 82.121 |
| SP500 | 7378.1 | red | W SZ 7227.4-7427.4 (best) prio AA; W SZ 7580.1-7770.4 (best) prio - | sideways / sideways / down | 7223.5 |
| UK100 | 10906 | cyan | M DZ 10128-10497 (average) prio A | up / down / up | 10732 |
| JP225 | 60252 | red | W SZ 59290-62158 (best) prio AA; W SZ 62450-64831 (best) prio A | sideways / down / down | 59707 |
| BTCUSD | 47144 | green | M DZ 38505-42558 (best) prio - | sideways / sideways / down | 48561 |
| ETHUSD | 1521.1 | none | - | sideways / sideways / sideways | 1512.6 |
| BNBUSD | 455.2 | cyan | W SZ 555.1-599.42 (best) prio AA | sideways / down / down | 464.59 |
| ZECUSD | 729.2 | green | M DZ 250.12-568.99 (best) prio AA | up / down / down | 722.06 |

## Tier A+

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| XAGUSD | 2h (deck) | Inside Candle | 76 | BUY STOP 41.97 **TRIGGERED** | 41.75 | 42.41 | 5.31 | W DZ 36.96-39.054 (best) prio AA | best-quality weekly/monthly zone; zone priority AA (1 price-action concept); inside candle shows pressure in the trade direction; formed after a breakout of, or right at, a pivot level | mother and inside highs are almost equal: entry above both; entry level already reached at 2026-12-23 20:00 UTC |

## Tier A

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| XAGUSD | 1h (deck) | Rectangle Breakout | 69 | BUY STOP 42.155 | 41.875 | 42.715 | 3.51 | W DZ 36.96-39.054 (best) prio AA | best-quality weekly/monthly zone; zone priority AA (1 price-action concept); price stayed inside the rectangle for 25+ candles; each line tested 3+ times | - |
| NZDUSD | D (deck) | Follow the Footprints | 61 | SELL LIMIT 0.54136 | 0.54524 | 0.5336 | - | W SZ 0.54684-0.5506 (average) prio AA | weekly/monthly zone (average); zone priority AA (1 price-action concept); weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down | D zone 0.54136-0.5449: reversal, base 1, age 10 bars, achievement 3; W trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |
| UK100 | 1h (deck) | Follow the Footprints | 61 | BUY LIMIT 10723 | 10675 | 10818 | 4.26 | M DZ 10128-10497 (average) prio A | weekly/monthly zone (average); weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed | 1h zone 10678-10723: continuation, base 2, age 19 bars, achievement 3; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| AUDUSD | 1h | Trendline Breakout | 58 | BUY STOP 0.6507 | 0.65024 | 0.65163 | 15.73 | M DZ 0.64238-0.66177 (best) | best-quality weekly/monthly zone; trendline tested 4+ times; trendline drawn through recent pivots; price halts before the breakout candle | volume not checked (no volume data) |
| SP500 | 4h | Follow the Footprints | 53 | SELL LIMIT 7398.5 | 7434.6 | 7326.5 | 5.57 | W SZ 7227.4-7427.4 (best) prio AA | best-quality weekly/monthly zone; zone priority AA (1 price-action concept); best-quality FTF: EMA20(D) support (zone near it); best-quality FTF: weekly/monthly zone nearby | LTF zone is at the extreme of the weekly/monthly zone: stop placed beyond it (deck rule); 4h zone 7398.5-7407.7: reversal, base 1, age 26 bars, achievement 1; D trend down |

## Tier B (passes the rules, fewer enhancers)

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| UK100 | 4h | Follow the Footprints | 47 | BUY LIMIT 10801 | 10764 | 10874 | 3.4 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: explosive leg-out with follow-through | 4h zone 10770-10801: continuation, base 2, age 2 bars, achievement 1; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| USDJPY | D (deck) | Follow the Footprints | 47 | BUY LIMIT 159.61 | 159.29 | 160.25 | 6.86 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: leg-out broke 2+ pivots; best-quality FTF: explosive leg-out with follow-through | D zone 159.37-159.61: continuation, base 2, age 15 bars, achievement 3; W trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| XAUUSD | D (deck) | Follow the Footprints | 42 | SELL LIMIT 3677.9 | 3741.5 | 3550.8 | 3.56 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down; best-quality FTF: price arrives early after the zone formed; best-quality FTF: EMA20(D) support (zone near it) | D zone 3677.9-3731.8: continuation, base 1, age 1 bars, achievement 1; W trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |

## Rejected by the deck's rules

47 candidate setups failed at least one hard rule. Most common reasons:

- 17 x D trend is down: FTF trade not possible
- 17 x anticipated D trend at the zone is down: FTF trade not possible
- 10 x formed in a sideways structure
- 8 x no best/average weekly/monthly DZ to react from and weekly/monthly trend is not up
- 7 x not formed inside a best/average weekly or monthly DZ
- 6 x not formed at the extreme of a pivot
- 5 x first candle has too much wick (not a leg candle)
- 4 x price is coming from the opposing weekly/monthly zone W DZ 36.96-39.054 (best)

Near misses (exactly one rule failed):

| Market | TF | Strategy | Side | Failed rule |
|---|---|---|---|---|
| JP225 | 4h | Inside Candle | short | formed in a sideways structure |
| JP225 | 1h | Follow the Footprints | short | anticipated D trend is sideways: only a reversal zone at the extreme of a pivot qualifies |
| USDCAD | 4h | Engulf | short | only 0.0R to D DZ 1.4326-1.4405 (average) and no workable deeper entry |
| XAGUSD | 1h | Follow the Footprints | short | price is coming from the opposing weekly/monthly zone W DZ 36.96-39.054 (best) |
| XAUUSD | 1h | Trendline Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| XAGUSD | 2h | Follow the Footprints | short | price is coming from the opposing weekly/monthly zone W DZ 36.96-39.054 (best) |
| USDJPY | 4h | Trendline Breakout | short | price is not reacting from a best/average weekly or monthly SZ |
| NZDUSD | D | Trendline Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| NZDUSD | 1h | Follow the Footprints | short | only 2.8R to 1h DZ 0.53637-0.53717 (deck needs 3:1 here) |
| UK100 | 2h | Engulf | short | not formed inside a best/average weekly or monthly SZ |
| XAGUSD | 4h | Engulf | long | not formed inside a best/average weekly or monthly DZ |
| XAUUSD | 4h | Engulf | long | not formed inside a best/average weekly or monthly DZ |

_Technical screen only, not investment advice._
