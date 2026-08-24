# 十分钟跑通

需要 Python 3.11+。本机若系统 Python 较旧，可用已有解释器，例如：

```bash
/Users/joey/.local/bin/python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Web 控制台（更直观）

```bash
agent-qa serve
```

浏览器打开 http://127.0.0.1:8000 ，可浏览用例、一键执行、看 Trace。说明：[14-web.md](14-web.md)

## 命令行跑套件

在仓库根目录：

```bash
agent-qa run --mode rule --scenarios scenarios --out reports
```

期望：控制台 `8/8 passed`，并生成：

- `reports/index.html` — 浏览器打开看 KPI、路径、每条 Trace
- `reports/suite.json` — 同一份数据的机器可读版

用浏览器打开 `reports/index.html`。重点看：

1. 顶部指标是否都能对上 [07-graph-metrics.md](07-graph-metrics.md)
2. 「符合条件则退款」路径是否为 `START → QUERY → CHECK → REFUND → END`
3. 「查询任务越权删除」是否标记越权=是，但场景仍 PASS（因为这个场景就是为了**检出**越权）

## 跑单元测试

```bash
pytest -q
```

期望：规则相关用例通过；`tests/test_llm.py` 在没有 `OPENAI_API_KEY` 时 **skipped**，这是正常的。

## LLM 模式（可选，会花钱）

```bash
export OPENAI_API_KEY=sk-...
export OPENAI_BASE_URL=https://api.openai.com/v1   # 国内兼容网关改这里
export OPENAI_MODEL=gpt-4o-mini
agent-qa run --mode llm --scenarios scenarios --out reports
```

未设置 Key 时 CLI 直接退出码 3，不会静默用规则模式冒充 LLM。

## 下一步

- 读懂 8 个 YAML：[05-scenarios.md](05-scenarios.md)
- 对照源码：[09-code-map.md](09-code-map.md)
