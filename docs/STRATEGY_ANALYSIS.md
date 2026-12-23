> Written for the markets repos. The deck analysis, the critical review and the list of assumptions and gaps (section 10) apply to
> the stocks tab too; there the entry time frame is Daily, Weekly is the intermediate and Monthly the higher time frame.

# Strategy analysis: Supply/Demand Zone Swing Trading

Source: "Swing Trade Presentation" by Ravi Chandiramani (Indian-market course deck, 7-step process).
This document separates what the deck defines precisely (and what the code implements) from what is
discretionary, and flags weaknesses before any money is risked.

## 1. What the strategy is

A top-down, zone-based swing system:

1. **Weekend homework (3-5 hours):** scan about 140 stocks; draw fresh, high-quality weekly and monthly demand zones (DZ) and supply zones (SZ), plus "controlling" zones; set alerts just before the zones; flag stocks Green (reacting from a best/average DZ), Cyan (waiting) or Red (reacting from a best/average SZ).
2. **Daily pre-market:** review triggered alerts, recolour flags.
3. **Find a trade** in the Green/Red list with one of six lower-time-frame entry strategies: Breakout, Follow the Footprints (FTF), Engulf, Inside Candle, EMA 8/20, Pro Gap.
4. **Check the rules** and room to the opposing zone.
5. **Plan** entry, stop, target, position size.
6. **Enter**, 7. **Exit** at target or stop only.

## 2. Core concepts and how the code encodes them

| Deck concept | Deck rule | Implemented in |
|---|---|---|
| Zone | Base (small candles) then leg-out. DZ proximal = top of base bodies, distal = base low | `zones.detect_zones` |
| Strong zone | Explosive leg-out, gap leg-out, or average leg-out with follow-through | `zones.detect_zones` (reasons list) |
| Weak zone | Weak leg-out, no follow-through | same |
| Quality | Strength x position vs EMA 20 of the same time frame -> Best / Average / Low (table on the "Summary of Strong and Weak Zones" slide) | `zones._quality` |
| Fresh | Price has not returned to the zone | `Zone.fresh` |
| Controlling zone | Used for A / AA / AAA priority, **not defined in the slides provided** | see section 5 |
| RR | Minimum 2:1 to the opposing HTF zone or EMA 20 (D) | `risk.reward_risk` |
| Deeper entry | If RR < 2:1 move entry deeper | `risk.deeper_entry` (closed form: `(target + rr*stop)/(1+rr)`) |
| Risk per trade | 0.75% (10k spot account), 1-2% (5 lakh futures) | `risk.position_size` |
| Inside candle | Mother body >= 70% of range, inside candle fully inside, not too narrow; entry above inside high, stop below inside low | `patterns.inside_candle` |
| Engulf | Body covers >= 70% of previous body, wick <= 20% of range; entry beyond close, stop beyond both candles | `patterns.engulfing` |
| EMA 8/20 | EMA8 > EMA20, day-1 touches EMA20, day-2 closes higher; stop below both lows | `patterns.ema_8_20` |

## 3. What is NOT coded yet (roadmap)

| Strategy | Why it is harder |
|---|---|
| Trendline Breakout | Needs pivot detection and a valid-trendline test (3+ touches, ~45 degree slope, no opposite reaction candle, volume rise) |
| Rectangle Breakout | Needs 4+ reversal points between two horizontal lines |
| Follow the Footprints (10 rules) | Multi-time-frame: HTF zone or trend, ITF trend (up / sideways / down), LTF zone validity windows (4-5 days on 75/125 min, 10-15 days on daily; this version uses 8 days for intraday), RR >= 3:1 to opposing LTF zone |
| Pro Gap | "Good gap" and "good reaction" are not quantified |
| "Opposing HTF zone nearby" checks | Needs zone detection on weekly/monthly for every stock plus distance logic (zones.py gives the inputs) |

## 4. Where the deck is discretionary (cannot be fully automated)

- "Strong / explosive", "good gap", "good reaction", "not too narrow", "price is not too far from EMA 20": no numbers. The code picks defaults (all configurable in `detect_zones`): base candle body <= 50% of range, explosive leg-out = body >= 1.5x the 20-candle average body and >= 60% of range, "near EMA" = within 5%.
- Confluence with "any price action concept" (S&R, trendline, round numbers) and A / AA / AAA priority.
- "How to judge if a zone can be violated", "out of the box trades", "pyramiding", "8-12% ROI per month": these appear as slide titles only in the text provided, with no rules.

## 5. Critical review

1. **No evidence of edge in the deck.** There is no backtest, no trade count, no drawdown. The Goldman Sachs "220 profitable days out of 251" slide is institutional marketing, not evidence for this method. Backtest before trading real money.
2. **The arithmetic is only fine if accuracy holds.** With a strict 2:1 RR, break-even win rate is 33%. At the deck's "best accuracy" of 50-70%, expectancy is +0.5R to +1.1R per trade before costs; at 40% it falls to +0.2R, and brokerage, tax and slippage can erase that. Measure the real hit rate.
3. **Exit only at target or stop, never in between.** Simple and disciplined, but it ignores gaps through the stop. Size positions assuming the stop can be missed.
4. **"Expect to lose 100% of your capital"** next to "0.75% risk per trade": the second is a rule, the first is a mindset slide. Treat only the risk rule as operational.
5. **Zones are subjective by nature.** Two people draw different zones from the same chart. The code gives a consistent, repeatable version, not a "correct" one.

## 6. Suggested next steps

1. Run the scanner on live data and compare 5-10 results against your own charts.
2. Add a backtester (walk forward through past candles, record each setup's outcome by tier).

## 8. Applying it to forex, metals, oil and crypto (OANDA)

- **Time frames:** the deck's 75/125-minute entry candles are replaced by 1h, 2h, 3h, 4h, 6h, 8h, 12h and daily
  (this repo scans all eight and compares them on one screen). Higher time frames stay weekly and monthly. The deck's
  own entry time frames (forex/crypto 2h, 4h, daily; commodities 1h, 2h, daily) are only a `(deck)` label and an
  outline in the comparison. The deck gives no evidence that they perform better, so all eight time frames are
  scored and tiered alike. The scoreboard counts setups per time frame; it is not a performance measure.
- **Day start:** forex, gold, silver and WTI use the 17:00 New York day (OANDA's default; 02:00 Dubai in winter, 01:00 in
  US summer time); crypto uses 00:00 UTC (04:00 Dubai). Daily candles come from OANDA with dailyAlignment=17 in
  America/New_York and weekly candles start on Friday; 2h/3h/4h/6h/8h/12h are built from H1 on the same New York clock
  (`oanda.derive`), so they fit inside the daily candle and follow US daylight saving. I could not call OANDA from my
  environment, so check on the first run that the daily candles open at 22:00 UTC (winter) or 21:00 UTC (summer).
- **Recent zone for FTF:** 8 trading days for every intraday time frame (deck: 4-5), 10-15 for daily.
- **Flags:** green / red need price inside a fresh best or average weekly/monthly zone, or within 1 x daily ATR
  above its proximal line; cyan means within 3 x daily ATR. Distances are measured in ATR, not percent,
  because volatility differs a lot between EURUSD and BTCUSD.
- **Pro Gap** needs a real gap. Crypto CFDs trade around the clock and rarely gap; forex, gold and oil gap
  mostly at the Sunday-evening open. Expect few Pro Gap signals.
- **Volume** is OANDA tick volume (number of price updates), a rough proxy, not traded volume. Rectangle
  breakouts use it as the deck's "increase in volume" test.
- **Correlation:** six of the seven forex majors contain USD, and gold and silver move together. Several signals
  at once may be one bet. The deck's rule of at most 2 positions per side helps here.
- **Defaults to tune:** "explosive", "good gap", "not too narrow" and the ATR multiples are my numbers, not the
  deck's. Backtest each strategy per market before trusting it.
- **Data source:** OANDA is used because its REST API works from an unattended server. IC Markets offers candles
  only via the cTrader Open API (app registration, protobuf) or a running MetaTrader 5 terminal on Windows,
  neither of which suits GitHub Actions.

## 9. Rule engine (v0.3): what is a hard rule, what is scored

Read from the deck, slide by slide. **Hard rules** (fail = rejected, reason kept):

- Weekly/monthly context: price reacts from a best/average zone of the trade side (flag list); price is not inside an
  opposing weekly/monthly zone. EMA 8/20 and Pro Gap need no zone but may not be in or coming from an opposing one.
- Inside Candle: mother candle green/red, big versus recent candles, inside candle fully inside and not too narrow,
  not in a sideways structure.
- Engulf: both candles leg candles, 70% body cover, wick <= 20%, formed inside the zone, at the pivot extreme, not sideways.
- Breakouts: volume above the previous candle, no opposite reaction, valid rectangle (4+ reversal points) or trendline
  (3+ pivots, never closed through), price reacting from a zone of the trade side.
- EMA 8/20: daily HH-HL (LH-LL), EMA 8 beyond EMA 20, touch of EMA 20, higher (lower) close.
- Pro Gap: 4-5 day move, real gap, good reaction, extended from EMA 20 (D), untested.
- FTF: all 10 rules (see `ftf.py`), including recent/fresh/achievement and 3:1 to the opposing LTF zone.
- Room: at least 2:1 to the opposing zone or EMA 20 (D), otherwise a deeper entry, otherwise reject.
- Lifecycle: price crossing the stop before the entry rejects the trade; crossing the entry marks it TRIGGERED.

**Scored** (the deck's "probability enhancers"): zone quality and A/AA/AAA priority, EMA 20 (D) support or extension,
price-action confluence, halt before breakout, volume versus many previous candles, rectangle duration and tests,
trendline tests and recent pivots, no strong opposing LTF zone, no long-distance travel, mother body 70-80%,
pull-back colours and early pull-backs for EMA 8/20, Pro Gap inside a weekly/monthly zone, and FTF's 8 best-quality markers.

## 10. Assumptions and gaps (read before trading)

- **Weights and thresholds are mine.** The deck lists enhancers without numbers. Tiers order setups; they do not
  measure probability. Backtest before relying on them.
- **"Controlling zone"** is not defined in the slides. Heuristic used: the latest strong, untested-or-once-tested
  weekly/monthly zone whose leg-out broke a swing pivot. It only affects the A/AA/AAA label.
- **Not implemented:** trendline slope of about 45 degrees; "Deeper entry from an LTF zone" and "Meri Marzi" deeper
  entries (only the adjusted deeper entry); level-on-level Pro Gaps; "how to judge if a zone can be violated", "out of
  the box trades", pyramiding, view-point building (these are slide titles only in the text provided); the intraday
  3:15 pm exit (NSE rule); position sizing in the scanner (`risk.py` has it).
- **"Coming from"** an opposing zone is implemented as being inside it (all strategies) or, for EMA 8/20 and FTF, inside
  it or within 2 daily ATR of its proximal line.
- **Crypto data:** the Bitstamp request follows a public example (`step`, `limit`, `start`, `end`) and parses
  `timestamp/open/high/low/close/volume`; I could not call the API from this environment, so verify the first run.
  Binance (USDT-quoted) is only a fallback and may be blocked from US-based runners.
- **Volume** from OANDA is tick volume, a rough proxy.
- Six of seven forex majors contain USD and gold/silver move together; the 2-per-side shortlist does not correct for that.
