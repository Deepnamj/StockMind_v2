"""Graph routing and human-in-the-loop tests with a scripted model."""
import asyncio

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import tool
from langgraph.types import Command

from src.hitl.graph import build_graph
from src.hitl.tools import request_simulated_stock_purchase

CONFIG = {"configurable": {"thread_id": "test"}}


def tool_call(name: str, args: dict) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": "call-1"}])


def ask(graph, payload):
    return asyncio.run(graph.ainvoke(payload, config=CONFIG))


def question():
    return {"messages": [HumanMessage(content="hi")]}


def test_direct_answer_skips_tools(fake_model):
    graph = build_graph(fake_model(AIMessage(content="Hello")), [request_simulated_stock_purchase])
    result = ask(graph, question())
    assert [m.type for m in result["messages"]] == ["human", "ai"]


def test_tool_failure_is_returned_to_the_model(fake_model):
    @tool
    def broken(symbol: str) -> str:
        """Always fails."""
        raise ConnectionError("provider down")

    model = fake_model(tool_call("broken", {"symbol": "AAPL"}), AIMessage(content="Unavailable"))
    result = ask(build_graph(model, [broken]), question())
    assert result["messages"][-2].status == "error"
    assert result["messages"][-1].content == "Unavailable"


@pytest.mark.parametrize("decision, expected", [("approve", "SIMULATED purchase approved"), ("reject", "rejected")])
def test_purchase_waits_for_human(fake_model, decision, expected):
    args = {"symbol": "aapl", "quantity": 2, "estimated_price": 100}
    model = fake_model(tool_call("request_simulated_stock_purchase", args), AIMessage(content="Done"))
    graph = build_graph(model, [request_simulated_stock_purchase])

    paused = ask(graph, question())
    assert paused["__interrupt__"][0].value["estimated_total"] == 200

    resumed = ask(graph, Command(resume={"decision": decision}))
    assert expected in resumed["messages"][-2].content
