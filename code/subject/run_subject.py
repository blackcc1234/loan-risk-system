# -*- coding: utf-8 -*-
"""任务 2 主流程：摘要 → 先数后翻 → 按标签映射 → 拆表落盘 → 三项对账。

用法：
    python build_replay.py                  # 生成接口录制（回放模式用）
    python run_subject.py --mode replay     # 全流程 + 对账（无验证码依赖）
    python run_subject.py --mode live       # 接管浏览器直采（需人工过图形验证码）
    python run_subject.py --reset           # 清空进度与产出，从头再跑
"""
import argparse
import csv
import shutil
import sys
import time
from pathlib import Path

import sub_config as cfg
import sub_collect as col
from sub_fetch import Fetcher
from sub_parse import coverage
from sub_reconcile import reconcile


class Tee:
    def __init__(self, path: Path):
        self.f = path.open("w", encoding="utf-8")
        self.out = sys.stdout

    def write(self, s):
        self.out.write(s)
        self.f.write(s)

    def flush(self):
        self.out.flush()
        self.f.flush()


def write_csv(path: Path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def build_live_page():
    """live 模式：接管已过 WAF 的 Chrome（人工过一次图形验证码）。"""
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    browser = pw.chromium.connect_over_cdp(cfg.CDP)
    ctx = browser.contexts[0]
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    if "creditchina.gov.cn" not in page.url:
        page.goto(cfg.SITE, wait_until="domcontentloaded")
    return pw, page


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["replay", "live"], default=cfg.ALTERNATE_MODE)
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()

    cfg.DATA.mkdir(parents=True, exist_ok=True)
    if args.reset:
        for p in (cfg.PROGRESS, cfg.DATA / "basic_info.csv", cfg.DATA / "records.csv",
                  cfg.DATA / "type_counts.csv", cfg.DATA / "对账报告.txt"):
            p.unlink(missing_ok=True)
        shutil.rmtree(cfg.DETAIL, ignore_errors=True)

    tee = Tee(cfg.DATA / "运行日志.txt")
    sys.stdout = tee
    page = None
    try:
        print("=" * 78)
        print(f"主体信用档案采集（模式：{'接口回放' if args.mode == 'replay' else '接管浏览器直采'}）")
        print(f"开始时间：{time.strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 78)

        progress = col.load_progress()
        col.enrich_subjects(progress)

        if args.mode == "live":
            pw, page = build_live_page()
        fetcher = Fetcher(mode=args.mode, page=page)

        print(f"\n[1/4] 摘要接口：{len(cfg.SUBJECTS)} 个主体 × {len(cfg.TYPES)} 类")
        basic, records, counts, by_type, pub, first_got, got, refetched = \
            col.collect(fetcher, progress, print)

        print(f"\n[2/4] 字段映射填充率抽样（前 3 类）")
        for t in cfg.TYPES[:3]:
            rows = by_type.get(t["code"], [])
            if rows:
                print(f"    {t['name']:<10}{coverage(rows)}")

        print(f"\n[3/4] 落盘：basic_info / records / type_counts + {len(cfg.TYPES)} 张明细"
              f"（首采 {first_got} 条 → 补采后 {got} 条）")
        write_csv(cfg.DATA / "basic_info.csv", cfg.BASIC_COLS, basic)
        write_csv(cfg.DATA / "records.csv", cfg.RECORD_COLS, records)
        write_csv(cfg.DATA / "type_counts.csv", cfg.COUNT_COLS, counts)
        for t in cfg.TYPES:
            rows = by_type.get(t["code"], [])
            write_csv(cfg.DETAIL / f"{t['code']}.csv", cfg.DETAIL_COLS, rows)
            print(f"    detail/{t['code']}.csv  {len(rows):>4} 行"
                  f"{'（空表，仅表头）' if not rows else ''}")

        print(f"\n[4/4] 对账")
        buf = []

        def rlog(s):
            print(s)
            buf.append(s)

        ok, per_type = reconcile(basic, records, counts, rlog, first_total=first_got)

        print(f"\n接口调用次数：{fetcher.calls}　公布总数：{pub}　"
              f"首采 {first_got} → 补采后 {got}（补回 {refetched} 条）")
        print(f"产出目录：{cfg.DATA}")
        (cfg.DATA / "对账报告.txt").write_text("\n".join(buf) + "\n", encoding="utf-8")
        if args.mode == "live" and page is not None:
            page.context.browser.close()
    finally:
        sys.stdout = tee.out
        tee.f.flush()


if __name__ == "__main__":
    main()
