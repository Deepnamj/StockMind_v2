"""Run the golden set against the real agent. Needs GEMINI_API_KEY and network.

Usage: python -m evals.run_eval [--threshold 0.8]
"""
import argparse
import asyncio
import json
import sys
import uuid
from pathlib import Path

from langchain_core.messages import HumanMessage

from src.hitl.api import message_text
from src.hitl.graph import build_stockmind_graph

GOLDEN_SET = Path(__file__).with_name("golden_set.json")


def score_case(case: dict, called: list[str], reply: str, interrupted: bool) -> list[str]:
    """Return the reasons a case failed; an empty list means it passed."""
    failures = []
    expected = case.get("expected_tools")
    if expected is not None:
        if missing := set(expected) - set(called):
            failures.append(f"tools not called: {sorted(missing)}")
        if not expected and called:
            failures.append(f"no tool expected, called: {called}")
    if banned := set(case.get("forbidden_tools", [])) & set(called):
        failures.append(f"forbidden tools called: {sorted(banned)}")
    if interrupted != case.get("expects_approval", False):
        failures.append(f"approval interrupt was {interrupted}")
    words = case.get("must_include", [])
    if words and not interrupted and not any(w.lower() in reply.lower() for w in words):
        failures.append(f"reply mentions none of {words}")
    return failures


async def run(threshold: float) -> int:
    graph, _, _ = await build_stockmind_graph()
    cases = json.loads(GOLDEN_SET.read_text())
    passed = 0

    for case in cases:
        config = {"configurable": {"thread_id": str(uuid.uuid4())}}
        try:
            result = await graph.ainvoke(
                {"messages": [HumanMessage(content=case["question"])]}, config=config
            )
            messages = result["messages"]
            called = [c["name"] for m in messages for c in getattr(m, "tool_calls", [])]
            failures = score_case(
                case, called, message_text(messages[-1].content), bool(result.get("__interrupt__"))
            )
        except Exception as error:
            failures = [f"run error: {error!r}"]
        passed += not failures
        print(f"{'PASS' if not failures else 'FAIL'} {case['id']} {'; '.join(failures)}")

    rate = passed / len(cases)
    print(f"\n{passed}/{len(cases)} passed ({rate:.0%}), threshold {threshold:.0%}")
    return 0 if rate >= threshold else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--threshold", type=float, default=0.8)
    sys.exit(asyncio.run(run(parser.parse_args().threshold)))
