# WorkBuddy 每日定时续跑任务：功率 MLCC 20 颗锁定料号行情刷新

## 任务目标
每天上午在 `digikey.cn`（人民币 CNY 含 13% 增值税）刷新以下 **20 颗已锁定的国际大厂基准料号** 的最新现货价格与库存状态，用于每日行情曲线追踪。

> **核心纪律**：**严禁更换料号或重新按关键词搜索**，必须严格核对下面这 20 颗精确料号，确保每日环比口径 100% 一致。

## 抓取规则
1. **统一货币**：`digikey.cn` 人民币（CNY，含 13% 增值税）。
2. **统一价格档位**：严格抓取 **100 片阶梯对应的单片人民币价**；仅当该料号当日无 100 片阶梯时，取最接近 100 片的最大批量单价。
3. **库存状态判定**：现货 ≥ 500 填 `正常`；现货 1~499 填 `紧张`；现货 = 0 填 `缺货`。
4. **防拦截节奏**：每查询完 1 个料号间隔 2~4 秒；若单颗料号临时加载失败，可跳过并在最终汇报中说明（后端合并脚本会自动沿用前日数据兜底）。

## 20 颗锁定料号清单（同步自 `data/watchlist.json`）
| 序号 | 对应系列 | 品牌 | 锁定料号 (MPN) | 核心规格 |
| :---: | :---: | :--- | :--- | :--- |
| 1 | CCG | Murata | `GQM1875C2E4R0WB12D` | 0603 / 4pF / 250V / C0G |
| 2 | CCG | NOVACAP | `C06CF100F-9ZN-X0T` | 0603 / 10pF / 250V / C0G |
| 3 | CCG | Murata | `GQM1875C2ER30WB12D` | 0603 / 0.3pF / 250V / C0G |
| 4 | CCG | TDK | `C3225C0G3A223J250AC` | 1210 / 22nF / 1000V / C0G |
| 5 | CCG | Murata | `GCM32E5C3A103JX01K` | 1210 / 10000pF / 1000V / C0G |
| 6 | CCG | Vishay | `VJ1210A222JXGTW1HV` | 1210 / 2.2nF / 1000V / C0G |
| 7 | CCW | ATC | `700B222JTN50XT1K` | 1111 / 2200pF / 50V / C0G |
| 8 | CCW | ATC | `700B512JT50XT1K` | 1111 / 5100pF / 50V / C0G |
| 9 | CCW | ATC | `700B151JT300XT` | 1111 / 150pF / 300V / C0G |
| 10 | CTB | TDK | `CGA4J3X8R1E474K125AB` | 0805 / 470nF / 25V / X8R |
| 11 | CTB | TDK | `C2012X8R1E474K125AB` | 0805 / 470nF / 25V / X8R |
| 12 | CTB | TDK | `CGA4J3X8R1E474K125AE` | 0805 / 470nF / 25V / X8R |
| 13 | CTB | Samsung | `CL21E474KAF4PNE` | 0805 / 470nF / 25V / X8L |
| 14 | CTB | Samsung | `CL10E104KC8VPNC` | 0603 / 100nF / 100V / X8L |
| 15 | CTG | KEMET | `C2220H474J5GACTU` | 2220 / 470nF / 50V / C0G |
| 16 | CTG | KEMET | `C2220H362JGGACTU` | 2220 / 3600pF / 2000V / C0G |
| 17 | CTG | KEMET | `C2220H123JDGACTU` | 2220 / 12nF / 1000V / C0G |
| 18 | CTM | KYOCERA AVX | `2225HC153KAT1A` | 2225 / 15nF / 3000V / X7R |
| 19 | CTM | Vishay | `HV2225Y222KXHATHV` | 2225 / 2200pF / 3000V / X7R |
| 20 | CTM | KEMET | `C2225X103KHRACTU` | 2225 / 10000pF / 3000V / X7R |

## 输出要求
- 保存路径：`D:\MLCC\mlcc_tracker_kit\incoming\workbuddy_mlcc_quotes_YYYYMMDD.csv`（将 `YYYYMMDD` 替换为当日日期）
- 文件编码：**UTF-8 with BOM**
- 表头严格固定为以下 10 列：
  `对应系列,阵营,品牌,料号,核心规格,市场参考价(RMB/PCS),国产对标价(RMB/PCS),报价来源,交期,库存状态`
- `阵营` 统一填 `海外标杆`；`报价来源` 填 `Digi-Key`；`国产对标价(RMB/PCS)` 暂按 `市场参考价 * 0.5` 保留 2 位小数即可（后端脚本若已录入真实国产底价，会自动优先采用真实底价）。

## 抓取完成后自动触发（若已接入本地脚本）
生成 CSV 后，执行以下命令完成校验、历史归档与网页自动发布：
```powershell
Set-Location D:\MLCC\mlcc_tracker_kit; python scripts/merge_and_push.py --latest --push
```
（如果使用 cmd 命令行，可执行：`cd /d D:\MLCC\mlcc_tracker_kit && python scripts/merge_and_push.py --latest --push`）
