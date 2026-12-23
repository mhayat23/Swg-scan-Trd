# Manual price files (only for stocks with no automatic data)

If the scan reports **NO DATA** for a stock, put its daily price history here
as a CSV file named exactly like the ticker in `stocks.csv`:

```
data/SPACE42.AE.csv
data/MARI.KA.csv
```

The file needs one row per trading day with these columns (any order, any
capitalisation):

```
Date, Open, High, Low, Close, Volume
```

Exports from Investing.com (Date, Price, Open, High, Low, Vol., Change %) work
as they are, including volumes like `1.2M`. Volume is optional.

Rules:

- Dates are safest as `YYYY-MM-DD`. Day/month order like `03/04/2026` is guessed, so avoid it if you can.
- Use **daily** data. Weekly and Monthly candles are built from it.
- At least 60 days, ideally 3 or more years, so Weekly and Monthly zones can form.
- If the automatic download works later, it is merged with your file and the
  automatic prices win on any overlapping day.
- If you keep using a CSV only, it needs updating by hand. The results page
  marks a stock as old data when its last candle is more than 7 days old.
