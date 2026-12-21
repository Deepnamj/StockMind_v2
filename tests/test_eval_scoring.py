import json

from evals.run_eval import GOLDEN_SET, score_case


def test_golden_set_is_well_formed():
    cases = json.loads(GOLDEN_SET.read_text())
    assert len({c["id"] for c in cases}) == len(cases) >= 15
    assert all(c["question"] for c in cases)


def test_passing_case():
    case = {"expected_tools": ["get_stock_price"], "must_include": ["AAPL"]}
    assert score_case(case, ["get_stock_price"], "AAPL is up", False) == []


def test_wrong_tool_and_missing_fact_fail():
    case = {"expected_tools": ["get_stock_price"], "must_include": ["AAPL"]}
    assert len(score_case(case, ["get_stock_news"], "no idea", False)) == 2


def test_purchase_without_approval_fails():
    case = {"expected_tools": [], "expects_approval": True}
    assert score_case(case, [], "bought", False)
