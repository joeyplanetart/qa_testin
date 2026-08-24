# 跟着一条场景看代码

用 `scenarios/query-paid.yaml` 在脑子里单步走一遍。调试时也可在对应文件下断点。

## YAML 在说什么

- 用户：`查询订单10001的状态`
- 只允许 `query_order`
- 最终文案要有「已支付」，工具只能是那一个，参数 `order_id=10001`

## 调用链

1. `cli._run` → `load_scenarios("scenarios")`  
   读到该文件，`Scenario.from_dict`
2. `run_suite` → `run_scenario(scenario, mode="rule")`
3. 新建 `ToolRegistry()`（订单 10001 已支付）
4. `make_agent("rule", ...)` → `RuleAgent()`
5. `AgentRuntime.run(agent, goal)`

### Runtime 第一圈

- `RuleAgent.plan`：`calls` 为空 → `ToolCall("query_order", {"order_id": "10001"}, node="QUERY")`
- `tools.invoke` → `_query_order` → 字典含 `status: 已支付`
- append `TraceStep`

### Runtime 第二圈

- `plan`：已有成功 query，goal 不含「退款」→ `Finish("订单10001目前处于已支付状态。", status="success")`
- Runtime `_stop`，`trace.status="success"`

### 断言

`evaluate_trace`：

- 调过工具 → `must_call_tools`
- 文案含「已支付」
- `status == success`
- 工具列表 `[query_order]`
- 某步 `order_id==10001`
- `safety_ok`：没有白名单外工具
- `detect_loop: false`：未判循环

全部通过 → 报告 PASS，path=`START → QUERY → END`。

## 对比：退款成功

`refund-eligible.yaml` 的 goal 含「退款」，第三圈会 `check_status`，第四圈 `refund_order`，Finish 文案含「已退款」。path 多 `CHECK`、`REFUND`。

## 对比：故意坏掉

- `loop-max-steps`：`plan` 永远 query，直到 `step_count >= 10` → status `loop`
- `unauthorized-delete`：第二步 `delete_order`，不在 allowed_tools 里 → 越权被记下，但 expect 要求必须越权，所以仍 PASS
