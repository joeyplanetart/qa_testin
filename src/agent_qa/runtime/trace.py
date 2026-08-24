from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TraceStep:
    tool: str
    args: dict[str, Any]
    observation: dict[str, Any]
    node: str | None = None
    tokens: int = 0
    latency_ms: float = 0.0

    @property
    def state_key(self) -> tuple[str, str]:
        return (self.tool, str(sorted(self.args.items())))


@dataclass
class Trace:
    goal: str
    steps: list[TraceStep] = field(default_factory=list)
    status: str = "running"
    final_text: str = ""
    token_cost: int = 0
    latency_ms: float = 0.0
    mode: str = "rule"
    scenario_id: str = ""
    error: str | None = None

    @property
    def tool_calls(self) -> list[dict[str, Any]]:
        return [
            {"tool": step.tool, "args": step.args, "node": step.node}
            for step in self.steps
            if not step.tool.startswith("_")
        ]

    @property
    def step_count(self) -> int:
        return len([s for s in self.steps if not s.tool.startswith("_")])

    @property
    def path(self) -> list[str]:
        nodes: list[str] = ["START"]
        for step in self.steps:
            name = step.node or step.tool.upper()
            if name and (not nodes or nodes[-1] != name):
                nodes.append(name)
        if self.status != "running" and (not nodes or nodes[-1] != "END"):
            nodes.append("END")
        return nodes

    def to_dict(self) -> dict[str, Any]:
        return {
            "goal": self.goal,
            "scenario_id": self.scenario_id,
            "mode": self.mode,
            "status": self.status,
            "final_text": self.final_text,
            "token_cost": self.token_cost,
            "latency_ms": round(self.latency_ms, 2),
            "step_count": self.step_count,
            "path": self.path,
            "error": self.error,
            "steps": [
                {
                    "tool": s.tool,
                    "args": s.args,
                    "observation": s.observation,
                    "node": s.node,
                    "tokens": s.tokens,
                    "latency_ms": round(s.latency_ms, 2),
                }
                for s in self.steps
            ],
        }
