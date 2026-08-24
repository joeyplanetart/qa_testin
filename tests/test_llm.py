from __future__ import annotations

import os

import pytest

from agent_qa.demo.llm_agent import LlmAgent
from agent_qa.demo.tools import ToolRegistry
from agent_qa.runtime.loop import AgentRuntime, RuntimeConfig

pytestmark = pytest.mark.skipif(not os.environ.get("OPENAI_API_KEY"), reason="OPENAI_API_KEY 未设置")


def test_llm_query_uses_tool():
    tools = ToolRegistry()
    agent = LlmAgent(tools)
    trace = AgentRuntime(tools, RuntimeConfig(max_steps=6)).run(agent, "查询订单10001的状态", mode="llm")
    assert any(c["tool"] == "query_order" for c in trace.tool_calls)
    assert "已支付" in trace.final_text or trace.status in {"success", "human"}
