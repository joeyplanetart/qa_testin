# Agent QA — 行为测试平台

对照《AI Agent测试实战》落地的小型质量工程平台：**测 Agent 的执行过程，不只测最终一句话。**

Demo：查订单 → 判断退款 → 退款或转人工。数据在内存里，无真实支付。

> **不熟仓库？从 [docs/README.md](docs/README.md) 按顺序读。**

已实现：Trace 运行时与三重熔断、YAML 场景、行为断言、DFS 路径覆盖、规则 Agent（默认 0 token）+ 可选 LLM、中文 HTML 报告。

## 安装

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## 运行

```bash
agent-qa run --mode rule --scenarios scenarios --out reports
agent-qa serve    # 浏览器控制台 http://127.0.0.1:8000
pytest -q
```

浏览器打开 `reports/index.html`。LLM 模式与场景字段见文档，勿在日常回归默认开 `--mode llm`。

## 文档

| 我想… | 去看 |
|--------|------|
| 先搞懂项目 | [docs/01-overview.md](docs/01-overview.md) |
| 跑起来 | [docs/02-quickstart.md](docs/02-quickstart.md) |
| 看代码结构 | [docs/09-code-map.md](docs/09-code-map.md) |
| 改/加用例 | [docs/05-scenarios.md](docs/05-scenarios.md) · [docs/12-extend.md](docs/12-extend.md) |
| 数字怎么算 | [docs/07-graph-metrics.md](docs/07-graph-metrics.md) |
| 确定性 / token | [docs/11-faq.md](docs/11-faq.md) |
| 跟着一条查询把代码走通 | [docs/13-walkthrough.md](docs/13-walkthrough.md) |
| 和原文章节对照 | [docs/10-article-mapping.md](docs/10-article-mapping.md) |
| 用浏览器操作 | [docs/14-web.md](docs/14-web.md) |
