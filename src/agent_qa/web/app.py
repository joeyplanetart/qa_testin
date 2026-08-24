from __future__ import annotations

import os
from dataclasses import asdict
from pathlib import Path
from typing import Any
from urllib.parse import quote

from jinja2 import Environment, FileSystemLoader, select_autoescape
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from agent_qa.graph.model import DEFAULT_GRAPH, uncovered_paths
from agent_qa.report.html import write_html_report
from agent_qa.runtime.loop import RuntimeConfig
from agent_qa.testing.runner import run_suite
from agent_qa.testing.scenario import load_scenarios
from agent_qa.web.paths import find_project_root

LAST: dict[str, Any] = {}
_DIR = Path(__file__).resolve().parent
_TEMPLATES = _DIR / "templates"
_STATIC = _DIR / "static"


def create_app() -> FastAPI:
    app = FastAPI(title="Agent QA 控制台", docs_url="/api/docs")
    env = Environment(
        loader=FileSystemLoader(str(_TEMPLATES)),
        autoescape=select_autoescape(["html", "xml"]),
        cache_size=0,
    )
    templates = Jinja2Templates(env=env)
    if _STATIC.is_dir():
        app.mount("/static", StaticFiles(directory=str(_STATIC)), name="static")

    def ctx(request: Request, **extra: Any) -> dict[str, Any]:
        data = {
            "request": request,
            "has_llm_key": bool(os.environ.get("OPENAI_API_KEY")),
            "last": LAST.get("payload"),
            "flash": request.query_params.get("ok"),
            "error": request.query_params.get("err"),
        }
        data.update(extra)
        return data

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request) -> HTMLResponse:
        root = find_project_root()
        scenarios = load_scenarios(root / "scenarios")
        return templates.TemplateResponse(
            request,
            "home.html",
            ctx(request, scenario_count=len(scenarios), root=str(root)),
        )

    @app.get("/scenarios", response_class=HTMLResponse)
    def scenario_list(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(request, "scenarios.html", ctx(request, items=_scenario_views()))

    @app.get("/scenarios/{sid}", response_class=HTMLResponse)
    def scenario_detail(request: Request, sid: str) -> HTMLResponse:
        item = next((x for x in _scenario_views() if x["id"] == sid), None)
        if not item:
            raise HTTPException(404, "找不到该场景")
        last_run = None
        payload = LAST.get("payload")
        if payload:
            last_run = next((r for r in payload.get("runs") or [] if r["id"] == sid), None)
        return templates.TemplateResponse(
            request,
            "scenario_detail.html",
            ctx(request, item=item, last_run=last_run),
        )

    @app.get("/results", response_class=HTMLResponse)
    def results(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(request, "results.html", ctx(request, payload=LAST.get("payload")))

    @app.get("/help", response_class=HTMLResponse)
    def help_page(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(request, "help.html", ctx(request))

    @app.post("/run")
    def run_all(
        request: Request,
        mode: str = Form("rule"),
        max_steps: int = Form(10),
        scenario_id: str = Form(""),
    ) -> RedirectResponse:
        root = find_project_root()
        if mode == "llm" and not os.environ.get("OPENAI_API_KEY"):
            return RedirectResponse("/?err=" + quote("LLM 模式需要 OPENAI_API_KEY，日常请用规则模式。"), status_code=303)
        selected = load_scenarios(root / "scenarios")
        if scenario_id:
            selected = [s for s in selected if s.id == scenario_id]
            if not selected:
                return RedirectResponse("/scenarios?err=" + quote(f"没有场景 {scenario_id}"), status_code=303)
        try:
            config = RuntimeConfig(max_steps=max(1, min(int(max_steps), 50)))
            suite = run_suite(selected, mode=mode, config=config)
            write_html_report(suite, root / "reports")
            LAST["payload"] = _suite_payload(suite)
        except Exception as exc:  # noqa: BLE001
            return RedirectResponse("/?err=" + quote(f"运行失败：{exc}"), status_code=303)
        msg = quote(f"已跑完 {suite.metrics.passed}/{suite.metrics.total} 通过（mode={mode}）")
        return RedirectResponse(f"/results?ok={msg}", status_code=303)

    return app


app = create_app()


def _scenario_views() -> list[dict[str, Any]]:
    views: list[dict[str, Any]] = []
    for scenario in load_scenarios(find_project_root() / "scenarios"):
        views.append(
            {
                "id": scenario.id,
                "title": scenario.title or scenario.id,
                "goal": scenario.goal,
                "agent": scenario.agent,
                "tags": scenario.tags,
                "allowed_tools": scenario.allowed_tools,
                "mocks": scenario.mocks,
                "expect": asdict(scenario.expect),
            }
        )
    return views


def _suite_payload(suite: Any) -> dict[str, Any]:
    missing = uncovered_paths(DEFAULT_GRAPH, [r.trace.path for r in suite.runs])
    return {
        "mode": suite.mode,
        "passed": suite.passed,
        "metrics": {
            "passed": suite.metrics.passed,
            "total": suite.metrics.total,
            "rows": suite.metrics.as_rows(),
        },
        "coverage": suite.coverage,
        "expected_paths": suite.expected_paths,
        "uncovered": missing,
        "runs": [r.to_dict() for r in suite.runs],
    }
