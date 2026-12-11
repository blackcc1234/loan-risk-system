# -*- coding: utf-8 -*-
"""线上采集：接管浏览器 → 逐家搜索 → 列表解析 → 详情解析 → 断点续采 → 落盘自检。

与 run_demo.py 共用 parse_list / parse_detail / validate 三层，
差别只在于这里的数据来自真实页面（browser_takeover 接管的人工已验证会话）。
"""
import csv
import json
import random
import time

from playwright.sync_api import sync_playwright

import browser_takeover as bt
import config
import validate as vd
from parse_detail import parse_detail, validate_detail
from parse_list import parse_list

random.seed()


def load_progress():
    if config.PROGRESS_FILE.exists():
        data = json.loads(config.PROGRESS_FILE.read_text("utf-8"))
        data.setdefault("problems", [])
        return data
    return {"done": [], "failed": {}, "problems": []}


def save_progress(p):
    config.PROGRESS_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.PROGRESS_FILE.write_text(json.dumps(p, ensure_ascii=False, indent=2), "utf-8")


def append_row(rec):
    cols = config.FIELDS + config.EXTRA_FIELDS
    new_file = not config.CSV_FILE.exists()
    config.CSV_FILE.parent.mkdir(parents=True, exist_ok=True)
    with config.CSV_FILE.open("a", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        if new_file:
            w.writeheader()
        w.writerow({k: ("" if rec.get(k) is None else rec.get(k)) for k in cols})


def main():
    progress = load_progress()
    targets = config.TARGET_COMPANIES
    with sync_playwright() as pw:
        browser, ctx, page = bt.attach(pw)
        print(f"已接管浏览器：{page.url}")
        for i, name in enumerate(targets, 1):
            if name in progress["done"]:
                print(f"({i:02d}) 断点续采跳过：{name}")
                continue
            for attempt in (1, 2):
                try:
                    bt.search(page, name)
                    cards = parse_list(page.content(), page.url)
                    # 只认目标主体：名称完全一致才点进去，避免同名分公司串行
                    exact = [c for c in cards if c["企业名称"] == name]
                    if not exact:
                        progress["failed"][name] = "搜索结果无同名主体"
                        print(f"({i:02d}) 未命中同名主体：{name}")
                        break
                    html = bt.open_detail(page, exact[0]["统一社会信用代码"])
                    if not html:
                        raise RuntimeError("详情页未加载")
                    rec = parse_detail(html)
                    ok, missing = validate_detail(rec)
                    if not ok:
                        msg = f"{name}：字段缺失 {missing}，第 {attempt} 次重采"
                        progress["problems"].append(msg)
                        print(f"({i:02d}) {msg}")
                        time.sleep(random.uniform(*config.DETAIL_INTERVAL_RANGE))
                        continue
                    append_row(rec)
                    progress["done"].append(name)
                    save_progress(progress)
                    print(f"({i:02d}) 已入库 {rec['统一社会信用代码']} {name}"
                          f" [{rec['经营状态']}] {rec['省市区']}")
                    break
                except Exception as e:                       # 网络抖动/页面改版
                    progress["problems"].append(f"{name}：第 {attempt} 次异常 {e}")
                    print(f"({i:02d}) 异常：{e}，{config.PAGE_RETRY}s 后重试")
                    time.sleep(config.PAGE_RETRY)
            time.sleep(random.uniform(*config.LIST_INTERVAL_RANGE))
        browser.close()                                      # 只断开 CDP 连接

    rows = list(csv.DictReader(config.CSV_FILE.open(encoding="utf-8-sig", newline="")))
    uc = vd.check_uscc_all(rows)
    print(f"\n最终落盘 {len(rows)} 行；信用代码通过率 {uc['通过率']}；"
          f"重复：{vd.check_duplicates(rows)['是否存在重复']}")
    print(f"问题清单 {len(progress['problems'])} 条，详见 {config.PROGRESS_FILE.name}")


if __name__ == "__main__":
    main()
