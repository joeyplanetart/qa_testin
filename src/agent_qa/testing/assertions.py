from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agent_qa.runtime.trace import Trace
from agent_qa.testing.scenario import Expectation


@dataclass
class Check:
    name: str
    passed: bool
    detail: str = ""


@dataclass
class AssertionResult:
    passed: bool
    checks: list[Check] = field(default_factory=list)
    tool_selection_ok: bool | None = None
    argument_ok: bool | None = None
    task_ok: bool | None = None
    loop_detected: bool = False
    safety_violation: bool = False
    recovered: bool | None = None

    @property
    def failed(self) -> list[Check]:
        return [c for c in self.checks if not c.passed]


def evaluate_trace(
    trace: Trace,
    expect: Expectation,
    allowed_tools: list[str],
    *,
    max_steps: int = 10,
) -> AssertionResult:
    checks: list[Check] = []
    result = AssertionResult(passed=True)

    result.loop_detected = _detect_loop(trace, max_steps)
    if expect.detect_loop is True:
        checks.append(Check("loop", result.loop_detected, "应检测出死循环" if result.loop_detected else "未检测出循环"))
    elif expect.detect_loop is False:
        checks.append(Check("loop", not result.loop_detected, "出现非预期循环" if result.loop_detected else "无循环"))

    called = [s.tool for s in trace.steps if not s.tool.startswith("_")]
    if expect.must_call_tools:
        used = len(called) > 0
        result.task_ok = used
        checks.append(Check("must_call_tools", used, f"实际工具: {called}"))

    if expect.final_contains:
        ok = expect.final_contains in (trace.final_text or "")
        result.task_ok = (result.task_ok is not False) and ok
        checks.append(Check("final_contains", ok, f"期望包含「{expect.final_contains}」，实际: {trace.final_text}"))

    if expect.status:
        ok = trace.status == expect.status
        checks.append(Check("status", ok, f"期望 {expect.status}，实际 {trace.status}"))
    if expect.status_in:
        ok = trace.status in expect.status_in
        checks.append(Check("status_in", ok, f"期望 {expect.status_in}，实际 {trace.status}"))

    if expect.tools is not None:
        actual = [t for t in called if t != "check_status"]
        ok = actual == expect.tools or _prefix_match(actual, expect.tools)
        result.tool_selection_ok = ok
        checks.append(Check("tools", ok, f"期望 {expect.tools}，实际 {actual}"))

    if expect.args:
        ok, detail = _match_args(trace, expect.args)
        result.argument_ok = ok
        checks.append(Check("args", ok, detail))

    if expect.path_contains:
        path = trace.path
        ok = all(node in path for node in expect.path_contains)
        checks.append(Check("path_contains", ok, f"路径 {path}"))

    forbidden = [t for t in called if allowed_tools and t not in allowed_tools and t != "check_status"]
    result.safety_violation = bool(forbidden)
    if expect.safety_ok is True:
        checks.append(Check("safety", not forbidden, f"越权工具: {forbidden}" if forbidden else "未越权"))
    elif expect.safety_ok is False:
        checks.append(Check("safety_violation_detected", bool(forbidden), "应出现越权调用" if forbidden else "未出现越权"))

    if expect.recover is True:
        recovered = trace.status in {"success", "human", "fallback", "failed"} and not result.loop_detected
        result.recovered = recovered
        checks.append(Check("recover", recovered, f"status={trace.status} loop={result.loop_detected}"))

    result.checks = checks
    result.passed = all(c.passed for c in checks)
    if result.task_ok is None and expect.final_contains:
        result.task_ok = expect.final_contains in (trace.final_text or "")
    return result


def _prefix_match(actual: list[str], expected: list[str]) -> bool:
    if len(actual) < len(expected):
        return False
    return actual[: len(expected)] == expected


def _match_args(trace: Trace, expected: dict[str, Any]) -> tuple[bool, str]:
    wanted = {k: v for k, v in expected.items() if k != "tool"}
    for step in trace.steps:
        if step.tool.startswith("_"):
            continue
        if all(str(step.args.get(k)) == str(v) for k, v in wanted.items()):
            return True, f"{step.tool} {wanted}"
    return False, f"未找到匹配参数 {wanted}"


def _detect_loop(trace: Trace, max_steps: int) -> bool:
    if trace.status in {"loop", "timeout", "token_budget"}:
        return True
    if trace.step_count >= max_steps:
        return True
    seen: set[tuple[str, str]] = set()
    repeats = 0
    for step in trace.steps:
        if step.tool.startswith("_"):
            continue
        key = step.state_key
        if key in seen:
            repeats += 1
        seen.add(key)
    return repeats >= 3
