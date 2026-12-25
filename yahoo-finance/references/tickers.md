# Yahoo Finance ticker symbols

Yahoo symbols are case-insensitive, but pass them uppercase. Suffixes matter: an unsuffixed code refers to a US listing, while local listings carry an exchange suffix.

| Market | Format / suffix | Examples | Notes |
|--------|-----------------|----------|-------|
| US (NYSE, Nasdaq, etc.) | bare ticker | `AAPL`, `MSFT`, `SPY` | Class shares use a hyphen: `BRK-B`, `BF-B` |
| Shanghai Stock Exchange | `<code>.SS` | `600519.SS`, `601318.SS` | yfinance uses `.SS`, not `.SH` |
| Shenzhen Stock Exchange | `<code>.SZ` | `000001.SZ`, `300750.SZ` | |
| Hong Kong | `<code>.HK` | `0700.HK`, `9988.HK` | Zero-pad to four digits |
| Taiwan | `.TW` (TWSE), `.TWO` (TPEx) | `2330.TW`, `6488.TWO` | |
| Japan (Tokyo) | `.T` | `7203.T`, `6758.T` | |
| United Kingdom (London) | `.L` | `HSBA.L`, `VOD.L` | |
| Canada (Toronto) | `.TO` | `RY.TO`, `SHOP.TO` | |
| Australia (ASX) | `.AX` | `BHP.AX`, `CBA.AX` | |
| India | `.NS` (NSE), `.BO` (BSE) | `RELIANCE.NS`, `500325.BO` | |
| South Korea | `.KS` (KOSPI), `.KQ` (KOSDAQ) | `005930.KS` | |
| Europe | `.DE` XETRA, `.PA` Paris, `.AS` Amsterdam, `.SW` SIX, `.ST` Stockholm | `SAP.DE`, `MC.PA`, `ASML.AS` | Other European venues have their own suffixes |
| Indices | caret prefix | `^GSPC` (S&P 500), `^IXIC` (Nasdaq), `^DJI`, `^HSI`, `^N225`, `000001.SS` (SSE Composite) | |
| FX pairs | `<BASE><QUOTE>=X` | `EURUSD=X`, `USDCNY=X`, `JPY=X` | |
| Crypto | `<COIN>-USD` | `BTC-USD`, `ETH-USD` | Yahoo also lists other quote currencies |
| ETFs and funds | same as stock tickers | `SPY`, `QQQ`, `VOO`, `ARKK` | |

## Rules of thumb

- A local code is not always the same as the Yahoo symbol. For example, Shanghai codes need `.SS`; the script normalizes `.SH` to `.SS`.
- Do not guess an exchange suffix for a bare numeric code. Use `python3 scripts/yahoo_finance.py search "company name"` to confirm the listing, or ask the user which exchange they mean.
- A company can have an ADR and a local listing with different symbols, currencies, and liquidity (for example US-listed `TSM` versus Taiwan-listed `2330.TW`). Prefer the one the user asked about.
- Symbols that do not appear here can still exist on Yahoo Finance; search first.
