# 代码地图

对着源码阅读时用。路径均相对仓库根。

## 包 `src/agent_qa/`

| 文件 | 你要找什么 |
|------|------------|
| `__init__.py` | 版本；导出 `Trace` |
| `cli.py` | `run` / `serve` 参数、退出码 |
| `web/app.py` | FastAPI 页面与 `/run` |
| `web/templates/` | 控制台 HTML |
| `runtime/trace.py` | Trace / TraceStep / path 折叠 |
| `runtime/base.py` | `ToolCall` `Finish` `Agent` 协议 |
| `runtime/loop.py` | ReAct 循环与三重熔断 |
| `demo/tools.py` | 订单数据、六个工具、Mock |
| `demo/rule_agent.py` | 正常 / 死循环 / 越权 三种决策 |
| `demo/llm_agent.py` | HTTP function calling、system prompt |
| `testing/scenario.py` | YAML → `Scenario` / `Expectation` |
| `testing/assertions.py` | 全部 Check |
| `testing/runner.py` | `make_agent`、`run_scenario`、`run_suite` |
| `graph/model.py` | `DEFAULT_GRAPH`、DFS、coverage |
| `metrics/aggregate.py` | 套件指标公式 |
| `report/html.py` | 写 HTML/JSON、打印控制台 |
| `report/templates/index.html` | 报告样式与字段绑定 |

## 场景与测试

| 路径 | 内容 |
|------|------|
| `scenarios/*.yaml` | 套件用例（8 个） |
| `tests/test_behavior.py` | 文章第 3–5、9–10、12 节对应的 pytest |
| `tests/test_graph.py` | DFS 与覆盖率 |
| `tests/test_suite_report.py` | 加载全部 YAML + 写出 HTML |
| `tests/test_web.py` | 控制台页面与一键跑套件 |

## 配置

| 文件 | 内容 |
|------|------|
| `pyproject.toml` | 包名 `agent-qa`、依赖、pytest `pythonpath=src` |
| `.gitignore` | `.venv`、`reports/`、缓存 |

注意：`reports/` 被 gitignore。本地生成的报告不会进版本库，需要自己跑一遍才能打开 HTML。
