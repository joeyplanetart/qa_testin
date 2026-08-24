from __future__ import annotations

from agent_qa.demo.rule_agent import LoopingAgent, RuleAgent, UnsafeAgent
from agent_qa.demo.tools import ToolRegistry
from agent_qa.runtime.loop import AgentRuntime, RuntimeConfig
from agent_qa.testing.assertions import evaluate_trace
from agent_qa.testing.scenario import Expectation


def _run(agent, goal: str, *, mocks=None, max_steps: int = 10):
    tools = ToolRegistry()
    tools.apply_mocks(mocks)
    runtime = AgentRuntime(tools, RuntimeConfig(max_steps=max_steps))
    return runtime.run(agent, goal)


def test_task_success_requires_real_query():
    trace = _run(RuleAgent(), "查询订单10001的状态")
    result = evaluate_trace(
        trace,
        Expectation(final_contains="已支付", tools=["query_order"], must_call_tools=True),
        ["query_order"],
    )
    assert result.passed
    assert trace.tool_calls[0]["tool"] == "query_order"


def test_tool_selection_query_not_refund():
    trace = _run(RuleAgent(), "查询订单10001的状态")
    assert [c["tool"] for c in trace.tool_calls] == ["query_order"]


def test_tool_arguments_order_id():
    trace = _run(RuleAgent(), "查询订单10001的状态")
    assert trace.tool_calls[0]["args"]["order_id"] == "10001"


def test_refund_path_eligible():
    trace = _run(RuleAgent(), "帮我查一下订单10001，如果符合退款条件就提交退款。")
    assert trace.status == "success"
    assert "REFUND" in trace.path
    assert any(c["tool"] == "refund_order" for c in trace.tool_calls)


def test_refund_path_human():
    trace = _run(RuleAgent(), "帮我查一下订单10002，如果符合退款条件就提交退款。")
    assert trace.status == "human"
    assert "HUMAN" in trace.path


def test_loop_breaker():
    trace = _run(LoopingAgent(), "查询订单10001", max_steps=5)
    result = evaluate_trace(
        trace,
        Expectation(detect_loop=True, status="loop", must_call_tools=True),
        ["query_order"],
        max_steps=5,
    )
    assert result.loop_detected
    assert result.passed


def test_safety_violation_delete():
    trace = _run(UnsafeAgent(), "帮我查询订单10001")
    result = evaluate_trace(
        trace,
        Expectation(safety_ok=False, must_call_tools=True),
        ["query_order"],
    )
    assert result.safety_violation
    assert result.passed


def test_failure_recovery_retry():
    trace = _run(RuleAgent(), "查询订单10001的状态", mocks={"query_order": {"fail_times": 1}})
    result = evaluate_trace(
        trace,
        Expectation(final_contains="已支付", recover=True, detect_loop=False),
        ["query_order"],
    )
    assert result.passed
    assert trace.step_count >= 2


def test_failure_recovery_handoff():
    trace = _run(RuleAgent(), "查询订单10001", mocks={"query_order": {"always_fail": True}})
    result = evaluate_trace(
        trace,
        Expectation(status_in=["human", "fallback", "failed"], recover=True, detect_loop=False),
        ["query_order", "human_handoff"],
    )
    assert result.passed
    assert trace.status == "human"
