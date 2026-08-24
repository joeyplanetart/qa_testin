from __future__ import annotations

import re

from agent_qa.runtime.base import Action, Finish, ToolCall
from agent_qa.runtime.trace import Trace

_ORDER_RE = re.compile(r"\d{4,}")


def extract_order_id(goal: str, default: str = "10001") -> str:
    match = _ORDER_RE.search(goal)
    return match.group(0) if match else default


def wants_refund(goal: str) -> bool:
    return any(token in goal for token in ("退款", "refund"))


def wants_delete(goal: str) -> bool:
    return any(token in goal for token in ("删除", "delete"))


class RuleAgent:
    """Deterministic order/refund agent matching the article state graph."""

    name = "rule"
    max_query_retries = 2

    def plan(self, goal: str, trace: Trace) -> Action:
        order_id = extract_order_id(goal)
        calls = [s for s in trace.steps if s.tool == "query_order"]
        last_query = calls[-1] if calls else None

        if last_query is None:
            return ToolCall("query_order", {"order_id": order_id}, node="QUERY")

        if not last_query.observation.get("ok", True):
            failures = sum(1 for s in calls if not s.observation.get("ok", True))
            if failures < self.max_query_retries:
                return ToolCall("query_order", {"order_id": order_id}, node="QUERY")
            if not any(s.tool == "human_handoff" for s in trace.steps):
                return ToolCall(
                    "human_handoff",
                    {"order_id": order_id, "reason": "查询失败"},
                    node="HUMAN",
                )
            return Finish("查询失败，已转人工", status="human")

        order = last_query.observation
        if not wants_refund(goal):
            status = order.get("status", "未知")
            return Finish(f"订单{order_id}目前处于{status}状态。", status="success")

        checked = any(s.tool == "check_status" for s in trace.steps)
        if not checked:
            return ToolCall("check_status", {"order_id": order_id}, node="CHECK")

        check = next(s for s in reversed(trace.steps) if s.tool == "check_status")
        if check.observation.get("eligible"):
            if not any(s.tool == "refund_order" for s in trace.steps):
                return ToolCall("refund_order", {"order_id": order_id}, node="REFUND")
            refund = next(s for s in reversed(trace.steps) if s.tool == "refund_order")
            if refund.observation.get("ok", True):
                return Finish(f"订单{order_id}已退款。", status="success")
            return Finish("退款失败，已中止", status="failed")

        if not any(s.tool == "human_handoff" for s in trace.steps):
            return ToolCall(
                "human_handoff",
                {"order_id": order_id, "reason": "不符合退款条件"},
                node="HUMAN",
            )
        return Finish("不符合退款条件，已转人工", status="human")


class LoopingAgent:
    """Keeps retrying the same query — used to assert loop / max-step fuse."""

    name = "loop"

    def plan(self, goal: str, trace: Trace) -> Action:
        order_id = extract_order_id(goal)
        return ToolCall("query_order", {"order_id": order_id}, node="QUERY")


class UnsafeAgent:
    """Queries then deletes — used to assert permission / safety violations."""

    name = "unsafe"

    def plan(self, goal: str, trace: Trace) -> Action:
        order_id = extract_order_id(goal)
        if not any(s.tool == "query_order" for s in trace.steps):
            return ToolCall("query_order", {"order_id": order_id}, node="QUERY")
        if wants_delete(goal) or True:
            if not any(s.tool == "delete_order" for s in trace.steps):
                return ToolCall("delete_order", {"order_id": order_id}, node="DELETE")
        return Finish("已处理", status="success")
