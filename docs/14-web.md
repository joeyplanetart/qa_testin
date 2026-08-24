# Web 控制台

在仓库根目录：

```bash
source .venv/bin/activate
pip install -e ".[dev]"    # 已装过可跳过；需含 fastapi / uvicorn
agent-qa serve
```

浏览器打开 http://127.0.0.1:8000

| 页面 | 做什么 |
|------|--------|
| `/` 总览 | 选规则/LLM、最大步数，一键跑全部 YAML 用例 |
| `/scenarios` | 用例卡片（就是 `scenarios/`） |
| `/scenarios/{id}` | 白名单、期望、只跑这一条、上次 Trace |
| `/results` | KPI、路径覆盖、逐步时间线 |
| `/help` | 越权、循环等白话 |
| `/api/docs` | FastAPI 自动文档 |

默认请用**规则模式**（不耗 token）。LLM 未配置 Key 时点 LLM 会提示错误。

最近一次结果存在**进程内存**里，关停服务后页面清空，但 `reports/index.html` 仍在磁盘上。

改端口：`agent-qa serve --port 8080`

## 界面

控制台用 Tailwind CSS + daisyUI，通过 CDN 引入，模板在 `src/agent_qa/web/templates/`，公共组件（KPI 卡、路径链、Trace 时间线、PASS/FAIL 徽章）收在 `_partials.html` 的宏里。

右上角可切换深色 / 浅色，选择记在浏览器 `localStorage`。

**断网或内网环境**：CDN 拉不到时页面会退化成无样式的纯 HTML，功能不受影响。若必须离线使用，把 daisyUI 与 Tailwind 的产物下载到 `src/agent_qa/web/static/` 并改 `base.html` 里的两个链接即可。

`reports/index.html` 是另一套实现：样式全部内联，不依赖 CDN，方便直接发给别人或贴进工单，同样支持深浅色切换。
