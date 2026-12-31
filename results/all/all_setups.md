# All setups - 1 Jan 2027, 02:30 Dubai time

## Flags

| Market | Price | Flag | Weekly/monthly zones | Trend M / W / D | EMA20 (D) |
|---|---|---|---|---|---|
| EURUSD | 1.0545 | green | M DZ 1.0182-1.0546 (best) prio - | down / sideways / sideways | 1.0708 |
| GBPUSD | 1.2667 | green | W DZ 1.2561-1.2635 (best) prio AA; M DZ 1.2101-1.2895 (best) prio AA | sideways / down / sideways | 1.2813 |
| USDJPY | 162.94 | none | - | down / up / up | 161.7 |
| USDCHF | 0.87395 | red | W SZ 0.88026-0.88505 (best) prio AA | up / up / up | 0.86257 |
| AUDUSD | 0.64729 | green | M DZ 0.64238-0.66177 (best) prio - | sideways / down / down | 0.65152 |
| USDCAD | 1.4464 | red | M SZ 1.4375-1.4793 (best) prio - | up / up / up | 1.4373 |
| NZDUSD | 0.53214 | cyan | W SZ 0.54684-0.5506 (average) prio AA | down / down / down | 0.53787 |
| XAUUSD | 3588.9 | cyan | W DZ 3250.5-3371.2 (best) prio AA; M DZ 2949.7-3342.3 (best) prio A | down / down / down | 3660.6 |
| XAGUSD | 42.54 | green | W DZ 36.96-39.054 (best) prio AA | down / down / down | 43.081 |
| WTI | 80.64 | mixed | M DZ 74.24-90.34 (best) prio AA; W SZ 82.82-88.09 (average) prio - | sideways / sideways / down | 81.016 |
| SP500 | 7266.9 | cyan | W SZ 7580.1-7770.4 (best) prio A | sideways / sideways / sideways | 7293.6 |
| UK100 | 10954 | green | W DZ 10473-10792 (best) prio AAA | up / sideways / up | 10804 |
| JP225 | 61010 | red | W SZ 59290-62158 (best) prio AA; W SZ 62450-64831 (best) prio A | sideways / down / up | 60137 |
| BTCUSD | 49357 | cyan | M DZ 38505-42558 (best) prio -; W SZ 59942-65610 (average) prio AA; W DZ 35002-37460 (average) prio A | sideways / sideways / up | 48810 |
| ETHUSD | 1594.4 | none | - | sideways / sideways / up | 1543.3 |
| BNBUSD | 462.2 | cyan | W SZ 555.1-599.42 (best) prio AA | sideways / down / up | 463.53 |
| ZECUSD | 1031.2 | red | W SZ 1130.8-1398.1 (best) prio - | up / down / sideways | 785.6 |

## Tier A+

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| ETHUSD | D (deck) | EMA 8/20 | 88 | BUY LIMIT 1535.2 (deeper; pattern entry 1594.4 has <2R room) | 1497.1 | 1611.3 | 0.17 | M DZ 1385.7-1821 (best) prio AA | price is inside a weekly/monthly zone of the trade side; that zone is best quality; pull-back candle and the next candle have opposite colours (as in the deck); one of the first 3 pull-backs after the EMA cross | - |
| XAGUSD | D (deck) | Trendline Breakout | 81 | BUY STOP 42.54 | 39.669 | 48.283 | 6.45 | W DZ 36.96-39.054 (best) prio AA | best-quality weekly/monthly zone; zone priority AA (1 price-action concept); trendline tested 4+ times; trendline drawn through recent pivots | - |
| UK100 | 4h | Follow the Footprints | 79 | BUY LIMIT 10801 | 10752 | 10898 | 2.57 | W DZ 10473-10792 (best) prio AAA | best-quality weekly/monthly zone; zone priority AAA (2 price-action concepts); weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up | 4h zone 10770-10801: continuation, base 2, age 12 bars, achievement 1; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |

## Tier A

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| USDJPY | 1h | Follow the Footprints | 58 | BUY LIMIT 162.44 | 162.32 | 162.66 | 10.88 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: leg-out broke 2+ pivots | 1h zone 162.37-162.44: continuation, base 3, age 13 bars, achievement 2; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| USDJPY | 3h | Follow the Footprints | 53 | BUY LIMIT 161.9 | 161.63 | 162.44 | 6.62 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: leg-out broke 2+ pivots | 3h zone 161.72-161.9: reversal, base 4, age 30 bars, achievement 3; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| USDJPY | 6h | Follow the Footprints | 53 | BUY LIMIT 161.87 | 161.59 | 162.41 | 6.63 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: leg-out broke 2+ pivots | 6h zone 161.72-161.87: continuation, base 1, age 15 bars, achievement 2; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| USDJPY | 12h | Follow the Footprints | 53 | BUY LIMIT 161.95 | 161.53 | 162.8 | 4.05 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: leg-out broke 2+ pivots | 12h zone 161.72-161.95: continuation, base 2, age 7 bars, achievement 3; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| USDJPY | D (deck) | Follow the Footprints | 53 | BUY LIMIT 161.93 | 161.44 | 162.93 | 3.49 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: leg-out broke 2+ pivots | 2 nearby level-on-level zones merged: entry at the deepest proximal line, stop beyond the lowest zone (upper zone entry would be 161.93); D zone 161.72-161.93: continuation, base 1, age 3 bars, achievement 3; W trend up |
| EURUSD | 1h | Engulf | 50 | BUY STOP 1.0545 | 1.0536 | 1.0563 | 18.06 | M DZ 1.0182-1.0546 (best) | best-quality weekly/monthly zone; EMA20(D): extended or taking support; no strong opposing zone on its own time frame within 2R; room of 3R or more | - |

## Tier B (passes the rules, fewer enhancers)

| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| NZDUSD | 3h | Follow the Footprints | 47 | SELL LIMIT 0.53686 | 0.53837 | 0.53384 | 3.2 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down; best-quality FTF: price arrives early after the zone formed; best-quality FTF: leg-out broke 2+ pivots | 3h zone 0.53686-0.53789: reversal, base 2, age 12 bars, achievement 3; D trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |
| NZDUSD | 2h (deck) | Follow the Footprints | 42 | SELL LIMIT 0.53703 | 0.53831 | 0.53447 | 3.36 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down; best-quality FTF: price arrives early after the zone formed; best-quality FTF: leg-out broke 2+ pivots | 2h zone 0.53703-0.53789: reversal, base 2, age 19 bars, achievement 2; D trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |
| NZDUSD | 4h (deck) | Follow the Footprints | 42 | SELL LIMIT 0.53729 | 0.53846 | 0.53495 | 3.9 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down; best-quality FTF: price arrives early after the zone formed; best-quality FTF: leg-out broke 2+ pivots | 2 nearby level-on-level zones merged: entry at the deepest proximal line, stop beyond the lowest zone (upper zone entry would be 0.53729); 4h zone 0.53729-0.53789: continuation, base 1, age 9 bars, achievement 2; D trend down |
| USDJPY | 2h (deck) | Follow the Footprints | 42 | BUY LIMIT 162.44 | 162.3 | 162.71 | 9.17 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: explosive leg-out with follow-through | 2h zone 162.37-162.44: reversal, base 1, age 6 bars, achievement 1; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| XAUUSD | 1h (deck) | Follow the Footprints | 42 | SELL LIMIT 3623.9 | 3643.6 | 3584.5 | 3.31 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down; best-quality FTF: price arrives early after the zone formed; best-quality FTF: explosive leg-out with follow-through | 1h zone 3623.9-3637.7: reversal, base 4, age 57 bars, achievement 1; D trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |
| USDJPY | 4h (deck) | Follow the Footprints | 37 | BUY LIMIT 162.47 | 162.09 | 163.23 | 3.16 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still up; best-quality FTF: price arrives early after the zone formed; best-quality FTF: no opposing LTF zone ahead | 4h zone 162.18-162.47: reversal, base 5, age 3 bars, achievement 1; D trend up; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down |
| XAUUSD | 2h (deck) | Follow the Footprints | 32 | SELL LIMIT 3616.9 | 3645.6 | 3559.4 | 2.03 | - | weekly/monthly trend and ITF trend both in the trade direction; anticipated ITF trend at the zone is still down; best-quality FTF: price arrives early after the zone formed; best-quality FTF: explosive leg-out with follow-through | 2h zone 3616.9-3637.7: reversal, base 5, age 29 bars, achievement 1; D trend down; resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up |

## Rejected by the deck's rules

89 candidate setups failed at least one hard rule. Most common reasons:

- 20 x no best/average weekly/monthly DZ to react from and weekly/monthly trend is not up
- 15 x formed in a sideways structure
- 11 x not formed at the extreme of a pivot
- 9 x first candle has too much wick (not a leg candle)
- 8 x price is coming from the opposing weekly/monthly zone W SZ 0.88026-0.88505 (best)
- 8 x not formed inside a best/average weekly or monthly DZ
- 8 x price is not reacting from a best/average weekly or monthly SZ
- 8 x price is coming from the opposing weekly/monthly zone W SZ 59290-62158 (best)

Near misses (exactly one rule failed):

| Market | TF | Strategy | Side | Failed rule |
|---|---|---|---|---|
| UK100 | 8h | Follow the Footprints | long | only 0.8R to D SZ 10925-11026 (best) (deck needs 2:1 here) |
| USDCHF | 1h | Follow the Footprints | long | price is coming from the opposing weekly/monthly zone W SZ 0.88026-0.88505 (best) |
| BTCUSD | D | Trendline Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| BTCUSD | 6h | Follow the Footprints | long | only 1.9R to 6h SZ 50094-52750 (deck needs 3:1 here) |
| BTCUSD | 12h | Follow the Footprints | long | only 2.2R to 12h SZ 51039-55004 (deck needs 3:1 here) |
| USDCHF | 2h | Follow the Footprints | long | price is coming from the opposing weekly/monthly zone W SZ 0.88026-0.88505 (best) |
| USDCHF | 3h | Follow the Footprints | long | price is coming from the opposing weekly/monthly zone W SZ 0.88026-0.88505 (best) |
| USDCHF | 4h | Follow the Footprints | long | price is coming from the opposing weekly/monthly zone W SZ 0.88026-0.88505 (best) |
| ZECUSD | 12h | Follow the Footprints | long | price is coming from the opposing weekly/monthly zone W SZ 1130.8-1398.1 (best) |
| USDCHF | D | Follow the Footprints | long | price is coming from the opposing weekly/monthly zone W SZ 0.88026-0.88505 (best) |
| BTCUSD | 3h | Follow the Footprints | long | no best/average weekly/monthly DZ to react from and weekly/monthly trend is not up |
| NZDUSD | 6h | Follow the Footprints | short | only 2.0R to 6h DZ 0.53073-0.53251 (deck needs 3:1 here) |
| NZDUSD | 12h | Follow the Footprints | short | only 0.3R to 12h DZ 0.53073-0.53203 (deck needs 3:1 here) |
| USDJPY | 4h | Rectangle Breakout | long | price is not reacting from a best/average weekly or monthly DZ |
| ETHUSD | 1h | Follow the Footprints | long | no best/average weekly/monthly DZ to react from and weekly/monthly trend is not up |

_Technical screen only, not investment advice._
