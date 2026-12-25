---
name: yahoo-finance
description: Query Yahoo Finance via the yfinance Python library — real-time quotes, historical prices, company profiles, key stats, financial statements, analyst ratings and price targets, ticker news, and symbol search. Use whenever the user asks about stock prices, tickers, market data, company fundamentals, earnings, dividends, financial news, or Yahoo Finance, even if they never mention yfinance or an API.
---

# Yahoo Finance data

Query Yahoo Finance market data and news with the bundled `scripts/yahoo_finance.py` wrapper around the `yfinance` Python library. Always fetch numbers through the script or `yfinance`; do not scrape Yahoo Finance HTML pages and never invent prices, ratios, or headlines.

## Setup

Requires Python 3 and the `yfinance` package. Check once per session:

```bash
python3 -c "import yfinance; print(yfinance.__version__)"
```

If it is missing, give the user the install command instead of silently changing their environment:

```bash
python3 -m pip install yfinance
```

When PyPI is unreachable, suggest a mirror flag such as `-i https://pypi.tuna.tsinghua.edu.cn/simple`. Run commands from this skill's directory (or pass the absolute path to the script).

## Choose a command

| User intent | Command | Example |
|-------------|---------|---------|
| Company name, unclear ticker, or keyword search | `search` | `python3 scripts/yahoo_finance.py search "Taiwan Semiconductor" --limit 5` |
| Current price, daily move, market cap, P/E | `quote` | `python3 scripts/yahoo_finance.py quote AAPL MSFT` |
| Historical prices or performance | `history` | `python3 scripts/yahoo_finance.py history AAPL --period 1mo --interval 1d` |
| Company overview, sector, website, margins | `profile` | `python3 scripts/yahoo_finance.py profile AAPL` |
| Income statement, balance sheet, cash flow | `financials` | `python3 scripts/yahoo_finance.py financials AAPL --statement income --frequency annual` |
| Analyst targets, ratings, upgrades, earnings dates | `analyst` | `python3 scripts/yahoo_finance.py analyst AAPL --limit 8` |
| Recent ticker news | `news` | `python3 scripts/yahoo_finance.py news AAPL --count 5` |

Key options:

- `history`: `--period` (`1d`, `5d`, `1mo`, `3mo`, `6mo`, `1y`, `2y`, `5y`, `10y`, `ytd`, `max`; default `1mo`), or `--start` / `--end` as `YYYY-MM-DD`, `--interval` (default `1d`), `--prepost`, `--tail N`. Prices are auto-adjusted by default.
- `financials`: `--statement income|balance|cashflow` (default `income`), `--frequency annual|quarterly|ttm` (default `annual`). TTM is not available for balance sheets.
- `news`: `--count N` (default `10`), `--tab news|all|press-releases` (default `news`).
- `search`: `--limit N` quote matches, `--news N` news items.
- `quote` and `history` accept multiple symbols in one call; requests run sequentially.

The script prints one JSON document to stdout and errors to stderr with a non-zero exit code. Parse the JSON and summarize it; do not dump raw JSON to the user unless they ask.

## Workflow

1. **Resolve the symbol.** If the user gives a company name or a local code without an exchange suffix, run `search` or consult [references/tickers.md](references/tickers.md). Do not guess a suffix for a bare numeric code.
2. **Run the smallest command that answers the question.** Use a short period by default for `history` (for example `5d` or `1mo`) and add `--tail` when only the latest bars matter. Use `profile` for a one-symbol overview; `quote` for a quick price check.
3. **Verify the result.** Check that rows/articles are non-empty and that dates, currency, and units make sense. If a call returns no data, run `search` and retry once with a corrected ticker; if still empty, say so plainly.
4. **Summarize for the user.** Reply in the user's language, state that data comes from Yahoo Finance, and keep only the figures relevant to the question.

## Symbol formats

Yahoo symbols use exchange suffixes; the script uppercases them, strips a leading `$`, and converts `.SH` to `.SS`.

- US: `AAPL`, `MSFT`, `BRK-B`
- Shanghai: `600519.SS` (not `.SH`); Shenzhen: `000001.SZ`; Hong Kong: `0700.HK`
- Taiwan: `2330.TW` / `.TWO`; Japan: `7203.T`; London: `HSBA.L`
- Indices: `^GSPC`, `^IXIC`, `^HSI`, `^N225`; FX: `EURUSD=X`; crypto: `BTC-USD`

Read [references/tickers.md](references/tickers.md) when the user names an exchange, supplies a local code, or the suffix is uncertain.

## Present results

- **Quote:** lead with price, change and percent change, and currency; add market cap, P/E, volume, or 52-week range only when relevant. Include the timestamp from the output.
- **History:** report the date range, first and last close, percent move, and high/low; a compact table is fine for a few rows. Do not list hundreds of rows unless asked. Mention that prices are auto-adjusted.
- **Financials:** state the period end dates, frequency, currency, and units when known. Do not compare annual and quarterly figures as if they were the same frequency.
- **Analyst:** summarize price targets and recommendation ratings, and note that these are analyst estimates.
- **News:** group by `title — publisher · date [link](url)`. Summarize only the title/summary in the response; do not claim to have read the full article.
- Market data from Yahoo Finance may be delayed and is not investment advice.

## Limits and troubleshooting

- **Missing package:** install `yfinance` as shown above; the script never installs packages itself.
- **No data / wrong ticker:** try `search`, verify the exchange suffix, and retry once. Delisted or unsupported symbols return an error.
- **Network or SSL/DNS errors:** Yahoo endpoints must be reachable. Configure `HTTPS_PROXY`/`HTTP_PROXY` if a proxy is needed, and avoid rapid repeated calls.
- **SQLite cache error (`disk I/O error` / database errors):** set `YF_CACHE_DIR` to a writable directory and rerun, for example `YF_CACHE_DIR=/tmp/py-yfinance python3 scripts/yahoo_finance.py quote AAPL`.
- `yfinance` is an unofficial interface to Yahoo Finance; endpoints can change or rate-limit. Keep calls sequential and small. This skill does not cover streaming/WebSocket feeds, trading, options chains, holders, or screeners; use `yfinance` directly only if the user explicitly needs those.
