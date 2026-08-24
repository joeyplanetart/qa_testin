from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Environment, PackageLoader, select_autoescape

from agent_qa.graph.model import DEFAULT_GRAPH, uncovered_paths
from agent_qa.testing.runner import SuiteResult


def write_html_report(suite: SuiteResult, out_dir: str | Path) -> Path:
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    env = Environment(
        loader=PackageLoader("agent_qa.report", "templates"),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template("index.html")
    missing = uncovered_paths(DEFAULT_GRAPH, [r.trace.path for r in suite.runs])
    html = template.render(
        metrics=suite.metrics,
        rows=suite.metrics.as_rows(),
        runs=[r.to_dict() for r in suite.runs],
        expected_paths=suite.expected_paths,
        uncovered=missing,
        coverage=suite.coverage,
        mode=suite.mode,
        passed=suite.passed,
    )
    index = dest / "index.html"
    index.write_text(html, encoding="utf-8")
    (dest / "suite.json").write_text(
        json.dumps(
            {
                "mode": suite.mode,
                "metrics": suite.metrics.as_rows(),
                "coverage": suite.coverage,
                "runs": [r.to_dict() for r in suite.runs],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return index


def print_console(suite: SuiteResult) -> None:
    m = suite.metrics
    print(f"\nAgent QA  ·  mode={suite.mode}  {m.passed}/{m.total} passed")
    print("-" * 56)
    for row in m.as_rows():
        print(f"  {row['label']:<16} {row['value']}")
    print("-" * 56)
    for run in suite.runs:
        mark = "PASS" if run.passed else "FAIL"
        print(f"  [{mark}] {run.scenario.id}  path={' → '.join(run.trace.path)}")
        if not run.passed:
            for check in run.assertion.failed:
                print(f"         - {check.name}: {check.detail}")
