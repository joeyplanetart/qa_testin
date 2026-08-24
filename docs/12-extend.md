# 如何扩展

## 加一个查询/退款场景

1. 复制 `scenarios/query-paid.yaml`
2. 改 `id`、`goal`、`expect`
3. `agent-qa run`，看新行是否出现在 HTML

不需要改 Python，除非要用新订单号：到 `demo/tools.py` 的 `default_orders()` 加一条。

## 加一种失败注入

在 YAML：

```yaml
mock:
  query_order:
    fail_times: 2
```

规则 Agent 最多对查询失败重试到 `max_query_retries = 2` 次失败后转人工（先成功查询的计数方式见 `rule_agent.py`）。调次数时对照该文件，避免期望与实现不一致。

## 加一个工具

1. `ToolRegistry.handlers` 注册函数
2. `schemas()` 增加 JSON Schema（LLM 才看得到）
3. 若要上图：给 `ToolCall(..., node="NEW_NODE")`，并改 `DEFAULT_GRAPH`
4. 写 YAML：`allowed_tools` 和 `expect.tools`

## 加一种「坏 Agent」

仿 `LoopingAgent` / `UnsafeAgent`：实现 `plan`，在 `make_agent()` 里按 `kind` 分支，YAML `agent: 你的名字`。

## 接真实 LLM 网关

环境变量：

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`（须含到 `/v1` 这一层，代码会请求 `{base}/chat/completions`）
- `OPENAI_MODEL`

`LlmAgent` 每次只执行模型返回的 **第一个** `tool_call`（并行多工具未实现）。

## 用代码跑单场景（不经过 CLI）

```python
from agent_qa.testing.runner import run_scenario
from agent_qa.testing.scenario import load_scenarios

s = load_scenarios("scenarios/query-paid.yaml")[0]
run = run_scenario(s, mode="rule")
print(run.passed, run.trace.path, run.trace.final_text)
```
