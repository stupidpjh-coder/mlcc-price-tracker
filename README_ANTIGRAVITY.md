# 功率 MLCC 每日报价看板 — 交付给反重力（Antigravity）的组装与部署清单

本工具包已完成业务架构、20 颗海外标杆料号池、手机/电脑双端自适应看板及防脏数据合并脚本。请按以下步骤完成本地建库、云端上线与每日定时联调。

## 目录结构
```text
mlcc_tracker_kit/
├── index.html                        # 生产版看板（手机卡片流+电脑表格+内外视角切换）
├── data/
│   ├── watchlist.json                # 锁定的 20 颗基准料号（可在此填入国产真实底价）
│   └── history.json                  # 每日历史行情数据（网页动态 fetch 此文件）
├── incoming/                         # 存放 WorkBuddy 每天抓回的 CSV 文件
├── scripts/
│   └── merge_and_push.py             # 校验、缺失兜底、合并 history.json 并自动 git push
└── prompts/
    └── workbuddy_daily_prompt.md     # 发给 WorkBuddy 的每日锁死料号抓取指令
```

## 请反重力协助完成的 4 件事

### 1. 初始化 Git 仓库与本地验证
- 将本目录初始化为 Git 仓库（建议推送到用户的私有或公开 GitHub 仓库，例如 `mlcc-price-tracker`）。
- 本地起一个静态服务（如 `python -m http.server 8080`），打开 `http://localhost:8080` 验证：
  - 电脑端显示完整表格 + 双 ECharts 图表；
  - 手机窄屏模式自动切换为卡片流，无横向滚动条；
  - 默认处于 **“对外行情视角”**（隐藏国产底价与降本测算）；
  - 点击右上角锁图标（默认口令 `8888`）或访问 `?mode=internal`，可切换至 **“内部测算视角”**。

### 2. 部署到国内秒开的静态托管平台（免费）
- 推荐将 GitHub 仓库绑定到 **腾讯云 EdgeOne Pages** 或 **Cloudflare Pages**（构建命令留空，输出目录填根目录 `.`）。
- 绑定完成后，只要 `scripts/merge_and_push.py --latest --push` 将最新 `data/history.json` 推到 GitHub，外网分享链接就会在 30 秒内自动更新。

### 3. 串联 WorkBuddy 每日定时跑批
- 在 Windows 任务计划程序（或现有 Agent 调度器）中配置每天 **08:30** 触发：
  1. 调用 WorkBuddy 按 `prompts/workbuddy_daily_prompt.md` 抓取 20 颗料号，输出到 `incoming/workbuddy_mlcc_quotes_YYYYMMDD.csv`。
  2. 运行 `python scripts/merge_and_push.py --latest --push`。

### 4. 后期录入国产真实底价的方法
- 打开 `data/watchlist.json`，找到对应料号，将 `domestic_ref_price` 改为真实含税底价，并将 `domestic_is_estimate` 改为 `false`，再推一次 Git 即可永久生效（以后每天抓海外价时不会覆盖你的真实国产底价）。
