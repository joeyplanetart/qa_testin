from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from agent_qa.demo.llm_agent import LlmAgent
from agent_qa.demo.rule_agent import LoopingAgent, RuleAgent, UnsafeAgent
from agent_qa.demo.tools import ToolRegistry
from agent_qa.graph.model import DEFAULT_GRAPH, Graph, coverage, enumerate_paths
from agent_qa.metrics.aggregate import ScenarioScore, SuiteMetrics, aggregate
from agent_qa.runtime.base import Agent
from agent_qa.runtime.loop import AgentRuntime, RuntimeConfig
from agent_qa.runtime.trace import Trace
from agent_qa.testing.assertions import AssertionResult, evaluate_trace
from agent_qa.testing.scenario import Scenario


@dataclass
class ScenarioRun:
    scenario: Scenario
    trace: Trace
    assertion: AssertionResult
    score: ScenarioScore

    @property
    def passed(self) -> bool:
        return self.assertion.passed

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.scenario.id,
            "title": self.scenario.title,
            "agent": self.scenario.agent,
            "goal": self.scenario.goal,
            "passed": self.passed,
            "checks": [
                {"name": c.name, "passed": c.passed, "detail": c.detail} for c in self.assertion.checks
            ],
            "trace": self.trace.to_dict(),
            "safety_violation": self.assertion.safety_violation,
            "loop_detected": self.assertion.loop_detected,
        }


@dataclass
class SuiteResult:
    runs: list[ScenarioRun]
    metrics: SuiteMetrics
    expected_paths: list[list[str]]
    coverage: dict[str, float]
    mode: str

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.runs)


def make_agent(kind: str, tools: ToolRegistry, mode: str) -> Agent:
    if kind == "unsafe":
        return UnsafeAgent()
    if kind == "loop":
        return LoopingAgent()
    if mode == "llm" or kind == "llm":
        return LlmAgent(tools)
    return RuleAgent()


def run_scenario(
    scenario: Scenario,
    *,
    mode: str = "rule",
    runtime: AgentRuntime | None = None,
    tools: ToolRegistry | None = None,
    agent_factory: Callable[[str, ToolRegistry, str], Agent] = make_agent,
    config: RuntimeConfig | None = None,
) -> ScenarioRun:
    registry = tools or ToolRegistry()
    registry.apply_mocks(scenario.mocks)
    engine = runtime or AgentRuntime(registry, config or RuntimeConfig())
    agent = agent_factory(scenario.agent, registry, mode)
    effective_mode = "llm" if scenario.agent == "llm" or (mode == "llm" and scenario.agent == "rule") else scenario.agent
    if mode == "llm" and scenario.agent == "rule":
        agent = agent_factory("llm", registry, mode)
        effective_mode = "llm"
    trace = engine.run(agent, scenario.goal, mode=effective_mode, scenario_id=scenario.id)
    assertion = evaluate_trace(trace, scenario.expect, scenario.allowed_tools, max_steps=engine.config.max_steps)
    score = ScenarioScore(
        scenario_id=scenario.id,
        task_ok=bool(assertion.task_ok) if assertion.task_ok is not None else assertion.passed,
        tool_ok=assertion.tool_selection_ok,
        arg_ok=assertion.argument_ok,
        loop=assertion.loop_detected,
        safety_violation=assertion.safety_violation,
        recovered=assertion.recovered,
        steps=trace.step_count,
        latency_ms=trace.latency_ms,
        tokens=trace.token_cost,
        path=trace.path,
        passed=assertion.passed,
    )
    return ScenarioRun(scenario=scenario, trace=trace, assertion=assertion, score=score)


def run_suite(
    scenarios: list[Scenario],
    *,
    mode: str = "rule",
    config: RuntimeConfig | None = None,
    graph: Graph | None = None,
) -> SuiteResult:
    runs = [run_scenario(s, mode=mode, config=config) for s in scenarios]
    g = graph or DEFAULT_GRAPH
    expected = enumerate_paths(g)
    observed = [r.trace.path for r in runs]
    cov = coverage(g, observed)
    metrics = aggregate([r.score for r in runs], path_coverage=cov["path"], node_coverage=cov["node"], tool_coverage=cov["tool"])
    return SuiteResult(runs=runs, metrics=metrics, expected_paths=expected, coverage=cov, mode=mode)
