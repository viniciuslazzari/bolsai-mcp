"""Tests for formatting module."""

from bolsai_mcp.formatting import _fmt, format_comparison, format_fundamentals, format_quote


class TestFmt:
    def test_brl(self):
        assert _fmt(36.19, "brl") == "R$ 36.19"

    def test_pct(self):
        assert _fmt(12.34, "pct") == "12.34%"

    def test_vol_billions(self):
        assert _fmt(3_500_000_000, "vol") == "3.5B"

    def test_vol_millions(self):
        assert _fmt(22_355_600, "vol") == "22.4M"

    def test_vol_thousands(self):
        assert _fmt(1500, "vol") == "2K"

    def test_none(self):
        assert _fmt(None) == "—"

    def test_ratio(self):
        assert _fmt(5.23, "ratio") == "5.23"


class TestFormatQuote:
    def test_basic(self):
        quote = {
            "ticker": "PETR4",
            "close": 36.19,
            "change": 0.53,
            "change_pct": 1.49,
            "trade_date": "2024-12-30",
        }
        stats = {
            "week_52_low": 28.44,
            "week_52_high": 42.15,
            "ytd_return_pct": 12.34,
        }
        result = format_quote(quote, stats)
        assert "PETR4" in result
        assert "R$ 36.19" in result
        assert "+1.49%" in result
        assert "52-week" in result


class TestFormatFundamentals:
    def test_basic(self):
        data = {
            "ticker": "VALE3",
            "corporate_name": "Vale S.A.",
            "reference_date": "2024-12-31",
            "close_price": 58.42,
            "pl": 5.23,
            "pvp": 1.45,
            "roe": 27.65,
        }
        result = format_fundamentals(data)
        assert "VALE3" in result
        assert "VALUATION" in result
        assert "5.23" in result


class TestFormatComparison:
    def test_two_stocks(self):
        items = [
            {"ticker": "PETR4", "pl": 4.89, "pvp": 1.12},
            {"ticker": "VALE3", "pl": 5.23, "pvp": 1.45},
        ]
        result = format_comparison(items, ["pl", "pvp"])
        assert "PETR4" in result
        assert "VALE3" in result
        assert "4.89" in result

    def test_empty(self):
        assert "No data" in format_comparison([])
