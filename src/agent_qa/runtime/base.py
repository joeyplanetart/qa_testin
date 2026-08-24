from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from agent_qa.runtime.trace import Trace


class ToolInvoker(Protocol):
    def invoke(self, name: str, args: dict[str, Any]) -> dict[str, Any]: ...


@dataclass
class ToolCall:
    tool: str
    args: dict[str, Any]
    node: str | None = None
    tokens: int = 0


@dataclass
class Finish:
    text: str
    status: str = "success"
    tokens: int = 0
    node: str | None = None


Action = ToolCall | Finish


class Agent(Protocol):
    name: str

    def plan(self, goal: str, trace: Trace) -> Action: ...
