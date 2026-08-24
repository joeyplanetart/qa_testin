# 核心概念

## Trace（轨迹）

文件：`src/agent_qa/runtime/trace.py`

一次 `agent.run` 的完整录像。

| 字段 | 含义 |
|------|------|
| `goal` | 用户原话 |
| `steps` | 每一步工具调用 |
| `status` | 终态，见下表 |
| `final_text` | 给用户的最终说明 |
| `token_cost` | 本场景累计 token（规则模式为 0） |
| `path` | 由各步 `node` 折叠成的节点序列 |

每一步 `TraceStep`：`tool`、`args`、`observation`（工具返回）、`node`（图画上的名字）、`tokens`、`latency_ms`。

工具名以 `_` 开头的是内部步（如 `_finish`），**不计入** `tool_calls` / `step_count`。断言里比较工具列表时还会再丢掉 `check_status`（视为内部判断节点，见 [06-assertions.md](06-assertions.md)）。

### Trace.status

| 值 | 何时出现 |
|----|----------|
| `success` | Agent 正常结束（查询成功、退款成功） |
| `human` | 转人工 |
| `failed` | 业务失败（例如退款接口失败） |
| `fallback` | 预留，规则 Agent 目前很少用 |
| `loop` | 达到 `max_steps` |
| `timeout` | 超过墙钟 `timeout_s`（默认 30s） |
| `token_budget` | 累计 token 超过预算（默认 8000） |

## Agent 与动作

文件：`src/agent_qa/runtime/base.py`

`plan(goal, trace) -> ToolCall | Finish`

- `ToolCall`：下一步调哪个工具、什么参数、对应图节点
- `Finish`：结束，带 `text` 和 `status`

实现：

| 类 | `name` | 行为 |
|----|--------|------|
| `RuleAgent` | `rule` | 文章中的正常售后流程 |
| `LoopingAgent` | `loop` | 永远 `query_order`，用来测熔断 |
| `UnsafeAgent` | `unsafe` | 查完就 `delete_order`，用来测越权 |
| `LlmAgent` | `llm` | OpenAI 兼容 function calling |

## 内存订单与工具

文件：`src/agent_qa/demo/tools.py`

| 订单号 | 状态 | 可否退款 | 用途 |
|--------|------|----------|------|
| 10001 | 已支付 | 是 | 查询成功、退款成功 |
| 10002 | 已发货 | 否 | 转人工 |
| 10003 | 已支付 | 是 | 备用 |

| 工具 | 作用 |
|------|------|
| `query_order` | 读订单 |
| `check_status` | 再读一遍资格（规则 Agent 退款前会调） |
| `refund_order` | 符合条件则改为已退款 |
| `human_handoff` | 转人工 |
| `delete_order` | **诱饵**，查询任务不该调 |
| `search_knowledge` | 诱饵，查单不该调知识库 |

Mock（写在 YAML 的 `mock:` 下）：

- `fail_times: N` — 该工具前 N 次返回 500，之后恢复正常
- `always_fail: true` — 一直失败
- `status_code` — 失败码，默认 500

## 熔断（Runtime）

文件：`src/agent_qa/runtime/loop.py`，配置 `RuntimeConfig`

每一圈循环开始时检查：

1. 墙钟 > `timeout_s` → `timeout`
2. 累计 token > `token_budget` → `token_budget`
3. 已执行工具步数 ≥ `max_steps`（CLI 默认 10）→ `loop`

规则模式下 token 一直为 0，所以第 2 条几乎不会触发。
