#!/usr/bin/env python3
"""Query Yahoo Finance via yfinance and print normalized JSON.

Examples:
  python3 yahoo_finance.py search "Taiwan Semiconductor" --limit 5
  python3 yahoo_finance.py quote AAPL MSFT
  python3 yahoo_finance.py history AAPL --period 5d --tail 5
  python3 yahoo_finance.py profile AAPL
  python3 yahoo_finance.py financials AAPL --statement income --frequency quarterly
  python3 yahoo_finance.py analyst AAPL --limit 8
  python3 yahoo_finance.py news AAPL --count 5
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TIMEOUT_SECONDS = 15
PERIOD_CHOICES = ("1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max")
INTERVAL_CHOICES = ("1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h", "1d", "5d", "1wk", "1mo", "3mo")

QUOTE_FIELDS: Dict[str, Tuple[str, ...]] = {
    "name": ("longName", "shortName"),
    "price": ("regularMarketPrice", "currentPrice"),
    "previous_close": ("regularMarketPreviousClose", "previousClose"),
    "change": ("regularMarketChange",),
    "change_percent": ("regularMarketChangePercent",),
    "currency": ("currency",),
    "exchange": ("fullExchangeName", "exchange"),
    "quote_type": ("quoteType",),
    "market_state": ("marketState",),
    "market_cap": ("marketCap",),
    "trailing_pe": ("trailingPE",),
    "forward_pe": ("forwardPE",),
    "dividend_yield": ("dividendYield",),
    "beta": ("beta",),
    "eps": ("trailingEps",),
    "day_open": ("regularMarketOpen", "open"),
    "day_high": ("regularMarketDayHigh", "dayHigh"),
    "day_low": ("regularMarketDayLow", "dayLow"),
    "fifty_two_week_high": ("fiftyTwoWeekHigh",),
    "fifty_two_week_low": ("fiftyTwoWeekLow",),
    "volume": ("regularMarketVolume", "volume"),
    "average_volume": ("averageVolume",),
    "sector": ("sector",),
    "industry": ("industry",),
}

PROFILE_FIELDS: Dict[str, Tuple[str, ...]] = {
    "name": ("longName", "shortName"),
    "symbol": ("symbol",),
    "exchange": ("fullExchangeName", "exchange"),
    "currency": ("currency",),
    "quote_type": ("quoteType",),
    "sector": ("sector",),
    "industry": ("industry",),
    "country": ("country",),
    "website": ("website",),
    "full_time_employees": ("fullTimeEmployees",),
    "business_summary": ("longBusinessSummary",),
    "market_cap": ("marketCap",),
    "enterprise_value": ("enterpriseValue",),
    "trailing_pe": ("trailingPE",),
    "forward_pe": ("forwardPE",),
    "price_to_book": ("priceToBook",),
    "price_to_sales": ("priceToSalesTrailing12Months",),
    "peg_ratio": ("trailingPegRatio", "pegRatio"),
    "dividend_yield": ("dividendYield",),
    "payout_ratio": ("payoutRatio",),
    "beta": ("beta",),
    "fifty_two_week_high": ("fiftyTwoWeekHigh",),
    "fifty_two_week_low": ("fiftyTwoWeekLow",),
    "total_revenue": ("totalRevenue",),
    "revenue_per_share": ("revenuePerShare",),
    "revenue_growth": ("revenueGrowth",),
    "gross_margins": ("grossMargins",),
    "operating_margins": ("operatingMargins",),
    "profit_margins": ("profitMargins",),
    "ebitda_margins": ("ebitdaMargins",),
    "return_on_assets": ("returnOnAssets",),
    "return_on_equity": ("returnOnEquity",),
    "total_cash": ("totalCash",),
    "total_debt": ("totalDebt",),
    "debt_to_equity": ("debtToEquity",),
    "current_ratio": ("currentRatio",),
    "quick_ratio": ("quickRatio",),
    "book_value": ("bookValue",),
    "earnings_growth": ("earningsGrowth",),
    "earnings_quarterly_growth": ("earningsQuarterlyGrowth",),
    "free_cashflow": ("freeCashflow",),
    "operating_cashflow": ("operatingCashflow",),
    "target_mean_price": ("targetMeanPrice",),
    "target_high_price": ("targetHighPrice",),
    "target_low_price": ("targetLowPrice",),
    "recommendation_key": ("recommendationKey",),
    "recommendation_mean": ("recommendationMean",),
    "number_of_analyst_opinions": ("numberOfAnalystOpinions",),
}

STATEMENT_ATTRS = {
    ("income", "annual"): "income_stmt",
    ("income", "quarterly"): "quarterly_income_stmt",
    ("income", "ttm"): "ttm_income_stmt",
    ("balance", "annual"): "balance_sheet",
    ("balance", "quarterly"): "quarterly_balance_sheet",
    ("cashflow", "annual"): "cash_flow",
    ("cashflow", "quarterly"): "quarterly_cash_flow",
    ("cashflow", "ttm"): "ttm_cash_flow",
}

NEWS_TABS = {"news": "news", "all": "all", "press-releases": "press releases"}


class CliError(Exception):
    def __init__(self, message: str, code: int = 1) -> None:
        super().__init__(message)
        self.code = code


def _positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected an integer, got {value!r}") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be >= 1")
    return parsed


def _non_negative_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected an integer, got {value!r}") from exc
    if parsed < 0:
        raise argparse.ArgumentTypeError("must be >= 0")
    return parsed


def _fetched_at() -> str:
    now = _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0)
    return now.isoformat().replace("+00:00", "Z")


def _clean(value: Any) -> Any:
    """Convert pandas/numpy values into JSON-safe Python values."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return None if (math.isnan(value) or math.isinf(value)) else value
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return {str(key): _clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_clean(item) for item in value]
    if type(value).__name__ in ("NAType", "NaTType"):
        return None
    if hasattr(value, "item"):
        try:
            item = value.item()
            if item is not value:
                return _clean(item)
        except Exception:
            pass
    try:
        if bool(value != value):
            return None
    except Exception:
        pass
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:
            pass
    return str(value)


def _load_yfinance():
    try:
        import yfinance as yf
    except ImportError as exc:
        raise CliError(
            "yfinance is not installed. Install with: python3 -m pip install yfinance "
            "(if PyPI is unreachable, add -i https://pypi.tuna.tsinghua.edu.cn/simple). "
            f"Import error: {exc}",
            2,
        ) from exc

    cache_dir = os.environ.get("YF_CACHE_DIR")
    if cache_dir:
        path = Path(cache_dir).expanduser()
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise CliError(f"Cannot create YF_CACHE_DIR '{path}': {exc}", 1) from exc
        yf.set_tz_cache_location(str(path))
    return yf


def _normalize_symbol(raw: str) -> str:
    symbol = raw.strip()
    if symbol.startswith("$"):
        symbol = symbol[1:].strip()
    if not symbol:
        raise CliError("Empty ticker symbol.", 2)
    symbol = symbol.upper()
    if symbol.endswith(".SH"):
        symbol = symbol[:-3] + ".SS"
    return symbol


def _no_data_message(symbol: str, kind: str) -> str:
    return (
        f"Yahoo returned no {kind} for '{symbol}'. Check the ticker suffix "
        "(for example 600519.SS, 0700.HK, AAPL) or whether the symbol is delisted."
    )


def _hint_text(message: str) -> str:
    text = message.lower()
    hints: List[str] = []
    if "disk i/o" in text or "unable to open database" in text:
        hints.append("The yfinance SQLite cache is not writable here; set YF_CACHE_DIR to a writable directory and retry.")
    if any(token in text for token in ("ssl", "could not resolve", "name or service", "curl", "connection", "timed out", "timeout", "proxy", "network", "dns")):
        hints.append("Check network access to Yahoo Finance; yfinance respects HTTPS_PROXY/HTTP_PROXY if you need a proxy.")
    return " ".join(hints)


def _format_error(exc: Exception) -> str:
    if isinstance(exc, CliError):
        return str(exc)
    message = str(exc).strip() or type(exc).__name__
    if len(message) > 700:
        message = message[:700] + "..."
    hint = _hint_text(message)
    prefix = f"{type(exc).__name__}: {message}"
    return f"{prefix} {hint}" if hint else prefix


def _first(info: Dict[str, Any], keys: Tuple[str, ...]) -> Any:
    for key in keys:
        value = info.get(key)
        if value is not None:
            return value
    return None


def _extract_fields(info: Dict[str, Any], fields: Dict[str, Tuple[str, ...]]) -> Dict[str, Any]:
    return {out_key: _first(info, keys) for out_key, keys in fields.items()}


def _get_info(yf: Any, symbol: str) -> Dict[str, Any]:
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
    except Exception as exc:
        raise CliError(f"Failed to fetch Yahoo Finance info for '{symbol}': {_format_error(exc)}", 1) from exc
    if not isinstance(info, dict) or not info:
        raise CliError(_no_data_message(symbol, "info"), 1)
    return info


def _df_records(df: Any, limit: Optional[int] = None, from_tail: bool = False) -> List[Any]:
    if df is None:
        return []
    try:
        if getattr(df, "empty", True):
            return []
        frame = df
        if limit:
            frame = frame.tail(limit) if from_tail else frame.head(limit)
        records = frame.reset_index().to_dict(orient="records")
    except Exception:
        return _clean(df)
    return _clean(records)


def _provider_name(value: Any) -> Optional[str]:
    if isinstance(value, dict):
        for key in ("displayName", "name", "providerName", "title"):
            item = value.get(key)
            if isinstance(item, str) and item.strip():
                return item.strip()
        return None
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _url_of(value: Any) -> Optional[str]:
    if isinstance(value, dict):
        url = value.get("url")
        return url if isinstance(url, str) and url.strip() else None
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _normalize_news_item(item: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(item, dict):
        return None
    content = item.get("content") if isinstance(item.get("content"), dict) else item

    title = content.get("title") or item.get("title")
    publisher = (
        _provider_name(content.get("provider"))
        or _provider_name(content.get("publisher"))
        or _provider_name(item.get("publisher"))
        or _provider_name(item.get("provider"))
    )
    published = (
        content.get("pubDate")
        or content.get("displayTime")
        or item.get("pubDate")
        or item.get("providerPublishTime")
    )
    if isinstance(published, (int, float)):
        try:
            published = _dt.datetime.fromtimestamp(float(published), tz=_dt.timezone.utc).isoformat().replace("+00:00", "Z")
        except (OverflowError, OSError, ValueError):
            published = None
    link = (
        _url_of(content.get("canonicalUrl"))
        or _url_of(content.get("clickThroughUrl"))
        or _url_of(content.get("previewUrl"))
        or _url_of(item.get("link"))
        or _url_of(item.get("url"))
    )
    summary = content.get("summary") or content.get("description") or item.get("summary") or item.get("description")
    content_type = content.get("contentType") or item.get("type")

    if not title and not link:
        return None
    return _clean({
        "title": title,
        "publisher": publisher,
        "published_at": published,
        "link": link,
        "summary": summary,
        "type": content_type,
    })


def _normalize_news_list(items: Any) -> List[Dict[str, Any]]:
    articles: List[Dict[str, Any]] = []
    for item in items or []:
        article = _normalize_news_item(item)
        if article is not None:
            articles.append(article)
    return articles


def _combine_errors(errors: List[Dict[str, str]], label: str) -> str:
    if not errors:
        return f"No {label} data returned."
    if len(errors) == 1 and len(errors[0].get("error", "")) > 0:
        return errors[0]["error"]
    return f"All {label} requests failed: " + "; ".join(
        f"{item['symbol']}: {item['error']}" for item in errors
    )


def _history_rows(df: Any) -> List[Dict[str, Any]]:
    frame = df.reset_index()
    rows: List[Dict[str, Any]] = []
    for record in frame.to_dict(orient="records"):
        row: Dict[str, Any] = {}
        for key, value in record.items():
            name = str(key).lower()
            if name in ("date", "datetime", "index"):
                out_key = "date"
            else:
                out_key = name.replace(" ", "_")
            row[out_key] = value
        rows.append(_clean(row))
    return rows


def _history_summary(df: Any, rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    summary: Dict[str, Any] = {}
    if rows:
        summary["start_date"] = rows[0].get("date")
        summary["end_date"] = rows[-1].get("date")
    try:
        if "Close" in df and len(df) > 0:
            first = float(df["Close"].iloc[0])
            last = float(df["Close"].iloc[-1])
            summary["first_close"] = _clean(first)
            summary["last_close"] = _clean(last)
            summary["change_percent"] = _clean(((last - first) / first * 100.0) if first else None)
        if "High" in df and len(df) > 0:
            summary["high"] = _clean(float(df["High"].max()))
        if "Low" in df and len(df) > 0:
            summary["low"] = _clean(float(df["Low"].min()))
    except Exception:
        pass
    return summary


def cmd_search(args: argparse.Namespace) -> Dict[str, Any]:
    yf = _load_yfinance()
    try:
        result = yf.Search(args.query, max_results=args.limit, news_count=args.news)
    except Exception as exc:
        raise CliError(f"Search failed: {_format_error(exc)}", 1) from exc

    quotes: List[Dict[str, Any]] = []
    for quote in list(getattr(result, "quotes", []) or []):
        if not isinstance(quote, dict):
            continue
        quotes.append(_clean({
            "symbol": quote.get("symbol"),
            "name": quote.get("shortname") or quote.get("longname") or quote.get("longName") or quote.get("shortName"),
            "exchange": quote.get("exchDisp") or quote.get("exchange"),
            "quote_type": quote.get("quoteType") or quote.get("typeDisp"),
            "sector": quote.get("sector"),
            "industry": quote.get("industry"),
        }))
    news = _normalize_news_list(getattr(result, "news", []) or [])[: args.news]
    return {
        "command": "search",
        "fetched_at": _fetched_at(),
        "query": args.query,
        "quotes": quotes,
        "news": news,
    }


def cmd_quote(args: argparse.Namespace) -> Dict[str, Any]:
    yf = _load_yfinance()
    results: List[Dict[str, Any]] = []
    errors: List[Dict[str, str]] = []

    for raw in args.symbols:
        symbol = _normalize_symbol(raw)
        try:
            info = _get_info(yf, symbol)
            row = _extract_fields(info, QUOTE_FIELDS)
            price = row.get("price")
            prev = row.get("previous_close")
            if row.get("change") is None and isinstance(price, (int, float)) and isinstance(prev, (int, float)):
                row["change"] = price - prev
            if row.get("change_percent") is None and isinstance(row.get("change"), (int, float)) and isinstance(prev, (int, float)) and prev:
                row["change_percent"] = row["change"] / prev * 100.0
            if all(row.get(key) is None for key in ("price", "previous_close", "market_cap", "name")):
                raise CliError(_no_data_message(symbol, "quote data"), 1)
            results.append(_clean({"symbol": symbol, **row, "as_of": _fetched_at()}))
        except Exception as exc:
            errors.append({"symbol": symbol, "error": _format_error(exc)})

    if not results:
        raise CliError(_combine_errors(errors, "quote"), 1)
    output: Dict[str, Any] = {"command": "quote", "fetched_at": _fetched_at(), "results": results}
    if errors:
        output["errors"] = errors
    return output


def cmd_history(args: argparse.Namespace) -> Dict[str, Any]:
    yf = _load_yfinance()
    kwargs: Dict[str, Any] = {
        "interval": args.interval,
        "prepost": args.prepost,
        "auto_adjust": True,
        "actions": True,
        "timeout": TIMEOUT_SECONDS,
    }
    if args.period:
        kwargs["period"] = args.period
    if args.start:
        kwargs["start"] = args.start
    if args.end:
        kwargs["end"] = args.end
    if not (args.period or args.start or args.end):
        kwargs["period"] = "1mo"

    results: List[Dict[str, Any]] = []
    errors: List[Dict[str, str]] = []
    for raw in args.symbols:
        symbol = _normalize_symbol(raw)
        try:
            ticker = yf.Ticker(symbol)
            history = ticker.history(**kwargs)
            if history is None or getattr(history, "empty", True):
                raise CliError(_no_data_message(symbol, "price history"), 1)
            if args.tail:
                history = history.tail(args.tail)
            rows = _history_rows(history)
            results.append({
                "symbol": symbol,
                "row_count": len(rows),
                "summary": _history_summary(history, rows),
                "rows": rows,
            })
        except Exception as exc:
            errors.append({"symbol": symbol, "error": _format_error(exc)})

    if not results:
        raise CliError(_combine_errors(errors, "history"), 1)
    output: Dict[str, Any] = {"command": "history", "fetched_at": _fetched_at(), "results": results}
    if errors:
        output["errors"] = errors
    return output


def cmd_profile(args: argparse.Namespace) -> Dict[str, Any]:
    yf = _load_yfinance()
    symbol = _normalize_symbol(args.symbol)
    info = _get_info(yf, symbol)
    rows = _extract_fields(info, PROFILE_FIELDS)
    if all(value is None for value in rows.values()):
        raise CliError(_no_data_message(symbol, "profile data"), 1)
    return _clean({
        "command": "profile",
        "fetched_at": _fetched_at(),
        "symbol": symbol,
        **rows,
    })


def cmd_financials(args: argparse.Namespace) -> Dict[str, Any]:
    yf = _load_yfinance()
    symbol = _normalize_symbol(args.symbol)
    if args.statement == "balance" and args.frequency == "ttm":
        raise CliError("TTM is not available for balance sheets; choose annual or quarterly.", 2)
    attr = STATEMENT_ATTRS[(args.statement, args.frequency)]
    try:
        ticker = yf.Ticker(symbol)
        frame = getattr(ticker, attr)
    except Exception as exc:
        raise CliError(f"Failed to fetch {args.statement} statement for '{symbol}': {_format_error(exc)}", 1) from exc
    if frame is None or getattr(frame, "empty", True):
        raise CliError(_no_data_message(symbol, f"{args.frequency} {args.statement} statement"), 1)

    periods: List[Dict[str, Any]] = []
    for column in frame.columns:
        if hasattr(column, "strftime"):
            period = column.strftime("%Y-%m-%d")
        elif hasattr(column, "isoformat"):
            period = column.isoformat()
        else:
            period = str(column)
        items: Dict[str, Any] = {}
        for item, value in frame[column].items():
            items[str(item)] = value
        periods.append(_clean({"period": period, "items": items}))

    return {
        "command": "financials",
        "fetched_at": _fetched_at(),
        "symbol": symbol,
        "statement": args.statement,
        "frequency": args.frequency,
        "periods": periods,
    }


def cmd_analyst(args: argparse.Namespace) -> Dict[str, Any]:
    yf = _load_yfinance()
    symbol = _normalize_symbol(args.symbol)
    ticker = yf.Ticker(symbol)
    errors: List[str] = []

    def call(name: str, getter: Any) -> Any:
        try:
            return getter()
        except Exception as exc:
            errors.append(f"{name}: {_format_error(exc)}")
            return None

    price_targets = call("price_targets", lambda: ticker.analyst_price_targets)
    recommendations = call("recommendations", lambda: ticker.recommendations_summary)
    upgrades = call("upgrades_downgrades", lambda: ticker.upgrades_downgrades)
    earnings_dates = call("earnings_dates", lambda: ticker.earnings_dates)

    data = {
        "price_targets": _clean(price_targets) if isinstance(price_targets, dict) else _clean(price_targets),
        "recommendations": _df_records(recommendations),
        "upgrades_downgrades": _df_records(upgrades, limit=args.limit, from_tail=True),
        "earnings_dates": _df_records(earnings_dates, limit=args.limit),
    }
    has_data = bool(
        (isinstance(price_targets, dict) and any(v is not None for v in price_targets.values()))
        or data["recommendations"]
        or data["upgrades_downgrades"]
        or data["earnings_dates"]
    )
    if not has_data:
        detail = "; ".join(errors) if errors else _no_data_message(symbol, "analyst data")
        raise CliError(detail, 1)

    output: Dict[str, Any] = {
        "command": "analyst",
        "fetched_at": _fetched_at(),
        "symbol": symbol,
        **data,
    }
    if errors:
        output["errors"] = errors
    return output


def cmd_news(args: argparse.Namespace) -> Dict[str, Any]:
    yf = _load_yfinance()
    symbol = _normalize_symbol(args.symbol)
    tab = NEWS_TABS[args.tab]
    try:
        ticker = yf.Ticker(symbol)
        raw_news = ticker.get_news(count=args.count, tab=tab)
    except Exception as exc:
        raise CliError(f"Failed to fetch news for '{symbol}': {_format_error(exc)}", 1) from exc
    articles = _normalize_news_list(raw_news)[: args.count]
    return {
        "command": "news",
        "fetched_at": _fetched_at(),
        "symbol": symbol,
        "tab": args.tab,
        "articles": articles,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yahoo_finance.py",
        description="Query Yahoo Finance via yfinance and print JSON.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  yahoo_finance.py search \"Taiwan Semiconductor\" --limit 5\n"
            "  yahoo_finance.py quote AAPL MSFT\n"
            "  yahoo_finance.py history AAPL --period 5d --tail 5\n"
            "  yahoo_finance.py profile AAPL\n"
            "  yahoo_finance.py financials AAPL --statement income --frequency quarterly\n"
            "  yahoo_finance.py analyst AAPL --limit 8\n"
            "  yahoo_finance.py news AAPL --count 5"
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    search = sub.add_parser("search", help="Search quotes and news for a company name or keyword")
    search.add_argument("query", help="Company name, ticker, or keyword")
    search.add_argument("--limit", type=_positive_int, default=8, help="Max quote matches (default: 8)")
    search.add_argument("--news", type=_non_negative_int, default=5, help="Max news items (default: 5)")
    search.set_defaults(func=cmd_search)

    quote = sub.add_parser("quote", help="Fetch current quote and key valuation metrics")
    quote.add_argument("symbols", nargs="+", metavar="SYMBOL", help="Yahoo ticker symbol(s)")
    quote.set_defaults(func=cmd_quote)

    history = sub.add_parser("history", help="Fetch historical OHLCV prices")
    history.add_argument("symbols", nargs="+", metavar="SYMBOL", help="Yahoo ticker symbol(s)")
    history.add_argument("--period", choices=PERIOD_CHOICES, help="Period window (default: 1mo unless start/end given)")
    history.add_argument("--start", help="Start date YYYY-MM-DD (inclusive)")
    history.add_argument("--end", help="End date YYYY-MM-DD (exclusive)")
    history.add_argument("--interval", choices=INTERVAL_CHOICES, default="1d", help="Bar interval (default: 1d)")
    history.add_argument("--prepost", action="store_true", help="Include pre/post market data")
    history.add_argument("--tail", type=_positive_int, help="Keep only the latest N bars")
    history.set_defaults(func=cmd_history)

    profile = sub.add_parser("profile", help="Fetch company/fund profile and fundamentals summary")
    profile.add_argument("symbol", metavar="SYMBOL", help="Yahoo ticker symbol")
    profile.set_defaults(func=cmd_profile)

    financials = sub.add_parser("financials", help="Fetch income statement, balance sheet, or cash flow")
    financials.add_argument("symbol", metavar="SYMBOL", help="Yahoo ticker symbol")
    financials.add_argument("--statement", choices=("income", "balance", "cashflow"), default="income", help="Statement to fetch")
    financials.add_argument("--frequency", choices=("annual", "quarterly", "ttm"), default="annual", help="Reporting frequency")
    financials.set_defaults(func=cmd_financials)

    analyst = sub.add_parser("analyst", help="Fetch price targets, recommendations, upgrades, and earnings dates")
    analyst.add_argument("symbol", metavar="SYMBOL", help="Yahoo ticker symbol")
    analyst.add_argument("--limit", type=_positive_int, default=8, help="Max rows for upgrades/earnings dates (default: 8)")
    analyst.set_defaults(func=cmd_analyst)

    news = sub.add_parser("news", help="Fetch recent news articles for a ticker")
    news.add_argument("symbol", metavar="SYMBOL", help="Yahoo ticker symbol")
    news.add_argument("--count", type=_positive_int, default=10, help="Max articles (default: 10)")
    news.add_argument("--tab", choices=("news", "all", "press-releases"), default="news", help="News tab to query")
    news.set_defaults(func=cmd_news)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        output = args.func(args)
    except KeyboardInterrupt:
        print("error: interrupted", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"error: {_format_error(exc)}", file=sys.stderr)
        return exc.code if isinstance(exc, CliError) else 1
    print(json.dumps(_clean(output), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
