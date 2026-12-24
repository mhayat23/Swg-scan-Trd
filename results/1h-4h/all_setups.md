# All setups - 2026-12-24 01:03 UTC

## Flags

| Market | Price | Flag | Weekly/monthly zones | Trend M / W / D | EMA20 (D) |
|---|---|---|---|---|---|
| EURUSD | 1.0679 | red | W SZ 1.0786-1.09 (average) prio AA | down / sideways / down | 1.0775 |
| GBPUSD | 1.2753 | green | W DZ 1.2561-1.2635 (best) prio AA; M DZ 1.2101-1.2895 (best) prio AA | sideways / down / down | 1.2886 |
| USDJPY | 161.82 | none | - | down / up / up | 161.06 |
| USDCHF | 0.86481 | cyan | W DZ 0.82846-0.83958 (best) prio AA; W SZ 0.88026-0.88505 (best) prio AA | up / up / up | 0.85886 |
| AUDUSD | 0.65062 | green | M DZ 0.64238-0.66177 (best) prio - | sideways / sideways / down | 0.65309 |
| USDCAD | 1.4363 | mixed | W DZ 1.4171-1.434 (best) prio AA; M SZ 1.4375-1.4793 (best) prio - | up / up / sideways | 1.4354 |
| NZDUSD | 0.53804 | cyan | W SZ 0.54684-0.5506 (average) prio AA | down / down / down | 0.53907 |
| XAUUSD | 3628.7 | cyan | W DZ 3250.5-3371.2 (best) prio AA; M DZ 2949.7-3342.3 (best) prio A | down / down / sideways | 3710.8 |
| XAGUSD | 42.075 | green | W DZ 36.96-39.054 (best) prio AA | down / down / down | 43.889 |
| WTI | 81.16 | mixed | M DZ 74.24-90.34 (best) prio AA; W SZ 82.82-88.09 (average) prio - | sideways / sideways / down | 82.031 |
| SP500 | 7378.1 | red | W SZ 7227.4-7427.4 (best) prio AA; W SZ 7580.1-7770.4 (best) prio - | sideways / sideways / down | 7246.4 |
| UK100 | 10906 | cyan | M DZ 10128-10497 (average) prio A | up / down / up | 10738 |
| JP225 | 60514 | red | W SZ 59290-62158 (best) prio AA; W SZ 62450-64831 (best) prio A | sideways / down / down | 59831 |
| BTCUSD | 46968 | green | M DZ 38505-42558 (best) prio - | sideways / sideways / sideways | 48413 |
| ETHUSD | 1523.8 | none | - | sideways / sideways / sideways | 1513.8 |
| BNBUSD | 452.8 | cyan | W SZ 555.1-599.42 (best) prio AA | sideways / down / sideways | 463.58 |
| ZECUSD | 707 | green | W DZ 451.75-548.21 (best) prio AA; M DZ 250.12-568.99 (best) prio AA | up / down / down | 721.18 |

## Tier A+

_None right now._

## Tier A

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| NZDUSD | D (deck) | EMA 8/20 | 67 | SELL STOP 0.53795 **TRIGGERED** | 0.53929 | 0.53528 | - | - | pull-back candle and the next candle have opposite colours (as in the deck); one of the first 3 pull-backs after the EMA cross; no strong opposing zone on its own time frame within 2R; price-action confluence (S/R level, trendline) | entry level already reached at 2026-12-23 22:00 UTC |
| NZDUSD | D (deck) | Follow the Footprints | 61 | SELL LIMIT 0.54136 | 0.54524 | 0.5336 | - | W SZ 0.54684-0.5506 (average) prio AA | weekly/monthly zone (average); zone priority AA (1 price-action concept); weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down | D zone 0.54136-0.5449: reversal, base 1, age 11 bars, achievement 3; W trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |
| UK100 | 1h (deck) | Follow the Footprints | 61 | BUY LIMIT 10723 | 10675 | 10818 | 4.26 | M DZ 10128-10497 (average) prio A | weekly/monthly zone (average); weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed | 1h zone 10678-10723: continuation, base 2, age 19 bars, achievement 3; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |

## Tier B (passes the rules, fewer enhancers)

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| UK100 | 4h | Follow the Footprints | 47 | BUY LIMIT 10801 | 10764 | 10874 | 3.4 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: explosive leg-out with follow-through | 4h zone 10770-10801: continuation, base 2, age 2 bars, achievement 1; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| XAUUSD | D (deck) | Follow the Footprints | 42 | SELL LIMIT 3677.9 | 3741.2 | 3551.3 | 3.57 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down; best-quality FTF: price arrives early after the zone formed; best-quality FTF: EMA20(D) support (zone near it) | D zone 3677.9-3731.8: continuation, base 1, age 2 bars, achievement 1; W trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |

## Rejected by the deck's rules

49 candidate setups failed at least one hard rule. Most common reasons:

- 16 x D trend is down: FTF trade not possible
- 16 x anticipated D trend at the zone is down: FTF trade not possible
- 12 x formed in a sideways structure
- 8 x no best/average weekly/monthly DZ to react from and weekly/monthly trend is not up
- 6 x engulfing candle has too much wick (not a leg candle)
- 6 x not formed at the extreme of a pivot
- 6 x not formed inside a best/average weekly or monthly DZ
- 5 x first candle has too much wick (not a leg candle)

Near misses (exactly one rule failed):

| Market | TF | Strategy | Side | Failed rule |
|---|---|---|---|---|
| JP225 | 4h | Inside Candle | short | formed in a sideways structure |
| SP500 | 4h | Follow the Footprints | short | only 1.4R to D DZ 7277.4-7349.2 (average) (deck needs 2:1 here) |
| XAGUSD | 1h | Follow the Footprints | short | price is coming from the opposing weekly/monthly zone W DZ 36.96-39.054 (best) |
| ZECUSD | D | EMA 8/20 | short | price is in or coming from the opposing weekly/monthly zone W DZ 451.75-548.21 (best) |
| NZDUSD | 1h | Follow the Footprints | short | only 2.8R to 1h DZ 0.53637-0.53717 (deck needs 3:1 here) |
| UK100 | 2h | Engulf | short | not formed inside a best/average weekly or monthly SZ |

_Technical screen only, not investment advice._
