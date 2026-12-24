> **Live page:** https://mhayat23.github.io/Swg-scan-Trd/  (the code and project name are "Swing Setup")

# swing-setup

Ravi Chandiramani's supply/demand-zone swing course ("Swing Setup") as code. One public GitHub repo, one web page with
**five tabs**:

| Tab | What it shows | Updates |
|---|---|---|
| **Deck time frames** | 17 markets, each only on the deck's own entry time frames (forex and crypto 2h, 4h, D; commodities and indices 1h, 2h, D) | hourly |
| **1h · 2h · 4h · Daily** | 17 markets, all four time frames on every market, no cap | hourly |
| **3h · 6h · 8h · 12h · Daily** | 17 markets, all five time frames on every market | hourly |
| **All time frames** | 17 markets × all eight time frames side by side, the deck's own outlined | hourly |
| **Stocks** | 83 stocks (39 US, 14 UAE, 30 PSX), Daily entry, Weekly intermediate, Monthly higher time frame | once a day |

High-probability setups (A+ and A) come first on every tab and in their own files.

> Technical screening only. Not investment advice. Tested on synthetic data and fake data providers (88 tests),
> **not** on live prices and **not** backtested. A tier is a ranking, not a win rate, and the comparison tabs count
> setups, not results.

## How the tabs relate

The four markets tabs come from **one scan**: every market is scanned once on 1h, 2h, 3h, 4h, 6h, 8h, 12h and Daily, and each tab
is a view of those results. A time frame is judged independently of the others, so a tab shows exactly what a separate
scan of just its time frames would show (a test checks this). Each tab has its own shortlist (at most 2 trades per side) made
from the setups inside it, so the *Deck time frames* shortlist contains only deck time frames. The *All time frames* tab already
contains the other three; the extra tabs are the same data filtered. The Stocks tab is a separate scan with its own data.

## Markets and data

| Markets | Source |
|---|---|
| EURUSD, GBPUSD, USDJPY, USDCHF, AUDUSD, USDCAD, NZDUSD, XAUUSD, XAGUSD, WTI | **Yahoo Finance** until you add an OANDA token (`EURUSD=X` ... , `XAUUSD=X` with `GC=F` as backup, `XAGUSD=X` / `SI=F`, `CL=F`); OANDA once the secret `OANDA_API_TOKEN` exists |
| SP500, UK100, JP225 | **Yahoo Finance** (`^GSPC`, `^FTSE`, `^N225`, cash indices) until you add an OANDA token; then OANDA (`SPX500_USD`, `UK100_GBP`, `JP225_USD`; index CFDs exist only in some account regions, check with `--list-instruments`) |
| BTCUSD, ETHUSD | Bitstamp public API (no key), Binance market-data host as fallback |
| BNBUSD, ZECUSD | Binance market-data host (no key; priced in USDT) |
| 39 US, 14 UAE (DFM, ADX), 30 PSX stocks | Yahoo Finance only (PSX data portal first for PSX); your own CSV files in `data/` as the last fallback. Stocks Yahoo has no data for were removed from the list |

Everything is free: Yahoo, Bitstamp and Binance need no key, a practice OANDA account gives a free token if you want it later, and a
public GitHub repo has free Actions and free Pages.

### Yahoo first, OANDA later

`MARKET_DATA` (a repository variable, Settings > Secrets and variables > Actions > Variables) chooses the source of the 13 forex,
metal, oil and index markets: `auto` (default: OANDA when the secret `OANDA_API_TOKEN` exists, otherwise Yahoo; a market OANDA
cannot deliver falls back to Yahoo), `yahoo` (always Yahoo) or `oanda` (OANDA only). So the first run works with no token.
Check the data after it ran:

* Open the run in the Actions tab: the *Run summary* lists one `Data ...` line per market with the source, last candle time and
  last close. Compare the last close with your chart.
  `python -m zoneswing.yahoo` prints the same table on your own computer.
* Then compare a few zones on the page with your own chart. If they differ, add the OANDA token (below) and run again; nothing else changes.

What differs on Yahoo (all of this is unverified on live data, I could not reach Yahoo from where I built it):

* Hourly history is only about 730 days, so 1h to 12h zones and the zone-age rules use that; Daily, Weekly and Monthly go back about 12 years.
* Forex, gold, silver and WTI Daily candles are built from the hourly candles on the same 17:00 New York day clock as OANDA, so day
  starts stay 02:00 Dubai. Older history (before the hourly window) uses Yahoo's own daily candles, whose day starts near midnight London.
  Weekly and monthly candles are built from that series, so only their oldest part carries that offset.
* Indices are cash indices: candles only exist while the exchange is open, Daily is the exchange session candle, and 2h to 12h hold only
  session hours. They are not the 24-hour index CFDs OANDA offers, so the zones can differ.
* Yahoo forex has no volume; the breakout volume rule is skipped for it (a note says so).
* WTI is the front-month future (`CL=F`); the monthly roll leaves a price gap in the history. Gold and silver spot tickers on Yahoo
  are sometimes missing or thin: the futures (`GC=F`, `SI=F`) are used then, and the data line shows which one.
* Prices are Yahoo's quotes, not a broker's. Always check the entry on the broker you trade.
* Yahoo is unofficial: it can rate-limit or change. A market that cannot be loaded shows as `NO DATA` in the run summary; the rest go on.

**Day start:** forex, gold, silver, WTI and indices start the day at 17:00 New York (02:00 Dubai in winter, 01:00 while the US is
on summer time). Crypto starts at 00:00 UTC (04:00 Dubai). Stocks use each exchange's daily candle; Weekly candles end on Friday.
For the OANDA markets 1h comes from OANDA and 2h to 12h are built from it on the New York clock; for crypto 2h, 4h, 6h and 12h come
from the exchange, 3h and 8h are built from hourly candles.

## Strategies (all from the deck)

Inside Candle, Engulf, Rectangle Breakout, Trendline Breakout, EMA 8/20, Pro Gap and Follow the Footprints (both sides). EMA 8/20
and Pro Gap are Daily-only (the deck defines them on the daily chart); the others run on every scanned time frame.

1. **Hard rules** from the deck reject a setup and the reason is kept: price must react from a best/average Weekly or Monthly zone,
   not inside an opposing zone, breakout volume above the previous candle, no opposite reaction, engulf formed at the zone, Follow
   the Footprints' 10 rules (3:1 to the opposing lower-time-frame zone, Daily EMA 20 rule, fresh zone, and so on).
2. **Room**: at least 2:1 to the nearest opposing zone (Daily, Weekly and Monthly zones for intraday entries; Weekly and Monthly for
   Daily entries; Follow the Footprints on 1h-12h checks Daily zones too) or EMA 20 (D) when price is extended; otherwise the deck's
   adjusted deeper entry, otherwise rejected.
3. **Score 0-100** from the deck's probability enhancers, then **tier** A+ (70+), A (50-69), B.
4. **Shortlist**: at most 2 trades per side, one per market (the deck's position limit).
5. A setup is checked against the candles after the pattern: stop hit before entry = dropped, entry reached = TRIGGERED.

**Zone age (Follow the Footprints):** 1h, 2h, 4h at most 5 trading days; 3h, 6h, 8h, 12h at most 10; Daily 15 (the upper ends of
your 4-5 / 8-10 and the deck's 10-15). Change `ZONE_RECENT_DAYS` in `src/zoneswing/params.py`. Other strategies have no age limit
(zones must be unviolated and tested at most once).

**Stocks:** Breakout stops are exactly the breakout candle's low (high for a breakdown). Shorts are generated for US stocks only;
UAE and PSX stocks are long-only (`allow_short_markets` in `config.json`). A stock with no data, or under about 2 years of Daily
history, is listed in the yellow notice at the top of its tab; add a CSV as described in `data/README.md`.

Every number that turns a deck word ("extended", "good gap") into a figure is in `src/zoneswing/params.py`; they are my translations,
not the deck's. `docs/STRATEGY_ANALYSIS.md` lists the deck's gaps and my assumptions (the 45° trendline slope is not implemented;
"controlling zone" is a heuristic).

## Set it up on GitHub (public, free)

1. **OANDA token (optional, later):** only if the Yahoo data is not good enough. Open a free practice account at oanda.com, then Manage API Access > Generate token. Keep it private. Skip this on the first run.
2. **Create the repo.** On github.com create a **public** repository named `swing-setup` (GitHub names cannot contain spaces).
   Upload everything from this folder: **Add file > Upload files**, drag in all files and folders **including the hidden `.github`
   folder**, then **Commit changes**. (If `.github` does not upload, create `.github/workflows/markets-scan.yml` and
   `stocks-scan.yml` by hand with **Add file > Create new file** and paste the contents.)
3. **Secret (only when you have the OANDA token):** Settings > Secrets and variables > Actions > *New repository secret*: name `OANDA_API_TOKEN`, value your token.
   Optional variable `OANDA_ENV` = `live` if the token is from a live account (default `practice`).
4. **Settings > Actions > General > Workflow permissions > Read and write permissions**, save.
5. **Settings > Pages > Build and deployment:** Source *Deploy from a branch*, Branch `main`, folder `/docs`, save.
6. **Actions tab:** run *markets-scan* and *stocks-scan* once with **Run workflow**. After a few minutes your page is at
   `https://YOUR-USERNAME.github.io/swing-setup/` with all five tabs. Markets refresh hourly, stocks Tuesday to Saturday at 06:30 Dubai time.

Public means anyone can see the setups the scanner finds and the repo history; keep anything personal out. If you add an OANDA token later it stays private
because it lives only in the Actions secret.

## Run locally

```bash
pip install -e ".[dev,stocks]" && pytest
pip install -e ".[yahoo]"                                   # Yahoo data for the 13 OANDA markets (no token)
python -m zoneswing.yahoo                                    # check what Yahoo returns for them
# with an OANDA token instead: export OANDA_API_TOKEN=...  OANDA_ENV=practice
python -m zoneswing.suite --out results --site docs          # 17 markets, writes the four markets tabs
python -m zoneswing.suite --markets BTCUSD,XAUUSD            # a subset
OANDA_ACCOUNT_ID=... python -m zoneswing.suite --list-instruments
python -m zoneswing.stocks.scan                              # the 83 stocks, writes results/stocks and docs/stocks.html
python -m zoneswing.stocks.scan --demo                       # random sample prices (do not commit the output)
```

Change the stock list in `stocks.csv` (columns `ticker,name,market,yahoo,shariah`; `shariah` is the small tag: Shariah, Non-Shariah or Disputed, blank for none; Yahoo symbols: US as is, PSX `.KA`, DFM and ADX `.AE`).

## Layout

| Path | Purpose |
|---|---|
| `docs/index.html` | the tab page (GitHub Pages); `deck.html`, `1h-4h.html`, `3h-12h.html`, `all.html`, `stocks.html` are the tabs |
| `results/<tab>/` | per tab: `high_probability.md`, `all_setups.md`, `comparison.md`; `results/stocks/` also has `setups.csv` |
| `src/zoneswing/suite.py` | one scan, four tab views |
| `src/zoneswing/scan.py`, `compare.py` | scan pipeline, lifecycle check, tiered reports, the comparison grid |
| `src/zoneswing/setups.py`, `ftf.py`, `context.py`, `zones.py`, `trend.py`, `patterns.py` | the deck-rule engine |
| `src/zoneswing/oanda.py`, `yahoo.py`, `crypto.py`, `data.py`, `markets.py`, `params.py` | data sources, market list, tunable numbers |
| `src/zoneswing/stocks/` | stock list, Yahoo / PSX / CSV loaders, stocks scan and page |
| `stocks.csv`, `config.json`, `data/` | the stock list, stock settings, your own CSV price files |
| `.github/workflows/` | `markets-scan.yml` (hourly), `stocks-scan.yml` (daily) |

## Before you trust it

1. Run it once and compare a few flags and setups with your own charts. A platform with another day start shows slightly different zones.
2. Check entries on the broker you actually trade; feeds differ slightly. UAE and PSX data from Yahoo can be patchy.
3. Backtest. The deck gives no performance evidence, and which time frame works best is unknown until you do.

## Stop distance

Every stop is placed the pattern's own stop (candle low/high or beyond the zone) **plus 0.5 ATR** of the trade time frame, so it sits
further from the entry. The 2R target is measured from the wider stop, so targets are also further away and a few setups
that needed the nearer target no longer pass the room-to-the-next-zone rule. Change `stop_extra_atr` in
`src/zoneswing/params.py` (0 = the bare pattern stop, 1.0 = a full ATR of extra room).
