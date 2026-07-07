"""Async HTTP client for the bolsai API."""

import os

import httpx

BASE_URL = os.environ.get("BOLSAI_BASE_URL", "https://usebolsai.com/api/v1")
API_KEY = os.environ.get("BOLSAI_API_KEY", "")
TIMEOUT = 30.0


class BolsaiAPIError(Exception):
    """Raised when the bolsai API returns a non-2xx response."""

    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"API error {status_code}: {detail}")


_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(
            base_url=BASE_URL,
            headers={"X-API-Key": API_KEY},
            timeout=TIMEOUT,
        )
    return _client


async def _request(method: str, path: str, **params) -> dict:
    """Make an API request and return parsed JSON."""
    client = _get_client()
    # Filter None params
    query = {k: v for k, v in params.items() if v is not None}
    resp = await client.request(method, path, params=query)
    if resp.status_code >= 400:
        try:
            body = resp.json()
            detail = body.get("detail", resp.text)
        except Exception:
            detail = resp.text
        raise BolsaiAPIError(resp.status_code, detail)
    return resp.json()


# === Companies ===


async def get_company(ticker: str) -> dict:
    return await _request("GET", f"/companies/{ticker}")


async def list_sectors() -> dict:
    return await _request("GET", "/companies/sectors")


async def list_companies(
    sector: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
) -> dict:
    return await _request(
        "GET",
        "/companies/",
        sector=sector,
        status=status,
        search=search,
        limit=limit,
    )


# === Stocks ===


async def get_quote(ticker: str) -> dict:
    return await _request("GET", f"/stocks/{ticker}/quote")


async def get_stats(ticker: str) -> dict:
    return await _request("GET", f"/stocks/{ticker}/stats")


async def get_history(
    ticker: str,
    start: str | None = None,
    end: str | None = None,
    limit: int = 252,
) -> dict:
    return await _request(
        "GET",
        f"/stocks/{ticker}/history",
        start=start,
        end=end,
        limit=limit,
    )


async def get_corporate_events(ticker: str) -> dict:
    return await _request("GET", f"/stocks/{ticker}/corporate-events")


# === Fundamentals ===


async def get_fundamentals(
    ticker: str,
    reference_date: str | None = None,
) -> dict:
    return await _request(
        "GET",
        f"/fundamentals/{ticker}",
        reference_date=reference_date,
    )


async def get_fundamentals_history(
    ticker: str,
    limit: int = 40,
) -> dict:
    return await _request(
        "GET",
        f"/fundamentals/{ticker}/history",
        limit=limit,
    )


# === Financials ===


async def get_financials(
    ticker: str,
    statement_type: str | None = None,
    report_type: str = "DFP",
    reference_date: str | None = None,
    limit: int = 1000,
) -> dict:
    return await _request(
        "GET",
        f"/financials/{ticker}",
        statement_type=statement_type,
        report_type=report_type,
        reference_date=reference_date,
        limit=limit,
    )


# === Dividends ===


async def get_dividends(ticker: str, years: int = 5) -> dict:
    return await _request("GET", f"/dividends/{ticker}", years=years)


# === FIIs ===


async def get_fii(ticker: str) -> dict:
    return await _request("GET", f"/fiis/{ticker}")


async def list_fiis(limit: int = 500) -> dict:
    return await _request("GET", "/fiis/", limit=limit)


async def get_fii_distributions(ticker: str, years: int = 5) -> dict:
    return await _request(
        "GET",
        f"/fiis/{ticker}/distributions",
        years=years,
    )


# === Screener ===


async def screen(
    sector: str | None = None,
    sort: str = "market_cap",
    order: str = "desc",
    limit: int = 20,
    **filters,
) -> dict:
    return await _request(
        "GET",
        "/screener/",
        sector=sector,
        sort=sort,
        order=order,
        limit=limit,
        **filters,
    )


# === Macro ===


async def list_macro() -> dict:
    return await _request("GET", "/macro/")


async def get_macro_series(
    series_name: str,
    start: str | None = None,
    end: str | None = None,
    limit: int = 252,
) -> dict:
    return await _request(
        "GET",
        f"/macro/{series_name}",
        start=start,
        end=end,
        limit=limit,
    )
