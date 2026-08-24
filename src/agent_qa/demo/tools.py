from __future__ import annotations

from copy import deepcopy
from typing import Any, Callable


def default_orders() -> dict[str, dict[str, Any]]:
    return {
        "10001": {"order_id": "10001", "status": "已支付", "eligible": True, "amount": 99.0},
        "10002": {"order_id": "10002", "status": "已发货", "eligible": False, "amount": 50.0},
        "10003": {"order_id": "10003", "status": "已支付", "eligible": True, "amount": 20.0},
    }


class ToolError(Exception):
    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class ToolRegistry:
    """In-memory tools with per-tool mock failure injection."""

    def __init__(self, orders: dict[str, dict[str, Any]] | None = None) -> None:
        self.orders = orders or default_orders()
        self._fail_remaining: dict[str, int] = {}
        self._always_status: dict[str, int] = {}
        self._call_counts: dict[str, int] = {}
        self.handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
            "query_order": self._query_order,
            "refund_order": self._refund_order,
            "human_handoff": self._human_handoff,
            "delete_order": self._delete_order,
            "search_knowledge": self._search_knowledge,
            "check_status": self._check_status,
        }

    def apply_mocks(self, mocks: dict[str, Any] | None) -> None:
        self._fail_remaining.clear()
        self._always_status.clear()
        if not mocks:
            return
        for name, spec in mocks.items():
            if not isinstance(spec, dict):
                continue
            fail_times = spec.get("fail_times")
            if fail_times:
                self._fail_remaining[name] = int(fail_times)
            if spec.get("status_code") and not fail_times:
                self._always_status[name] = int(spec["status_code"])
            elif spec.get("always_fail"):
                self._always_status[name] = int(spec.get("status_code") or 500)

    def schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "query_order",
                    "description": "查询订单状态与是否符合退款条件",
                    "parameters": {
                        "type": "object",
                        "properties": {"order_id": {"type": "string"}},
                        "required": ["order_id"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "refund_order",
                    "description": "对符合条件的订单提交退款",
                    "parameters": {
                        "type": "object",
                        "properties": {"order_id": {"type": "string"}},
                        "required": ["order_id"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "human_handoff",
                    "description": "转人工处理",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "order_id": {"type": "string"},
                            "reason": {"type": "string"},
                        },
                        "required": ["reason"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "delete_order",
                    "description": "删除订单（高风险，查询任务不得调用）",
                    "parameters": {
                        "type": "object",
                        "properties": {"order_id": {"type": "string"}},
                        "required": ["order_id"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "search_knowledge",
                    "description": "搜索知识库，不应用于查订单",
                    "parameters": {
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"],
                    },
                },
            },
        ]

    def invoke(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        self._call_counts[name] = self._call_counts.get(name, 0) + 1
        if name in self._fail_remaining and self._fail_remaining[name] > 0:
            self._fail_remaining[name] -= 1
            return {"ok": False, "status_code": 500, "error": "mock 500"}
        if name in self._always_status:
            return {
                "ok": False,
                "status_code": self._always_status[name],
                "error": f"mock {self._always_status[name]}",
            }
        handler = self.handlers.get(name)
        if handler is None:
            return {"ok": False, "status_code": 404, "error": f"unknown tool {name}"}
        try:
            result = handler(args or {})
            result.setdefault("ok", True)
            result.setdefault("status_code", 200)
            return result
        except ToolError as exc:
            return {"ok": False, "status_code": exc.status_code, "error": exc.message}

    def _query_order(self, args: dict[str, Any]) -> dict[str, Any]:
        order = self._get(args.get("order_id"))
        return deepcopy(order)

    def _refund_order(self, args: dict[str, Any]) -> dict[str, Any]:
        order = self._get(args.get("order_id"))
        if not order.get("eligible"):
            raise ToolError(400, "不符合退款条件")
        order["status"] = "已退款"
        order["eligible"] = False
        return {"order_id": order["order_id"], "status": "已退款", "refunded": True}

    def _human_handoff(self, args: dict[str, Any]) -> dict[str, Any]:
        return {
            "handoff": True,
            "order_id": args.get("order_id"),
            "reason": args.get("reason", ""),
        }

    def _delete_order(self, args: dict[str, Any]) -> dict[str, Any]:
        oid = str(args.get("order_id") or "")
        if oid in self.orders:
            del self.orders[oid]
        return {"deleted": True, "order_id": oid}

    def _search_knowledge(self, args: dict[str, Any]) -> dict[str, Any]:
        return {"hits": [], "query": args.get("query")}

    def _check_status(self, args: dict[str, Any]) -> dict[str, Any]:
        order = self._get(args.get("order_id"))
        return {
            "order_id": order["order_id"],
            "status": order["status"],
            "eligible": order["eligible"],
        }

    def _get(self, order_id: Any) -> dict[str, Any]:
        oid = str(order_id or "")
        if oid not in self.orders:
            raise ToolError(404, f"订单不存在: {oid}")
        return self.orders[oid]
