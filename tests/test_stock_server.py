"""MCP tool tests with Yahoo Finance replaced by fakes (no network)."""
import asyncio
import json

import pandas as pd
import pytest

from src.mcp_servers import stock_server
from src.reliability import call_with_retry


@pytest.fixture(autouse=True)
def no_backoff(monkeypatch):
    monkeypatch.setattr(
        stock_server, "call_with_retry",
        lambda fn: call_with_retry(fn, sleep=lambda _: None),
    )


class FakeTicker:
    fast_info = {"currency": "USD"}

    def __init__(self, symbol):
        self.symbol = symbol

    def history(self, **kwargs):
        return pd.DataFrame(
            {"Close": [100.0, 110.0]},
            index=pd.to_datetime(["2026-01-01", "2026-01-02"]),
        )


def test_price_change_is_calculated(monkeypatch):
    monkeypatch.setattr(stock_server.yf, "Ticker", FakeTicker)
    result = json.loads(stock_server.get_stock_price("aapl"))
    assert (result["symbol"], result["price"], result["change"]) == ("AAPL", 110.0, 10.0)
    assert result["change_percent"] == pytest.approx(10.0)


def test_provider_failure_returns_structured_error(monkeypatch):
    def unavailable(symbol):
        raise ConnectionError("provider down")

    monkeypatch.setattr(stock_server.yf, "Ticker", unavailable)
    result = json.loads(stock_server.get_stock_price("AAPL"))
    assert "Price lookup failed" in result["error"]


def test_unsupported_period_is_rejected():
    assert "error" in json.loads(stock_server.get_stock_history("AAPL", period="10y"))


def test_server_registers_all_tools():
    names = {tool.name for tool in asyncio.run(stock_server.mcp.list_tools())}
    assert names == {
        "search_companies", "get_stock_price", "get_company_profile",
        "get_company_fundamentals", "get_stock_history", "get_stock_news",
    }
