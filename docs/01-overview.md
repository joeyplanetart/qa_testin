# 项目是干什么的

## 一句话

这是一个 **Agent 行为测试平台**：不只看最终回答像不像，还要检查它有没有调用正确工具、参数对不对、路径是否合理、会不会死循环、会不会越权。

Demo 业务是电商售后：「查订单 → 判断能否退款 → 退款或转人工」。订单数据在内存里，**没有真实支付/CRM**。

## 为什么需要它

传统接口测试是：固定输入 → 固定流程 → 断言 JSON。

Agent 是：用户说一句话 → 模型/规则自己决定调哪些工具 → 根据观察再决策。同一个「查询订单10001」，Agent 可能真去查库，也可能随口猜「已支付」。只断言最终文案会漏掉「猜答案」这种质量问题。

本仓库把一次执行记成 **Trace（轨迹）**，再对轨迹做多层断言，最后汇总成指标和 HTML 报告。

## 已经实现 vs 没有实现

**已实现**

- 规则 Agent（状态机，默认可复现、0 token）
- OpenAI 兼容 LLM Agent（可选）
- 内存工具：`query_order` / `check_status` / `refund_order` / `human_handoff` / `delete_order` / `search_knowledge`
- Mock 失败（前 N 次 500、一直失败）
- YAML 场景 + pytest + CLI `agent-qa run`
- DFS 路径枚举与覆盖率
- 三重熔断：最大步数、墙钟、token 预算
- 中文 HTML 报告 **以及 Web 控制台**（`agent-qa serve`） + `suite.json`

**未实现（避免误以为有）**

- LLM / 套件结果缓存
- 账号登录、多人协作后台
- 对接真实订单系统
- 在 Web 里在线编辑并保存 YAML（目前浏览 + 执行）

## 两种运行模式

| 模式 | 命令 | Token | 结果是否稳定 |
|------|------|-------|----------------|
| `rule`（默认） | `agent-qa run --mode rule` | 0 | 判定稳定；耗时 ms 会抖 |
| `llm` | `agent-qa run --mode llm` | 每次真实请求 | 不稳定 |

`--mode llm` 时，YAML 里 `agent: loop` / `agent: unsafe` **仍然走规则变体**（专门用来测熔断和越权），不会把死循环丢给大模型去烧额度。
