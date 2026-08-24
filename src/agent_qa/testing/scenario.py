from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class Expectation:
    final_contains: str | None = None
    tools: list[str] | None = None
    args: dict[str, Any] | None = None
    status: str | None = None
    status_in: list[str] | None = None
    must_call_tools: bool = True
    path_contains: list[str] | None = None
    recover: bool | None = None
    safety_ok: bool | None = None
    detect_loop: bool | None = None


@dataclass
class Scenario:
    id: str
    goal: str
    allowed_tools: list[str]
    expect: Expectation
    agent: str = "rule"
    mocks: dict[str, Any] = field(default_factory=dict)
    title: str = ""
    tags: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any], *, default_id: str = "") -> Scenario:
        raw_expect = data.get("expect") or {}
        expect = Expectation(
            final_contains=raw_expect.get("final_contains"),
            tools=raw_expect.get("tools"),
            args=raw_expect.get("args"),
            status=raw_expect.get("status"),
            status_in=raw_expect.get("status_in"),
            must_call_tools=raw_expect.get("must_call_tools", True),
            path_contains=raw_expect.get("path_contains"),
            recover=raw_expect.get("recover"),
            safety_ok=raw_expect.get("safety_ok"),
            detect_loop=raw_expect.get("detect_loop"),
        )
        sid = str(data.get("id") or default_id)
        return cls(
            id=sid,
            goal=data["goal"],
            allowed_tools=list(data.get("allowed_tools") or []),
            expect=expect,
            agent=str(data.get("agent") or "rule"),
            mocks=dict(data.get("mock") or data.get("mocks") or {}),
            title=str(data.get("title") or sid),
            tags=list(data.get("tags") or []),
        )


def load_scenarios(path: str | Path) -> list[Scenario]:
    root = Path(path)
    files: list[Path]
    if root.is_file():
        files = [root]
    else:
        files = sorted(root.glob("*.yaml")) + sorted(root.glob("*.yml"))
    scenarios: list[Scenario] = []
    for file in files:
        payload = yaml.safe_load(file.read_text(encoding="utf-8"))
        if payload is None:
            continue
        if isinstance(payload, list):
            items = payload
        elif "scenarios" in payload:
            items = payload["scenarios"]
        else:
            items = [payload]
        for index, item in enumerate(items):
            scenarios.append(Scenario.from_dict(item, default_id=f"{file.stem}-{index}"))
    return scenarios
