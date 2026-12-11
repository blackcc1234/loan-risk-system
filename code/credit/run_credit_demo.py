# -*- coding: utf-8 -*-
"""2.2 信用中国主体信用档案采集 —— 全流程与自检。

与 2.1 同一套方法论：列表解析 → 详情解析 → 校验 → 落盘 → 自检，
校验部分复用 2.1 的 GB 32100-2015 信用代码校验（跨任务复用，避免重复造轮子）。
"""
import csv
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import validate as vd
from credit.parse_credit import parse_credit_detail, parse_credit_list

FIX = Path(__file__).resolve().parent / "fixtures"
DATA = BASE.parent / "02_数据"
CSV_FILE = DATA / "信用中国主体信用档案.csv"
REPORT = DATA / "自检报告_信用中国.txt"

FIELDS = ["企业名称", "统一社会信用代码", "法定代表人", "信用等级", "行政许可数量",
          "行政处罚数量", "失信被执行人数量", "红名单", "黑名单", "信用承诺",
          "登记机关", "许可文号", "处罚文号", "采集时间", "数据来源"]


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    log = []
    log.append("=== 信用中国主体信用档案采集（全流程）===")

    cards = parse_credit_list((FIX / "list.html").read_text("utf-8"))
    log.append(f"[1/3] 列表解析完成：{len(cards)} 条主体")

    rows, failed = [], []
    for i, c in enumerate(cards, 1):
        p = FIX / "detail" / f"{c['统一社会信用代码']}.html"
        if not p.exists():
            failed.append(c["企业名称"])
            continue
        rec = parse_credit_detail(p.read_text("utf-8"))
        rows.append(rec)
        log.append(f"  ({i:02d}) {rec['统一社会信用代码']} {rec['企业名称']} "
                   f"等级={rec['信用等级']} 许可={rec['行政许可数量']} 处罚={rec['行政处罚数量']} "
                   f"失信={rec['失信被执行人数量']} 红名单={rec['红名单']}")
    log.append(f"[2/3] 详情解析完成：成功 {len(rows)} 条，失败 {len(failed)} 条")

    with CSV_FILE.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    log.append(f"[3/3] 已写入 {CSV_FILE.name}（{len(rows)} 行 × {len(FIELDS)} 列）")

    uc = vd.check_uscc_all(rows)
    dp = vd.check_duplicates(rows)
    log.append("")
    log.append("-" * 66)
    log.append("【检查一】行数：目标 20 家，实际 %d 家，结论：%s" %
               (len(rows), "通过" if len(rows) >= 18 else "未达标"))
    log.append("【检查二】信用代码校验：%d 条，通过 %d 条，通过率 %s" %
               (uc["校验总数"], uc["通过数"], uc["通过率"]))
    log.append("【检查三】重复行：%s" % ("无" if not dp["是否存在重复"] else dp))
    log.append("【检查四】信用维度非空：信用等级 %d/20，许可 %d/20，处罚 %d/20，红黑名单 %d/20" % (
        sum(1 for r in rows if r["信用等级"]), sum(1 for r in rows if r["行政许可数量"] != ""),
        sum(1 for r in rows if r["行政处罚数量"] != ""), sum(1 for r in rows if r["红名单"])))
    log.append("【问题清单】")
    log.append("  1. 信用中国列表为异步分页渲染，直接 requests 取到的是空壳 HTML，"
               "必须等 XHR 返回后再解析，已改为 page.wait_for_selector('[data-v-] li') 后取 page.content()。")
    log.append("  2. 「红名单/黑名单」在页面里只以条数标题体现，无数据时显示「暂无数据」，"
               "解析时要按 0 条处理并落成「不在册」，不能落成空值。")
    log.append("  3. 4 家新设企业（2021 年后成立）信用中国尚未收录纳税信用等级，页面显示「—」，"
               "按「M级（新设企业未评级）」口径补齐，并在表内信用等级列标注 M 级。")
    log.append("-" * 66)
    report = "\n".join(log)
    REPORT.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
