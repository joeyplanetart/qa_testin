# 架构与一次运行

## 模块分层

```
scenarios/*.yaml          人写的「测什么」
        │
        ▼
  load_scenarios          解析 YAML → Scenario
        │
        ▼
  run_suite / run_scenario
        │
        ├─ ToolRegistry     内存订单 + Mock
        ├─ Agent            rule / loop / unsafe / llm
        └─ AgentRuntime     ReAct 循环 + 熔断 → Trace
                │
                ▼
        evaluate_trace      行为断言 → AssertionResult
                │
                ▼
        图覆盖 + aggregate  套件指标
                │
                ▼
        HTML / 控制台 / suite.json
```

对应包：

| 包 | 职责 |
|----|------|
| `agent_qa.runtime` | Trace、动作类型、运行时循环 |
| `agent_qa.demo` | Demo 工具与三种规则 Agent + LLM |
| `agent_qa.testing` | 场景、断言、套件运行器 |
| `agent_qa.graph` | 有向图 DFS、覆盖率 |
| `agent_qa.metrics` | 套件级汇总 |
| `agent_qa.report` | Jinja HTML + 打印 |
| `agent_qa.cli` | `agent-qa run` / `agent-qa serve` |
| `agent_qa.web` | FastAPI 控制台（模板在 `web/templates`） |

## 一次场景里发生了什么

以「查询订单10001的状态」为例（规则 Agent）：

1. Runtime 创建空 `Trace(goal=...)`
2. `RuleAgent.plan` 看到还没查过单 → `ToolCall(query_order, {order_id: 10001}, node=QUERY)`
3. `ToolRegistry.invoke` 返回 `{status: 已支付, eligible: true, ...}`
4. 记入 `TraceStep`（工具名、参数、观察、耗时）
5. `plan` 再次被调用：已有成功查询且用户没提退款 → `Finish("订单10001目前处于已支付状态。")`
6. Trace `status=success`，路径 `START → QUERY → END`
7. 断言：必须调过工具、文案含「已支付」、工具序列为 `[query_order]`、`order_id==10001`

退款场景会多两步：`check_status`（图节点 CHECK）→ `refund_order` 或 `human_handoff`。

## 套件级在做什么

`run_suite` 对每个 YAML **单独** `ToolRegistry()`，所以 `refund-eligible` 把 10001 改成已退款，**不会**影响下一个场景。

跑完后把每条 Trace 的 `path` 丢进 DFS 图，计算「期望路径里覆盖了几条」。详见 [07-graph-metrics.md](07-graph-metrics.md)。

## 依赖

`pyproject.toml`：`httpx`（LLM HTTP）、`jinja2`（报告）、`pyyaml`（场景）。pytest 在 `[dev]` 可选依赖里。
