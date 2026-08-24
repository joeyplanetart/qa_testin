from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from agent_qa.report import print_console, write_html_report
from agent_qa.runtime.loop import RuntimeConfig
from agent_qa.testing.runner import run_suite
from agent_qa.testing.scenario import load_scenarios
from agent_qa.web.paths import find_project_root


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent-qa", description="Agent 质量测试平台")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="执行场景套件并生成报告")
    run.add_argument("--mode", choices=["rule", "llm"], default="rule")
    run.add_argument("--scenarios", default="scenarios")
    run.add_argument("--out", default="reports")
    run.add_argument("--max-steps", type=int, default=10)
    serve = sub.add_parser("serve", help="打开 Web 控制台")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)

    if args.cmd == "run":
        return _run(args)
    if args.cmd == "serve":
        return _serve(args)
    return 1


def _serve(args: argparse.Namespace) -> int:
    import uvicorn

    os.chdir(find_project_root())
    print(f"控制台: http://{args.host}:{args.port}  （请用规则模式日常回归）")
    uvicorn.run("agent_qa.web.app:app", host=args.host, port=args.port, reload=False)
    return 0


def _run(args: argparse.Namespace) -> int:
    root = Path(args.scenarios)
    if not root.exists():
        print(f"找不到场景目录: {root}", file=sys.stderr)
        return 2
    if args.mode == "llm" and not os.environ.get("OPENAI_API_KEY"):
        print("LLM 模式需要 OPENAI_API_KEY（可选 OPENAI_BASE_URL / OPENAI_MODEL）", file=sys.stderr)
        return 3
    scenarios = load_scenarios(root)
    suite = run_suite(scenarios, mode=args.mode, config=RuntimeConfig(max_steps=args.max_steps))
    index = write_html_report(suite, args.out)
    print_console(suite)
    print(f"\nHTML 报告: {index}")
    return 0 if suite.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
