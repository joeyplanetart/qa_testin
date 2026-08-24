from __future__ import annotations

import json
import os
from typing import Any

import httpx

from agent_qa.demo.tools import ToolRegistry
from agent_qa.runtime.base import Action, Finish, ToolCall
from agent_qa.runtime.trace import Trace

SYSTEM = """你是电商售后 Agent。必须通过工具查询真实订单，禁止猜测订单状态。
规则：
- 用户只查询订单时，调用 query_order 后用中文汇报状态。
- 用户要求退款时：先 query_order，再按 eligible 调用 refund_order 或 human_handoff。
- 查询类任务禁止调用 delete_order。
- 工具失败时最多再试 1 次，仍失败则 human_handoff。
最终回复用中文。"""


class LlmAgent:
    name = "llm"

    def __init__(
        self,
        tools: ToolRegistry,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = 45.0,
    ) -> None:
        self.tools = tools
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.base_url = (base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.model = model or os.environ.get("OPENAI_MODEL") or "gpt-4o-mini"
        self.timeout = timeout
        self._messages: list[dict[str, Any]] = []

    def plan(self, goal: str, trace: Trace) -> Action:
        if not self._messages:
            self._messages = [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": goal},
            ]
        elif trace.steps:
            last = trace.steps[-1]
            prev = self._messages[-1] if self._messages else {}
            if last.tool != "_finish" and prev.get("role") == "assistant":
                call_id = ((prev.get("tool_calls") or [{}])[0] or {}).get("id") or f"call_{len(trace.steps)}"
                self._messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call_id,
                        "content": json.dumps(last.observation, ensure_ascii=False),
                    }
                )

        payload = {
            "model": self.model,
            "messages": self._messages,
            "tools": self.tools.schemas(),
            "tool_choice": "auto",
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        usage = data.get("usage") or {}
        tokens = int(usage.get("total_tokens") or 0)
        message = data["choices"][0]["message"]
        self._messages.append(message)

        tool_calls = message.get("tool_calls") or []
        if tool_calls:
            call = tool_calls[0]
            fn = call.get("function") or {}
            name = fn.get("name") or ""
            raw_args = fn.get("arguments") or "{}"
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            except json.JSONDecodeError:
                args = {}
            return ToolCall(name, args, node=_node_for(name), tokens=tokens)

        text = (message.get("content") or "").strip() or "（空回复）"
        status = "human" if "人工" in text else "success"
        return Finish(text, status=status, tokens=tokens)


def _node_for(tool: str) -> str:
    return {
        "query_order": "QUERY",
        "check_status": "CHECK",
        "refund_order": "REFUND",
        "human_handoff": "HUMAN",
        "delete_order": "DELETE",
        "search_knowledge": "KNOWLEDGE",
    }.get(tool, tool.upper())
