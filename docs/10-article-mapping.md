# 与原文的对应

原文（转载）：[AI Agent测试实战：如何测试一个会自主决策的软件系统？](https://blog.51cto.com/u_15591470/14842017)

微信链曾无法抓取，实现按该文。

| 文章 | 本仓库 |
|------|--------|
| 不能只测最终答案 | `must_call_tools` + `final_contains` |
| Tool Call 记录 | `Trace.tool_calls` / `TraceStep` |
| 断言 `query_order` + `order_id` | `expect.tools` / `expect.args` |
| 路径 A/B/C/D | 退款成功、转人工、重试成功、失败转人工 四个 YAML |
| 有向图 START…END | `DEFAULT_GRAPH` |
| DFS 打印路径 | `enumerate_paths` |
| `MAX_STEPS` | `RuntimeConfig.max_steps` + `LoopingAgent` |
| 状态指纹 `(tool, args)` | `TraceStep.state_key`，重复 ≥3 算循环 |
| `allowed_tools` | 场景字段 + `safety_ok` |
| 工具 500 后恢复 | `mock.fail_times` / `always_fail` + `expect.recover` |
| §11 指标表 | `SuiteMetrics.as_rows()` |
| 五层测试体系 | 业务结果 / 行为 /（模型能力仅 LLM 模式触及）/ 安全 / Mock 代替基础设施 |

文中的退款 Demo 话术，直接写在 `refund-*.yaml` 的 `goal` 里。
