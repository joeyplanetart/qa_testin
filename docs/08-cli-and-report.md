# CLI 与 HTML 报告

## 命令

入口：`src/agent_qa/cli.py`，安装后命令名 `agent-qa`。

```text
agent-qa run [--mode rule|llm] [--scenarios DIR] [--out DIR] [--max-steps N]
```

| 参数 | 默认 | 说明 |
|------|------|------|
| `--mode` | `rule` | 见 [01-overview.md](01-overview.md) |
| `--scenarios` | `scenarios` | 文件或目录 |
| `--out` | `reports` | 写入 `index.html` 和 `suite.json` |
| `--max-steps` | `10` | 传给 `RuntimeConfig.max_steps` |

退出码：`0` 套件全过；`1` 有失败；`2` 场景路径不存在；`3` LLM 模式缺 Key。

## HTML `reports/index.html`

模板：`src/agent_qa/report/templates/index.html`  
生成：`write_html_report()`。

页面结构：

1. 标题与 mode、路径/节点覆盖
2. 套件通过横幅与 `passed/total`
3. KPI 卡片（`as_rows()`）
4. 期望路径表 + 未覆盖路径（红色）
5. 场景表：PASS/FAIL、goal、步数、path、是否越权/循环、逐步时间线

时间线来自 `trace.steps`：`node · tool args`，最后一行是终态文案。

## `reports/suite.json`

与 HTML 同源：`mode`、`metrics`、`coverage`、每个 run 的 `checks` 和完整 `trace`。适合自己写脚本对比两次运行（注意 `latency_ms` 不宜做精确相等）。

## 控制台

`print_console`：先打指标，再逐场景 PASS/FAIL；失败时打印未通过的 check 名称和 detail。
