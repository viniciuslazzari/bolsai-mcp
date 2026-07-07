"""bolsai MCP server — Brazilian financial data for AI assistants.

10 tools for querying stock prices, fundamentals, dividends, FIIs,
macro indicators, and financial statements from the Brazilian market.
"""

import asyncio
import os
import sys

from mcp.server.fastmcp import FastMCP

from bolsai_mcp import client
from bolsai_mcp.client import BolsaiAPIError
from bolsai_mcp.formatting import (
    format_companies,
    format_comparison,
    format_dividends,
    format_fii,
    format_financials,
    format_fundamentals,
    format_history,
    format_macro,
    format_quote,
)

mcp = FastMCP("bolsai")


def _error(e: BolsaiAPIError) -> str:
    if e.status_code == 404:
        return f"Not found: {e.detail}"
    if e.status_code == 401:
        return "Invalid API key. Get one at https://usebolsai.com"
    if e.status_code == 429:
        return "Rate limit exceeded. Upgrade to Pro at https://usebolsai.com"
    return f"API error: {e.detail}"


# === Tool 1: Stock Quote ===


@mcp.tool()
async def get_stock_quote(ticker: str) -> str:
    """Get the current stock price with daily change, 52-week range, and YTD return.

    Args:
        ticker: Brazilian stock ticker (e.g. PETR4, VALE3, ITUB4)
    """
    try:
        quote, stats = await asyncio.gather(
            client.get_quote(ticker),
            client.get_stats(ticker),
        )
        return format_quote(quote, stats)
    except BolsaiAPIError as e:
        return _error(e)


# === Tool 2: Fundamentals ===


@mcp.tool()
async def get_fundamentals(
    ticker: str,
    reference_date: str | None = None,
) -> str:
    """Get fundamental indicators: P/L, P/VP, EV/EBITDA, ROE, margins, debt ratios, and more.

    Returns 27+ indicators for Brazilian stocks. Uses the latest available data
    unless a specific reference_date is provided.

    Args:
        ticker: Stock ticker (e.g. PETR4, VALE3)
        reference_date: Optional date (YYYY-MM-DD) for historical snapshot
    """
    try:
        data = await client.get_fundamentals(ticker, reference_date)
        return format_fundamentals(data)
    except BolsaiAPIError as e:
        return _error(e)


# === Tool 3: Compare Stocks ===


@mcp.tool()
async def compare_stocks(
    tickers: str,
    metrics: str | None = None,
) -> str:
    """Compare fundamental indicators across multiple stocks side by side.

    Args:
        tickers: Comma-separated tickers, 2-5 (e.g. "PETR4,VALE3,ITUB4")
        metrics: Optional comma-separated metrics to show (e.g. "pl,pvp,roe,dividend_yield").
                 Available: pl, pvp, ev_ebitda, roe, roa, roic, net_margin, gross_margin,
                 ebitda_margin, dividend_yield, close_price, lpa, vpa, debt_equity, p_sr
    """
    ticker_list = [t.strip().upper() for t in tickers.split(",") if t.strip()]
    if len(ticker_list) < 2:
        return "Need at least 2 tickers to compare."
    if len(ticker_list) > 5:
        return "Maximum 5 tickers for comparison."

    try:
        results = await asyncio.gather(
            *[client.get_fundamentals(t) for t in ticker_list],
            return_exceptions=True,
        )

        items = []
        errors = []
        for t, r in zip(ticker_list, results):
            if isinstance(r, Exception):
                errors.append(f"{t}: {r}")
            else:
                items.append(r)

        if not items:
            return "No data found for any of the tickers."

        metric_list = None
        if metrics:
            metric_list = [m.strip() for m in metrics.split(",")]

        output = format_comparison(items, metric_list)
        if errors:
            output += "\n\nErrors:\n" + "\n".join(f"  {e}" for e in errors)
        return output
    except BolsaiAPIError as e:
        return _error(e)


# === Tool 4: Dividends ===


@mcp.tool()
async def get_dividends(
    ticker: str,
    years: int = 3,
) -> str:
    """Get dividend history with yield, annual summary, and individual payments.

    Works for both stocks and FIIs. FII tickers (ending in 11) are auto-detected.

    Args:
        ticker: Stock or FII ticker (e.g. PETR4, HGLG11)
        years: Years of history (1-20, default 3)
    """
    try:
        data = await client.get_dividends(ticker, years)
        return format_dividends(data)
    except BolsaiAPIError as e:
        return _error(e)


# === Tool 5: Search Companies ===


@mcp.tool()
async def search_companies(
    query: str | None = None,
    sector: str | None = None,
) -> str:
    """Search for Brazilian listed companies by name or sector.

    Use list_sectors first to see valid sector names.

    Args:
        query: Search term for company name (e.g. "Petrobras", "banco")
        sector: Filter by sector (e.g. "Bancos", "Petróleo e Gás", "Energia Elétrica")
    """
    try:
        data = await client.list_companies(
            search=query,
            sector=sector,
            limit=30,
        )
        return format_companies(data)
    except BolsaiAPIError as e:
        return _error(e)


# === Tool 5b: List Sectors ===


@mcp.tool()
async def list_sectors() -> str:
    """List all available sectors with company counts.

    Use this to discover valid sector names for search_companies and screen_stocks.
    """
    try:
        data = await client.list_sectors()
        sectors = data.get("sectors", [])
        if not sectors:
            return "No sectors found."

        lines = [f"Available sectors ({data.get('total', len(sectors))}):", ""]
        for s in sectors:
            lines.append(f"  {s['count']:3d}  {s['name']}")
        return "\n".join(lines)
    except BolsaiAPIError as e:
        return _error(e)


# === Tool 6: Price History ===


@mcp.tool()
async def get_price_history(
    ticker: str,
    start: str | None = None,
    end: str | None = None,
    limit: int = 30,
) -> str:
    """Get historical OHLCV stock prices with adjusted values for splits and dividends.

    Data available from 1986 to present.

    Args:
        ticker: Stock ticker (e.g. PETR4)
        start: Start date (YYYY-MM-DD)
        end: End date (YYYY-MM-DD)
        limit: Max data points (default 30, max 5000)
    """
    try:
        data = await client.get_history(ticker, start, end, limit)
        return format_history(data)
    except BolsaiAPIError as e:
        return _error(e)


# === Tool 7: FII Details ===


@mcp.tool()
async def get_fii_details(ticker: str) -> str:
    """Get FII (Real Estate Fund) details: P/VP, dividend yield, NAV, and distributions.

    Args:
        ticker: FII ticker (e.g. HGLG11, KNRI11, MXRF11)
    """
    try:
        fii, distributions = await asyncio.gather(
            client.get_fii(ticker),
            client.get_fii_distributions(ticker, years=2),
            return_exceptions=True,
        )
        dist = distributions if not isinstance(distributions, Exception) else None
        return format_fii(fii, dist)
    except BolsaiAPIError as e:
        return _error(e)


# === Tool 8: Macro Indicator ===


@mcp.tool()
async def get_macro_indicator(
    indicator: str,
    limit: int = 30,
) -> str:
    """Get Brazilian macroeconomic indicator data.

    Args:
        indicator: One of: selic, selic_target, ipca, cdi, usd_brl, eur_brl
        limit: Number of data points (default 30)
    """
    valid = {"selic", "selic_target", "ipca", "cdi", "usd_brl", "eur_brl"}
    if indicator not in valid:
        return f"Invalid indicator. Choose from: {', '.join(sorted(valid))}"

    try:
        data = await client.get_macro_series(indicator, limit=limit)
        return format_macro(data)
    except BolsaiAPIError as e:
        return _error(e)


# === Tool 9: Financial Statements ===


@mcp.tool()
async def get_financial_statements(
    ticker: str,
    statement_type: str | None = None,
    report_type: str = "DFP",
    reference_date: str | None = None,
) -> str:
    """Get raw CVM financial statements (income, balance sheet, cash flow).

    Args:
        ticker: Stock ticker (e.g. PETR4)
        statement_type: DRE (income), BPA (assets), BPP (liabilities),
                       DFC_MI (cash flow), DVA (value added). Default: DRE.
        report_type: DFP (annual) or ITR (quarterly). Default: DFP.
        reference_date: Date (YYYY-MM-DD). Default: latest available.
    """
    st = statement_type or "DRE"
    try:
        data = await client.get_financials(
            ticker,
            statement_type=st,
            report_type=report_type,
            reference_date=reference_date,
        )
        return format_financials(data)
    except BolsaiAPIError as e:
        return _error(e)


# === Tool 10: Screen Stocks ===


@mcp.tool()
async def screen_stocks(
    filters: str | None = None,
    sector: str | None = None,
    sort: str = "market_cap",
    order: str = "desc",
    limit: int = 20,
) -> str:
    """Screen ALL Brazilian stocks by fundamental metrics. Scans ~264 companies in one call.

    Args:
        filters: Comma-separated filters like "pl_lt=15,roe_gt=10,dividend_yield_gt=5".
                 Supported metrics: pl, pvp, ev_ebitda, roe, roa, roic, net_margin,
                 gross_margin, ebitda_margin, dividend_yield, debt_equity, net_debt_ebitda,
                 market_cap, lpa, vpa, current_ratio, p_sr, cagr_revenue_5y, cagr_earnings_5y.
                 Use _gt (greater than) or _lt (less than) suffix.
        sector: Sector filter (e.g. "Bancos", "Energia Elétrica", "Petróleo e Gás")
        sort: Sort by metric (default: market_cap). Any filterable metric works.
        order: "asc" or "desc" (default: desc)
        limit: Max results (default 20)
    """
    params = {}
    if filters:
        for f in filters.split(","):
            key, _, val = f.strip().partition("=")
            if key and val:
                params[key] = val

    try:
        data = await client.screen(
            sector=sector,
            sort=sort,
            order=order,
            limit=limit,
            **params,
        )

        items = data.get("data", [])
        total_matching = data.get("total", len(items))

        if not items:
            filter_desc = filters or "none"
            return f"No stocks found matching filters: {filter_desc} (scanned 288 companies)."

        output = f"{total_matching} stocks match"
        if sector:
            output += f" in {sector}"
        if total_matching > len(items):
            output += f" (showing top {len(items)})"
        output += ":\n\n"

        output += format_comparison(items)
        return output
    except BolsaiAPIError as e:
        return _error(e)


def main():
    """Entry point for the bolsai MCP server."""
    api_key = os.environ.get("BOLSAI_API_KEY")
    if not api_key:
        print(
            "Error: BOLSAI_API_KEY environment variable is required.\n"
            "Get your free API key at https://usebolsai.com",
            file=sys.stderr,
        )
        sys.exit(1)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
