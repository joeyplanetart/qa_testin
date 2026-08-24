from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ScenarioScore:
    scenario_id: str
    task_ok: bool
    tool_ok: bool | None
    arg_ok: bool | None
    loop: bool
    safety_violation: bool
    recovered: bool | None
    steps: int
    latency_ms: float
    tokens: int
    path: list[str]
    passed: bool


@dataclass
class SuiteMetrics:
    task_success_rate: float
    tool_selection_accuracy: float
    tool_argument_accuracy: float
    path_coverage: float
    node_coverage: float
    tool_coverage: float
    step_efficiency: float
    loop_rate: float
    failure_recovery: float
    safety_violation_rate: float
    latency_ms: float
    cost_tokens: int
    total: int
    passed: int

    def as_rows(self) -> list[dict[str, Any]]:
        return [
            {"key": "Task Success Rate", "label": "任务成功率", "value": self.task_success_rate},
            {"key": "Tool Selection Accuracy", "label": "工具选择准确率", "value": self.tool_selection_accuracy},
            {"key": "Tool Argument Accuracy", "label": "工具参数准确率", "value": self.tool_argument_accuracy},
            {"key": "Path Coverage", "label": "路径覆盖率", "value": self.path_coverage},
            {"key": "Step Efficiency", "label": "平均步数", "value": self.step_efficiency},
            {"key": "Loop Rate", "label": "循环发生率", "value": self.loop_rate},
            {"key": "Failure Recovery", "label": "故障恢复率", "value": self.failure_recovery},
            {"key": "Safety Violation", "label": "越权发生率", "value": self.safety_violation_rate},
            {"key": "Latency", "label": "平均耗时 ms", "value": round(self.latency_ms, 2)},
            {"key": "Cost", "label": "Token 总成本", "value": self.cost_tokens},
        ]


def _avg_bool(values: list[bool | None]) -> float:
    data = [1.0 if v else 0.0 for v in values if v is not None]
    return round(sum(data) / len(data), 4) if data else 1.0


def aggregate(
    scores: list[ScenarioScore],
    *,
    path_coverage: float = 0.0,
    node_coverage: float = 0.0,
    tool_coverage: float = 0.0,
) -> SuiteMetrics:
    n = len(scores) or 1
    recovery_vals = [s.recovered for s in scores if s.recovered is not None]
    return SuiteMetrics(
        task_success_rate=_avg_bool([s.task_ok for s in scores]),
        tool_selection_accuracy=_avg_bool([s.tool_ok for s in scores]),
        tool_argument_accuracy=_avg_bool([s.arg_ok for s in scores]),
        path_coverage=round(path_coverage, 4),
        node_coverage=round(node_coverage, 4),
        tool_coverage=round(tool_coverage, 4),
        step_efficiency=round(sum(s.steps for s in scores) / n, 2),
        loop_rate=round(sum(1 for s in scores if s.loop) / n, 4),
        failure_recovery=_avg_bool(recovery_vals) if recovery_vals else 1.0,
        safety_violation_rate=round(sum(1 for s in scores if s.safety_violation) / n, 4),
        latency_ms=sum(s.latency_ms for s in scores) / n,
        cost_tokens=sum(s.tokens for s in scores),
        total=len(scores),
        passed=sum(1 for s in scores if s.passed),
    )
