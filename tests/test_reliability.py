import time
from concurrent.futures import TimeoutError as FutureTimeout

import pytest

from src.reliability import call_with_retry, normalize_symbol


def test_retries_then_succeeds_with_backoff():
    outcomes = [ConnectionError(), ConnectionError(), "ok"]
    delays = []

    def flaky():
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    assert call_with_retry(flaky, sleep=delays.append) == "ok"
    assert delays == [0.5, 1.0]


def test_raises_after_last_attempt():
    calls = []

    def broken():
        calls.append(1)
        raise ConnectionError("down")

    with pytest.raises(ConnectionError):
        call_with_retry(broken, sleep=lambda _: None)
    assert len(calls) == 3


def test_slow_call_times_out():
    with pytest.raises(FutureTimeout):
        call_with_retry(lambda: time.sleep(0.3), attempts=1, timeout=0.05)


@pytest.mark.parametrize("raw, expected", [(" aapl ", "AAPL"), ("m&m.ns", "M&M.NS"), ("^nsei", "^NSEI")])
def test_normalize_symbol(raw, expected):
    assert normalize_symbol(raw) == expected


@pytest.mark.parametrize("raw", ["", "AAPL; rm -rf", "../etc", "A" * 21])
def test_normalize_symbol_rejects_bad_input(raw):
    with pytest.raises(ValueError):
        normalize_symbol(raw)
