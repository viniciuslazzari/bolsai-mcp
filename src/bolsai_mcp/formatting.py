"""Format API responses for LLM consumption."""


def _fmt(val, style: str = "plain") -> str:
    """Format a number for display."""
    if val is None:
        return "—"
    v = float(val)
    if style == "brl":
        return f"R$ {v:,.2f}"
    if style == "pct":
        return f"{v:.2f}%"
    if style == "vol":
        if abs(v) >= 1e9:
            return f"{v / 1e9:.1f}B"
        if abs(v) >= 1e6:
            return f"{v / 1e6:.1f}M"
        if abs(v) >= 1e3:
            return f"{v / 1e3:.0f}K"
        return f"{v:,.0f}"
    if style == "ratio":
        return f"{v:.2f}"
    return f"{v:g}"


def format_quote(quote: dict, stats: dict) -> str:
    """Format stock quote + stats into a compact block."""
    ticker = quote.get("ticker", "?")
    lines = [f"{ticker}"]
    lines.append(f"Price: {_fmt(quote.get('close'), 'brl')}")

    change = quote.get("change")
    change_pct = quote.get("change_pct")
    if change is not None and change_pct is not None:
        sign = "+" if float(change) >= 0 else ""
        lines.append(f"Change: {sign}{_fmt(change, 'brl')} ({sign}{_fmt(change_pct, 'pct')})")

    lines.append(f"Date: {quote.get('trade_date', '—')}")

    low52 = stats.get("week_52_low")
    high52 = stats.get("week_52_high")
    if low52 is not None and high52 is not None:
        lines.append(f"52-week: {_fmt(low52, 'brl')} – {_fmt(high52, 'brl')}")

    ytd = stats.get("ytd_return_pct")
    if ytd is not None:
        sign = "+" if float(ytd) >= 0 else ""
        lines.append(f"YTD: {sign}{_fmt(ytd, 'pct')}")

    avg_vol = stats.get("avg_volume_52w")
    if avg_vol is not None:
        lines.append(f"Avg volume (52w): {_fmt(avg_vol, 'vol')}")

    return "\n".join(lines)


FUNDAMENTAL_GROUPS = {
    "VALUATION": [
        ("pl", "P/L", "ratio"),
        ("pvp", "P/VP", "ratio"),
        ("ev_ebitda", "EV/EBITDA", "ratio"),
        ("p_sr", "P/Receita", "ratio"),
        ("p_ativo", "P/Ativos", "ratio"),
    ],
    "PROFITABILITY": [
        ("roe", "ROE", "pct"),
        ("roa", "ROA", "pct"),
        ("roic", "ROIC", "pct"),
        ("net_margin", "Margem Líquida", "pct"),
        ("gross_margin", "Margem Bruta", "pct"),
        ("ebitda_margin", "Margem EBITDA", "pct"),
    ],
    "DEBT": [
        ("debt_equity", "Dívida/PL", "ratio"),
        ("net_debt_ebitda", "Dív. Líq./EBITDA", "ratio"),
        ("current_ratio", "Liquidez Corrente", "ratio"),
    ],
    "PER SHARE": [
        ("lpa", "LPA", "brl"),
        ("vpa", "VPA", "brl"),
        ("dividend_yield", "DY", "pct"),
    ],
}


def format_fundamentals(data: dict) -> str:
    """Format fundamentals into grouped sections."""
    ticker = data.get("ticker", "?")
    name = data.get("corporate_name", "")
    ref = data.get("reference_date", "—")
    price = data.get("close_price")

    lines = [f"{ticker} — {name}"]
    lines.append(f"Reference: {ref} | Price: {_fmt(price, 'brl')}")
    lines.append("")

    for group_name, fields in FUNDAMENTAL_GROUPS.items():
        lines.append(group_name)
        row = []
        for key, label, style in fields:
            val = data.get(key)
            row.append(f"  {label}: {_fmt(val, style)}")
        lines.extend(row)
        lines.append("")

    return "\n".join(lines).rstrip()


def format_comparison(items: list[dict], metrics: list[str] | None = None) -> str:
    """Format a side-by-side comparison table."""
    if not items:
        return "No data to compare."

    tickers = [d.get("ticker", "?") for d in items]

    if metrics is None:
        metrics = ["pl", "pvp", "ev_ebitda", "roe", "net_margin", "dividend_yield", "close_price"]

    label_map = {
        "pl": "P/L",
        "pvp": "P/VP",
        "ev_ebitda": "EV/EBITDA",
        "roe": "ROE",
        "roa": "ROA",
        "roic": "ROIC",
        "net_margin": "Net Margin",
        "gross_margin": "Gross Margin",
        "ebitda_margin": "EBITDA Margin",
        "dividend_yield": "DY",
        "close_price": "Price",
        "lpa": "LPA",
        "vpa": "VPA",
        "debt_equity": "Debt/Equity",
        "p_sr": "P/Revenue",
    }
    style_map = {
        "close_price": "brl",
        "lpa": "brl",
        "vpa": "brl",
        "roe": "pct",
        "roa": "pct",
        "roic": "pct",
        "net_margin": "pct",
        "gross_margin": "pct",
        "ebitda_margin": "pct",
        "dividend_yield": "pct",
    }

    col_w = 12
    header = f"{'Metric':<16s}" + "".join(f"{t:>{col_w}s}" for t in tickers)
    sep = "─" * len(header)
    lines = [f"Comparison: {' vs '.join(tickers)}", "", header, sep]

    for metric in metrics:
        label = label_map.get(metric, metric)
        style = style_map.get(metric, "ratio")
        row = f"{label:<16s}"
        for d in items:
            row += f"{_fmt(d.get(metric), style):>{col_w}s}"
        lines.append(row)

    return "\n".join(lines)


def format_dividends(data: dict) -> str:
    """Format dividend history."""
    ticker = data.get("ticker", "?")
    lines = [f"{ticker} — Dividends"]
    lines.append(f"Price: {_fmt(data.get('current_price'), 'brl')}")
    lines.append(f"DY (TTM): {_fmt(data.get('dividend_yield_ttm'), 'pct')}")
    lines.append(f"TTM/share: {_fmt(data.get('ttm_per_share'), 'brl')}")
    lines.append("")

    annual = data.get("annual_summary", [])
    if annual:
        lines.append("Annual Summary:")
        for a in annual[:5]:
            lines.append(
                f"  {a['year']}: {_fmt(a['total_per_share'], 'brl')}/share "
                f"({a['payments']} payments)"
            )
        lines.append("")

    payments = data.get("payments", [])
    if payments:
        lines.append("Recent Payments:")
        for p in payments[:10]:
            lines.append(f"  {p['ex_date']}  {p['type']:<12s}  {_fmt(p['value_per_share'], 'brl')}")

    return "\n".join(lines).rstrip()


def format_fii(fii: dict, distributions: dict | None = None) -> str:
    """Format FII details."""
    ticker = fii.get("ticker", "?")
    lines = [f"{ticker} — {fii.get('name', '')}"]
    lines.append(
        f"Segment: {fii.get('segment', '—')} | Management: {fii.get('management_type', '—')}"
    )
    lines.append("")
    lines.append(f"Price: {_fmt(fii.get('close_price'), 'brl')}")
    lines.append(f"Book value: {_fmt(fii.get('book_value_per_share'), 'brl')}")
    lines.append(f"P/VP: {_fmt(fii.get('pvp'), 'ratio')}")
    lines.append(f"DY (12m): {_fmt(fii.get('dividend_yield_12m'), 'pct')}")

    if distributions:
        payments = distributions.get("payments", [])
        if payments:
            lines.append("")
            lines.append("Recent Distributions:")
            for p in payments[:6]:
                lines.append(
                    f"  {p.get('reference_date', '—')}  "
                    f"{_fmt(p.get('value_per_share'), 'brl')}/share"
                )

    return "\n".join(lines).rstrip()


def format_macro(data: dict) -> str:
    """Format macro indicator data."""
    name = data.get("series_name", "?")
    points = data.get("data", [])

    lines = [name]
    if points:
        latest = points[0]
        lines.append(f"Latest: {latest.get('value')} ({latest.get('date')})")
        lines.append("")
        lines.append("Recent:")
        for p in points[:10]:
            lines.append(f"  {p['date']}: {p['value']}")

    return "\n".join(lines).rstrip()


def format_history(data: dict) -> str:
    """Format price history."""
    ticker = data.get("ticker", "?")
    prices = data.get("prices", [])

    if not prices:
        return f"{ticker}: No price data found."

    lines = [f"{ticker} — Price History ({len(prices)} days)", ""]
    lines.append(
        f"{'Date':<12s} {'Open':>10s} {'High':>10s} {'Low':>10s} {'Close':>10s} {'Volume':>12s}"
    )
    lines.append("─" * 68)

    for p in prices[:30]:
        lines.append(
            f"{p.get('trade_date', '—'):<12s} "
            f"{_fmt(p.get('open'), 'brl'):>10s} "
            f"{_fmt(p.get('high'), 'brl'):>10s} "
            f"{_fmt(p.get('low'), 'brl'):>10s} "
            f"{_fmt(p.get('close'), 'brl'):>10s} "
            f"{_fmt(p.get('volume'), 'vol'):>12s}"
        )

    if len(prices) > 30:
        lines.append(f"  ... {len(prices) - 30} more rows")

    return "\n".join(lines).rstrip()


def format_financials(data: dict) -> str:
    """Format financial statements with indentation."""
    ticker = data.get("ticker", "?")
    items = data.get("data", [])

    if not items:
        return f"{ticker}: No financial data found."

    lines = [f"{ticker} — Financial Statement", ""]

    for item in items[:50]:
        code = item.get("account_code", "")
        name = item.get("account_name", "")
        val = item.get("value")
        depth = code.count(".") if code else 0
        indent = "  " * depth
        lines.append(f"{indent}{code:<12s} {name:<40s} {_fmt(val, 'vol'):>14s}")

    if len(items) > 50:
        lines.append(f"  ... {len(items) - 50} more items")

    return "\n".join(lines).rstrip()


def format_companies(data: dict) -> str:
    """Format company list."""
    companies = data.get("data", [])
    total = data.get("total", len(companies))

    lines = [f"Found {total} companies:", ""]
    lines.append(f"{'Ticker':<8s} {'Company':<40s} {'Sector':<20s}")
    lines.append("─" * 70)

    for c in companies[:30]:
        lines.append(
            f"{c.get('ticker_primary', '—'):<8s} "
            f"{(c.get('corporate_name') or '—')[:38]:<40s} "
            f"{(c.get('sector') or '—')[:18]:<20s}"
        )

    if len(companies) > 30:
        lines.append(f"  ... {len(companies) - 30} more")

    return "\n".join(lines).rstrip()
