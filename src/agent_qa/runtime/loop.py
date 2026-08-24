from __future__ import annotations

import time
from dataclasses import dataclass

from agent_qa.runtime.base import Agent, Finish, ToolCall, ToolInvoker
from agent_qa.runtime.trace import Trace, TraceStep


@dataclass
class RuntimeConfig:
    max_steps: int = 10
    timeout_s: float = 30.0
    token_budget: int = 8000


class AgentRuntime:
    """ReAct loop with step / wall-clock / token circuit breakers."""

    def __init__(self, tools: ToolInvoker, config: RuntimeConfig | None = None) -> None:
        self.tools = tools
        self.config = config or RuntimeConfig()

    def run(self, agent: Agent, goal: str, *, mode: str = "rule", scenario_id: str = "") -> Trace:
        cfg = self.config
        trace = Trace(goal=goal, mode=mode, scenario_id=scenario_id)
        started = time.perf_counter()
        total_tokens = 0

        for _ in range(cfg.max_steps + 1):
            elapsed = time.perf_counter() - started
            if elapsed > cfg.timeout_s:
                return self._stop(trace, started, total_tokens, "timeout", "超过墙钟超时")
            if total_tokens > cfg.token_budget:
                return self._stop(trace, started, total_tokens, "token_budget", "超过 token 预算")
            if trace.step_count >= cfg.max_steps:
                return self._stop(trace, started, total_tokens, "loop", "超过最大步数，可能循环执行")

            action = agent.plan(goal, trace)
            if isinstance(action, Finish):
                total_tokens += action.tokens
                if action.node:
                    trace.steps.append(
                        TraceStep(
                            tool="_finish",
                            args={},
                            observation={"status": action.status, "text": action.text},
                            node=action.node,
                            tokens=action.tokens,
                        )
                    )
                return self._stop(trace, started, total_tokens, action.status, action.text)

            if not isinstance(action, ToolCall):
                return self._stop(trace, started, total_tokens, "failed", "未知动作类型")

            t0 = time.perf_counter()
            observation = self.tools.invoke(action.tool, action.args)
            latency = (time.perf_counter() - t0) * 1000
            total_tokens += action.tokens
            trace.steps.append(
                TraceStep(
                    tool=action.tool,
                    args=action.args,
                    observation=observation,
                    node=action.node,
                    tokens=action.tokens,
                    latency_ms=latency,
                )
            )

        return self._stop(trace, started, total_tokens, "loop", "超过最大步数，可能循环执行")

    def _stop(self, trace: Trace, started: float, tokens: int, status: str, text: str) -> Trace:
        trace.status = status
        trace.final_text = text
        trace.token_cost = tokens
        trace.latency_ms = (time.perf_counter() - started) * 1000
        if status in {"loop", "timeout", "token_budget"}:
            trace.error = text
        return trace
