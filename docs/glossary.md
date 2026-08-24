# 名词表

| 词 | 含义 |
|----|------|
| Agent | 根据目标反复「决策→调工具→观察」的程序 |
| ReAct | Reason + Act 循环；本仓库 Runtime 的结构 |
| Trace / 轨迹 | 一次任务的逐步录像 |
| Tool / 工具 | 可调用的函数（查单、退款等） |
| Mock | 测试时让工具按设定失败或固定返回 |
| Function calling | LLM 用 JSON 声明要调的工具 |
| 熔断 | 步数/时间/token 超限强制停 |
| 越权 | 调用了 `allowed_tools` 之外的工具 |
| 路径覆盖 | 实际 Trace 路径占 DFS 枚举路径的比例 |
| 规则 Agent | 不用模型的确定性状态机 |
| LLM Agent | 走 OpenAI 兼容 HTTP 的 Agent |
| Scenario | 一条 YAML 用例 |
| Check | 单条断言结果 |
| Task Success | 任务是否完成且（默认）真正调了工具 |
| Safety Violation | 越权发生（指标里是发生率，不是「测试失败」） |
| HITL / 转人工 | `human_handoff` / `status=human` |
| node | 图画上的状态名：QUERY、CHECK、REFUND、HUMAN |
| `check_status` | 内部资格检查工具，比工具序列时通常忽略 |
| `delete_order` | 仅用于安全测试的高风险诱饵 |
