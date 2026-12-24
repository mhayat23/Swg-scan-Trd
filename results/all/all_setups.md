# All setups - 2026-12-24 02:06 UTC

## Flags

| Market | Price | Flag | Weekly/monthly zones | Trend M / W / D | EMA20 (D) |
|---|---|---|---|---|---|
| EURUSD | 1.0691 | red | W SZ 1.0786-1.09 (average) prio AA | down / sideways / down | 1.0775 |
| GBPUSD | 1.2771 | green | M DZ 1.2101-1.2895 (best) prio AA | sideways / down / down | 1.2886 |
| USDJPY | 161.74 | none | - | down / up / up | 161.06 |
| USDCHF | 0.8641 | cyan | W DZ 0.82846-0.83958 (best) prio AA; W SZ 0.88026-0.88505 (best) prio AA | up / up / up | 0.85886 |
| AUDUSD | 0.6513 | green | M DZ 0.64238-0.66177 (best) prio - | sideways / sideways / down | 0.65309 |
| USDCAD | 1.4352 | mixed | W DZ 1.4171-1.434 (best) prio AA; M SZ 1.4375-1.4793 (best) prio - | up / up / sideways | 1.4354 |
| NZDUSD | 0.5385 | cyan | W SZ 0.54684-0.5506 (average) prio AA | down / down / down | 0.53907 |
| XAUUSD | 3637.3 | cyan | W DZ 3250.5-3371.2 (best) prio AA; M DZ 2949.7-3342.3 (best) prio A | down / down / sideways | 3710.8 |
| XAGUSD | 42.235 | green | W DZ 36.96-39.054 (best) prio AA | down / down / down | 43.889 |
| WTI | 81.25 | mixed | M DZ 74.24-90.34 (best) prio AA; W SZ 82.82-88.09 (average) prio - | sideways / sideways / down | 82.031 |
| SP500 | 7378.1 | red | W SZ 7227.4-7427.4 (best) prio AA; W SZ 7580.1-7770.4 (best) prio - | sideways / sideways / down | 7246.4 |
| UK100 | 10906 | cyan | M DZ 10128-10497 (average) prio A | up / down / up | 10738 |
| JP225 | 60557 | red | W SZ 59290-62158 (best) prio AA; W SZ 62450-64831 (best) prio A | sideways / down / down | 59831 |
| BTCUSD | 47060 | green | M DZ 38505-42558 (best) prio - | sideways / sideways / sideways | 48413 |
| ETHUSD | 1529 | none | - | sideways / sideways / sideways | 1513.8 |
| BNBUSD | 453.7 | cyan | W SZ 555.1-599.42 (best) prio AA | sideways / down / sideways | 463.58 |
| ZECUSD | 707.7 | green | W DZ 451.75-548.21 (best) prio AA; M DZ 250.12-568.99 (best) prio AA | up / down / down | 721.18 |

## Tier A+

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| AUDUSD | 2h (deck) | Rectangle Breakout | 72 | BUY STOP 0.6513 | 0.65041 | 0.65308 | 7.56 | M DZ 0.64238-0.66177 (best) | best-quality weekly/monthly zone; price stayed inside the rectangle for 25+ candles; each line tested 3+ times; price halts before the breakout candle | volume not checked (no volume data) |
| GBPUSD | 2h (deck) | Trendline Breakout | 72 | BUY STOP 1.2771 | 1.2749 | 1.2817 | 3.17 | M DZ 1.2101-1.2895 (best) prio AA | best-quality weekly/monthly zone; zone priority AA (1 price-action concept); trendline tested 4+ times; trendline drawn through recent pivots | volume not checked (no volume data) |

## Tier A

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| NZDUSD | D (deck) | EMA 8/20 | 67 | SELL STOP 0.53795 **TRIGGERED** | 0.53929 | 0.53528 | - | - | pull-back candle and the next candle have opposite colours (as in the deck); one of the first 3 pull-backs after the EMA cross; no strong opposing zone on its own time frame within 2R; price-action confluence (S/R level, trendline) | entry level already reached at 2026-12-23 22:00 UTC |
| GBPUSD | 1h | Trendline Breakout | 65 | BUY STOP 1.2771 | 1.2752 | 1.281 | 3.67 | M DZ 1.2101-1.2895 (best) prio AA | best-quality weekly/monthly zone; zone priority AA (1 price-action concept); trendline tested 4+ times; price halts before the breakout candle | volume not checked (no volume data) |
| NZDUSD | D (deck) | Follow the Footprints | 61 | SELL LIMIT 0.54136 | 0.54524 | 0.5336 | - | W SZ 0.54684-0.5506 (average) prio AA | weekly/monthly zone (average); zone priority AA (1 price-action concept); weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down | D zone 0.54136-0.5449: reversal, base 1, age 11 bars, achievement 3; W trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |
| UK100 | 1h (deck) | Follow the Footprints | 61 | BUY LIMIT 10723 | 10675 | 10818 | 4.26 | M DZ 10128-10497 (average) prio A | weekly/monthly zone (average); weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed | 1h zone 10678-10723: continuation, base 2, age 19 bars, achievement 3; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| AUDUSD | 8h | Trendline Breakout | 53 | BUY STOP 0.65079 **TRIGGERED** | 0.6483 | 0.65577 | 2.91 | M DZ 0.64238-0.66177 (best) | best-quality weekly/monthly zone; trendline tested 4+ times; trendline drawn through recent pivots; price halts before the breakout candle | volume not checked (no volume data); entry level already reached at 2026-12-23 22:00 UTC |

## Tier B (passes the rules, fewer enhancers)

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| UK100 | 4h | Follow the Footprints | 47 | BUY LIMIT 10801 | 10764 | 10874 | 3.4 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: explosive leg-out with follow-through | 4h zone 10770-10801: continuation, base 2, age 2 bars, achievement 1; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| XAUUSD | D (deck) | Follow the Footprints | 42 | SELL LIMIT 3677.9 | 3741.2 | 3551.3 | 3.57 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down; best-quality FTF: price arrives early after the zone formed; best-quality FTF: EMA20(D) support (zone near it) | D zone 3677.9-3731.8: continuation, base 1, age 2 bars, achievement 1; W trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |
| NZDUSD | 3h | Follow the Footprints | 32 | SELL LIMIT 0.53969 | 0.54061 | 0.53786 | 3.5 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down; best-quality FTF: leg-out broke 2+ pivots; best-quality FTF: EMA20(D) support (zone near it) | 3h zone 0.53969-0.54051: reversal, base 1, age 69 bars, achievement 2; D trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |

## Rejected by the deck's rules

89 candidate setups failed at least one hard rule. Most common reasons:

- 26 x D trend is down: FTF trade not possible
- 26 x anticipated D trend at the zone is down: FTF trade not possible
- 23 x formed in a sideways structure
- 18 x first candle has too much wick (not a leg candle)
- 13 x no best/average weekly/monthly DZ to react from and weekly/monthly trend is not up
- 13 x not formed inside a best/average weekly or monthly DZ
- 12 x not formed at the extreme of a pivot
- 8 x price is coming from the opposing weekly/monthly zone W SZ 59290-62158 (best)

Near misses (exactly one rule failed):

| Market | TF | Strategy | Side | Failed rule |
|---|---|---|---|---|
| ZECUSD | 3h | Inside Candle | long | formed in a sideways structure |
| USDCAD | 1h | Trendline Breakout | short | only 0.0R to D DZ 1.4326-1.4405 (average) and no workable deeper entry |
| USDCAD | 2h | Trendline Breakout | short | only 0.0R to D DZ 1.4326-1.4405 (average) and no workable deeper entry |
| NZDUSD | 6h | Follow the Footprints | short | only 1.5R to 6h DZ 0.53625-0.53729 (deck needs 3:1 here) |
| EURUSD | 6h | Follow the Footprints | short | only 0.3R to 6h DZ 1.0667-1.0697 (deck needs 3:1 here) |
| SP500 | 4h | Follow the Footprints | short | only 1.4R to D DZ 7277.4-7349.2 (average) (deck needs 2:1 here) |
| UK100 | 8h | Follow the Footprints | long | only 0.8R to D SZ 10925-11026 (best) (deck needs 2:1 here) |
| XAGUSD | 1h | Follow the Footprints | short | price is coming from the opposing weekly/monthly zone W DZ 36.96-39.054 (best) |
| EURUSD | 1h | Trendline Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| EURUSD | 8h | Trendline Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| ZECUSD | D | EMA 8/20 | short | price is in or coming from the opposing weekly/monthly zone W DZ 451.75-548.21 (best) |
| USDCHF | 3h | Follow the Footprints | long | only 3.0R to 3h SZ 0.8654-0.86715 (deck needs 3:1 here) |
| XAGUSD | 8h | Follow the Footprints | short | price is coming from the opposing weekly/monthly zone W DZ 36.96-39.054 (best) |
| NZDUSD | 1h | Follow the Footprints | short | only 2.8R to 1h DZ 0.53637-0.53717 (deck needs 3:1 here) |
| UK100 | 2h | Engulf | short | not formed inside a best/average weekly or monthly SZ |

_Technical screen only, not investment advice._
