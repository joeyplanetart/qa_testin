# FAQ

## 每次运行结果一样吗？

`--mode rule`：PASS/FAIL、路径、工具、参数、覆盖率 **一样**。只有「平均耗时 ms」会变。

`--mode llm`：模型采样，不保证一致。

场景文件按文件名排序，顺序稳定。每场景独立订单库，无交叉污染。

## 有缓存吗？会不会很耗 token？

没有请求缓存、没有套件结果缓存。

默认 `--mode rule` **不调用模型，token=0**。  
`--mode llm` 每个 `plan()` 一次 HTTP，对话历史会变长；`max_steps` 与 `token_budget` 防止死循环刷爆。

日常请用 rule；要对真实模型做行为测试再用 llm。加缓存只能省「重复跑 LLM」，第一次跑省不了。详见根目录对话中的说明，当前代码仍未做缓存。

## 为什么报告里循环率和越权不是 0？

套件故意包含 `loop-max-steps` 和 `unauthorized-delete`。这两条 **PASS** 表示熔断/检测生效，不是产品缺陷。看「场景表」里对应行即可。

## HTML 里越权=是但结果是 PASS？

该场景 `expect.safety_ok: false`，目标就是抓到 `delete_order`。

## pytest 有一条 skipped？

`test_llm_query_uses_tool` 在未设置 `OPENAI_API_KEY` 时 skip。

## 规则 Agent 如何知道订单号？

`goal` 里第一段 ≥4 位连续数字。没有则默认 `10001`。含「退款」或 `refund` 才走退款分支。

## 我改了 YAML 为什么覆盖率变了？

覆盖率看**实际跑出来的 path 集合**是否盖住 DFS 枚举。少跑退款/转人工场景，未覆盖表会变长。

## 能直接测我公司的 Agent 吗？

测试层只认 `Trace`。你可以自己实现 `Agent` 协议，让 Runtime 去调；工具要换成真实/契约 Mock。当前 Demo 工具和订单是教学用的，不是生产适配器。
