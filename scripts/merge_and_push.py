#!/usr/bin/env python3
"""
MLCC 每日报价校验、归档与自动推送脚本
用法:
  python scripts/merge_and_push.py --csv incoming/workbuddy_mlcc_quotes_20261223.csv
  python scripts/merge_and_push.py --latest --push
"""
import argparse
import csv
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WATCHLIST_PATH = os.path.join(ROOT_DIR, "data", "watchlist.json")
HISTORY_PATH = os.path.join(ROOT_DIR, "data", "history.json")
INCOMING_DIR = os.path.join(ROOT_DIR, "incoming")


def find_latest_csv():
    files = sorted(glob.glob(os.path.join(INCOMING_DIR, "*.csv")))
    if not files:
        raise FileNotFoundError(f"在 {INCOMING_DIR} 目录下未找到任何 CSV 文件")
    return files[-1]


def infer_date_from_filename(filepath: str) -> str:
    m = re.search(r"(20\d{2})(\d{2})(\d{2})", os.path.basename(filepath))
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    return datetime.now().strftime("%Y-%m-%d")


def load_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def merge_csv(csv_path: str, date_str: str):
    watchlist = load_json(WATCHLIST_PATH)
    history = load_json(HISTORY_PATH)
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    # 建立当日抓取映射（按料号大写匹配）
    incoming_map = {}
    for raw_row in rows:
        row = {
            (k.strip() if isinstance(k, str) else k): (v.strip() if isinstance(v, str) else v)
            for k, v in raw_row.items()
            if k is not None
        }
        mpn = str(row.get("料号", "")).strip()
        if not mpn or mpn.lower() == "nan":
            continue
        try:
            price = float(row.get("市场参考价(RMB/PCS)", 0) or 0)
        except (ValueError, TypeError):
            price = 0.0
        try:
            dom_price = float(row.get("国产对标价(RMB/PCS)", 0) or 0)
        except (ValueError, TypeError):
            dom_price = 0.0
        incoming_map[mpn.upper()] = {
            "price_rmb": round(price, 4),
            "domestic_rmb": round(dom_price, 4) if dom_price > 0 else None,
            "lead_time": str(row.get("交期") or "现货").strip(),
            "stock_status": str(row.get("库存状态") or "正常").strip(),
        }

    # 获取最近一次历史快照，用于缺失兜底与异常波动检测
    prev_map = {}
    prev_snaps = [s for s in history.get("snapshots", []) if s["date"] < date_str]
    if prev_snaps:
        for item in prev_snaps[-1].get("items", []):
            prev_map[item["mpn"].upper()] = item

    new_items = []
    warnings = []
    carried_count = 0

    for w in watchlist:
        mpn = w["mpn"]
        key = mpn.upper()
        rec = incoming_map.get(key)
        prev = prev_map.get(key)

        if rec and rec["price_rmb"] > 0:
            price = rec["price_rmb"]
            # 异常波动校验（单日涨跌超 50% 给出预警日志）
            if prev and prev["price_rmb"] > 0:
                pct = abs(price - prev["price_rmb"]) / prev["price_rmb"]
                if pct > 0.5:
                    warnings.append(
                        f"[大幅波动] {mpn}: 前日 ¥{prev['price_rmb']} -> 今日 ¥{price} ({pct*100:.1f}%)"
                    )
            dom = w.get("domestic_ref_price")
            if w.get("domestic_is_estimate", True):
                dom = rec["domestic_rmb"] if rec["domestic_rmb"] else round(price * 0.5, 4)

            new_items.append({
                "mpn": mpn,
                "price_rmb": price,
                "domestic_rmb": round(dom, 4),
                "lead_time": rec["lead_time"],
                "stock_status": rec["stock_status"],
                "carried_forward": False
            })
        elif prev:
            # 兜底：沿用前一日有效数据，防止走势图归零断崖
            carried_count += 1
            warnings.append(f"[缺失兜底] {mpn}: 当日未抓到有效价格，已沿用前日 ¥{prev['price_rmb']}")
            new_items.append({
                "mpn": mpn,
                "price_rmb": prev["price_rmb"],
                "domestic_rmb": prev["domestic_rmb"],
                "lead_time": prev.get("lead_time", "现货"),
                "stock_status": "沿用前日",
                "carried_forward": True
            })
        else:
            warnings.append(f"[严重缺失] {mpn}: 无今日数据且无历史数据可沿用")

    # 幂等写入：覆盖同一天的快照，按日期升序排列
    snapshots = [s for s in history.get("snapshots", []) if s["date"] != date_str]
    snapshots.append({
        "date": date_str,
        "source_file": os.path.basename(csv_path),
        "items": new_items
    })
    snapshots.sort(key=lambda x: x["date"])

    history["watchlist"] = watchlist
    history["snapshots"] = snapshots
    history["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")

    save_json(HISTORY_PATH, history)
    print(f"✅ 已完成 {date_str} 数据合并：共 {len(new_items)} 条（其中兜底沿用 {carried_count} 条）")
    for w_msg in warnings:
        print("  ⚠️", w_msg)


def git_push(date_str: str):
    cmds = [
        ["git", "add", "data/history.json", "data/watchlist.json"],
        ["git", "commit", "-m", f"chore(data): update MLCC daily quotes {date_str}"],
        ["git", "push"]
    ]
    for cmd in cmds:
        print("▶ 执行:", " ".join(cmd))
        res = subprocess.run(cmd, cwd=ROOT_DIR, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            if "nothing to commit" in (res.stdout + res.stderr).lower():
                print("ℹ️ 数据无变更，跳过推送。")
                return
            print("❌ Git 执行失败:", res.stderr.strip())
            sys.exit(res.returncode)
    print("🚀 已推送到远程仓库，云端托管页面将在 30 秒内自动刷新。")


def main():
    parser = argparse.ArgumentParser(description="MLCC 每日报价合并与推送工具")
    parser.add_argument("--csv", help="指定当日 WorkBuddy 产出的 CSV 路径")
    parser.add_argument("--latest", action="store_true", help="自动读取 incoming/ 下最新的 CSV")
    parser.add_argument("--date", help="手动指定日期 YYYY-MM-DD（默认从文件名提取）")
    parser.add_argument("--push", action="store_true", help="合并后自动 git commit & push")
    args = parser.parse_args()

    csv_path = args.csv if args.csv else (find_latest_csv() if args.latest else None)
    if not csv_path or not os.path.exists(csv_path):
        print("❌ 请通过 --csv 指定文件路径，或使用 --latest 读取 incoming/ 目录最新文件。")
        sys.exit(1)

    date_str = args.date or infer_date_from_filename(csv_path)
    merge_csv(csv_path, date_str)

    if args.push:
        git_push(date_str)


if __name__ == "__main__":
    main()
