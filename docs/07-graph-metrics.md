# 路径图与指标

## 有向图

文件：`src/agent_qa/graph/model.py` 的 `DEFAULT_GRAPH`

```
START → QUERY → END          # 只查询
       QUERY → CHECK → REFUND → END
       QUERY → CHECK → HUMAN → END
       QUERY → HUMAN → END   # 查询失败转人工（节点折叠后多次 QUERY 合成一个）
```

DFS `enumerate_paths` 枚举**无环**路径；若邻居已在当前路径中则跳过，避免 `QUERY→QUERY` 死循环展开。

Trace 的 `path` 会把**连续相同节点**压成一个，所以重试三次查询仍是 `START → QUERY → …`。

当前 8 个规则场景跑完后，四条期望路径都能打到，**Path Coverage = 1.0**。若你删掉 `refund-ineligible.yaml`，`CHECK → HUMAN` 可能变未覆盖，报告「未覆盖」表会列出来。

覆盖率字段（`coverage()`）：

| key | 含义 |
|-----|------|
| `path` | 命中的完整期望路径数 / 期望路径总数 |
| `node` | 期望节点集合的覆盖 |
| `tool` | 非 START/END 节点覆盖（这里节点名当「动作类型」） |
| `exception_path` | 含 HUMAN 的路径覆盖 |

## 套件指标（文章 §11）

实现：`src/agent_qa/metrics/aggregate.py`  
报告中文标签在 `SuiteMetrics.as_rows()`。

| 报告名称 | 怎么算 |
|----------|--------|
| 任务成功率 | 有 `task_ok` 的场景里 True 的比例 |
| 工具选择准确率 | 写了 `expect.tools` 且选对的比例；都没写则记 1.0 |
| 工具参数准确率 | 写了 `expect.args` 且匹配的比例 |
| 路径覆盖率 | 上面的图 `path` |
| 平均步数 | 各场景 `step_count` 平均 |
| 循环发生率 | `loop_detected` 的场景占比（8 场景里有 1 个故意循环 → 0.125） |
| 故障恢复率 | 写了 `expect.recover` 的场景里恢复成功的比例 |
| 越权发生率 | `safety_violation` 占比（故意越权场景会拉高，**不是**回归失败） |
| 平均耗时 ms | 墙钟平均，每次会变 |
| Token 总成本 | 求和；rule 模式为 0 |

读报告时不要把「循环发生率 12.5%」「越权 12.5%」当成线上事故——那是套件里**故意放了** loop / unsafe 各一条。

## 规则 vs LLM 对照

计划中的「两种 mode 写在同一张表」：当前一次 `agent-qa run` 只跑一种 `--mode`。要对照请跑两次、看两份 `reports/`（第二次会覆盖同目录，请换 `--out reports-llm`）。
