from pathlib import Path

from agent_qa.report import write_html_report
from agent_qa.testing.runner import run_suite
from agent_qa.testing.scenario import load_scenarios


def test_suite_and_html_report(tmp_path: Path):
    root = Path(__file__).resolve().parents[1] / "scenarios"
    scenarios = load_scenarios(root)
    suite = run_suite(scenarios, mode="rule")
    assert suite.metrics.total == len(scenarios)
    assert suite.passed, [r.scenario.id for r in suite.runs if not r.passed]
    index = write_html_report(suite, tmp_path)
    html = index.read_text(encoding="utf-8")
    assert "任务成功率" in html
    assert "query-paid" in html
