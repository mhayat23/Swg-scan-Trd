# All setups - 24 Dec 2026, 18:03 Dubai time

## Flags

| Market | Price | Flag | Weekly/monthly zones | Trend M / W / D | EMA20 (D) |
|---|---|---|---|---|---|
| EURUSD | 1.0704 | red | W SZ 1.0786-1.09 (average) prio AA | down / sideways / down | 1.0775 |
| GBPUSD | 1.2786 | green | M DZ 1.2101-1.2895 (best) prio AA | sideways / down / down | 1.2886 |
| USDJPY | 161.95 | none | - | down / up / up | 161.06 |
| USDCHF | 0.86367 | cyan | W DZ 0.82846-0.83958 (best) prio AA; W SZ 0.88026-0.88505 (best) prio AA | up / up / up | 0.85886 |
| AUDUSD | 0.65253 | green | M DZ 0.64238-0.66177 (best) prio - | sideways / down / down | 0.65309 |
| USDCAD | 1.434 | mixed | W DZ 1.4171-1.434 (best) prio AA; M SZ 1.4375-1.4793 (best) prio - | up / up / sideways | 1.4354 |
| NZDUSD | 0.53934 | cyan | W SZ 0.54684-0.5506 (average) prio AA | down / down / down | 0.53907 |
| XAUUSD | 3657.5 | cyan | W DZ 3250.5-3371.2 (best) prio AA; M DZ 2949.7-3342.3 (best) prio A | down / down / sideways | 3710.8 |
| XAGUSD | 42.47 | green | W DZ 36.96-39.054 (best) prio AA | down / down / down | 43.889 |
| WTI | 80.84 | mixed | M DZ 74.24-90.34 (best) prio AA; W SZ 82.82-88.09 (average) prio - | sideways / sideways / down | 82.031 |
| SP500 | 7378.1 | red | W SZ 7227.4-7427.4 (best) prio AA; W SZ 7580.1-7770.4 (best) prio - | sideways / sideways / down | 7246.4 |
| UK100 | 10946 | cyan | M DZ 10128-10497 (average) prio A | up / down / up | 10755 |
| JP225 | 60722 | red | W SZ 59290-62158 (best) prio AA; W SZ 62450-64831 (best) prio A | sideways / down / down | 59866 |
| BTCUSD | 48535 | cyan | M DZ 38505-42558 (best) prio -; W SZ 59942-65610 (average) prio AA; W DZ 35002-37460 (average) prio A | sideways / sideways / sideways | 48413 |
| ETHUSD | 1566.2 | none | - | sideways / sideways / sideways | 1513.8 |
| BNBUSD | 464.1 | cyan | W SZ 555.1-599.42 (best) prio AA | sideways / down / sideways | 463.58 |
| ZECUSD | 757.6 | cyan | W DZ 451.75-548.21 (best) prio AA; M DZ 250.12-568.99 (best) prio AA; W SZ 1130.8-1398.1 (best) prio - | up / down / down | 721.18 |

## Tier A+

_None right now._

## Tier A

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| NZDUSD | D (deck) | EMA 8/20 | 67 | SELL STOP 0.53795 **TRIGGERED** | 0.54098 | 0.5319 | - | - | pull-back candle and the next candle have opposite colours (as in the deck); one of the first 3 pull-backs after the EMA cross; no strong opposing zone on its own time frame within 2R; price-action confluence (S/R level, trendline) | entry level already reached at 2026-12-24 02:00 Dubai |
| NZDUSD | D (deck) | Follow the Footprints | 61 | SELL LIMIT 0.54136 | 0.54693 | 0.53022 | - | W SZ 0.54684-0.5506 (average) prio AA | weekly/monthly zone (average); zone priority AA (1 price-action concept); weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down | D zone 0.54136-0.5449: reversal, base 1, age 11 bars, achievement 3; W trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |

## Tier B (passes the rules, fewer enhancers)

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| UK100 | 1h (deck) | Follow the Footprints | 42 | BUY LIMIT 10794 | 10756 | 10870 | 3.45 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: leg-out broke 2+ pivots | 1h zone 10770-10794: continuation, base 5, age 15 bars, achievement 3; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |

## Rejected by the deck's rules

67 candidate setups failed at least one hard rule. Most common reasons:

- 20 x D trend is down: FTF trade not possible
- 20 x anticipated D trend at the zone is down: FTF trade not possible
- 13 x first candle has too much wick (not a leg candle)
- 11 x not formed at the extreme of a pivot
- 11 x no best/average weekly/monthly DZ to react from and weekly/monthly trend is not up
- 7 x formed in a sideways structure
- 7 x price is not reacting from a best/average weekly or monthly DZ
- 5 x price is inside the opposing higher-time-frame zone W DZ 1.4171-1.434 (best)

Near misses (exactly one rule failed):

| Market | TF | Strategy | Side | Failed rule |
|---|---|---|---|---|
| SP500 | 4h | Follow the Footprints | short | only 0.7R to D DZ 7277.4-7349.2 (average) (deck needs 2:1 here) |
| UK100 | 4h | Follow the Footprints | long | only 2.0R to D SZ 10925-11026 (best) (deck needs 2:1 here) |
| USDJPY | 2h | Follow the Footprints | long | only 0.0R to D SZ 161.8-162.26 (average) (deck needs 2:1 here) |
| ZECUSD | D | EMA 8/20 | short | price is in or coming from the opposing weekly/monthly zone W DZ 451.75-548.21 (best) |
| XAUUSD | D | Follow the Footprints | short | only 2.0R to D DZ 3422.2-3451.8 (deck needs 3:1 here) |
| NZDUSD | 2h | Rectangle Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| NZDUSD | 1h | Trendline Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| NZDUSD | 2h | Trendline Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| USDJPY | 4h | Follow the Footprints | long | only 0.1R to D SZ 161.8-162.26 (average) (deck needs 2:1 here) |
| EURUSD | 1h | Trendline Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| EURUSD | 4h | Trendline Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| EURUSD | 2h | Trendline Breakout | long | price is not reacting from a best/average weekly or monthly DZ |

_Technical screen only, not investment advice._
