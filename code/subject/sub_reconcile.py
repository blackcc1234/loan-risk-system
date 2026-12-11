# -*- coding: utf-8 -*-
"""三项对账 v2：把「首采 → 补采」两阶段的数字都摆出来，再判三项是否成立。"""
import csv
from collections import Counter
from pathlib import Path

import sub_config as cfg


def _rows(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def reconcile(basic, records, counts, log, first_total=None):
    ok_all = True
    log("=" * 80)
    log("主体信用档案采集 —— 三项对账（首采 → 补采）")
    log("=" * 80)

    per_type = {t["code"]: len(_rows(cfg.DETAIL / f"{t['code']}.csv")) for t in cfg.TYPES}

    # —— 对账 1
    s = sum(per_type.values())
    ok1 = s == len(records)
    ok_all &= ok1
    log("\n【对账 1】8 张明细行数之和 == records.csv 行数")
    for t in cfg.TYPES:
        log(f"    {t['name']:<10}{per_type[t['code']]:>4} 行   detail/{t['code']}.csv")
    log(f"    合计 {s} 行   records.csv {len(records)} 行   → "
        f"{'一致 ✓' if ok1 else '不一致 ✗（差额 %d）' % (s - len(records))}")

    # —— 对账 2
    log("\n【对账 2】每条明细行数 <= type_counts.csv 该类公布总数")
    ok2 = True
    for c in counts:
        flag = c["最终条数"] <= c["公布总数"]
        ok2 &= flag
        extra = ""
        if c["补采条数"]:
            extra = f"  （首采 {c['首次采集']} + 补采 {c['补采条数']}）"
        log(f"    {c['类型名称']:<10}公布 {c['公布总数']:>3} / 最终 {c['最终条数']:>3}"
            f"   {'✓' if flag else '✗'}{extra}")
    ok_all &= ok2
    log(f"    结论：{'全部不超上限 ✓' if ok2 else '存在越界 ✗'}")

    # —— 对账 3
    log("\n【对账 3】basic_info 的 credit_code 与 20 个主体一一对应")
    want = [c for _, c in cfg.SUBJECTS]
    have = [b["credit_code"] for b in basic]
    dup = {k: v for k, v in Counter(have).items() if v > 1}
    missing = [c for c in want if c not in have]
    extra = [c for c in have if c not in want]
    orphan = [r["record_id"] for r in records if r["credit_code"] not in have]
    ok3 = not dup and not missing and not extra and not orphan
    ok_all &= ok3
    log(f"    主体清单 {len(want)} 家 / basic_info {len(have)} 行 / "
        f"缺失 {len(missing)} / 多余 {len(extra)} / 重复 {len(dup)} / 孤儿明细 {len(orphan)}")
    log(f"    结论：{'一一对应 ✓' if ok3 else '不满足 ✗'}")

    # —— 空表 / 漏采 / 补采
    log("\n【空表 / 漏采 / 补采区分】")
    empty, still, fixed = [], [], []
    for c in counts:
        if c["公布总数"] == 0 and c["最终条数"] == 0:
            empty.append(c["类型名称"])
        elif c["最终条数"] < c["公布总数"]:
            still.append(f"{c['类型名称']}({c['最终条数']}/{c['公布总数']})")
        else:
            fixed.append(c["类型名称"])
    gap = (first_total if first_total is not None else len(records))
    log(f"    首采总条数 {gap} → 补采后 {len(records)}，补回 {len(records) - gap} 条")
    log(f"    空表（公布 0 条，明细只有表头，属真无记录）：{sorted(set(empty))}")
    log(f"    补采后仍缺：{still or '无'}")
    log(f"    完整（最终条数 = 公布总数）：{sorted(set(fixed))}")
    log("    说明：空表是「本来就没有」，补采是「首采设了页数上限所以先少后补」，"
        "两者都写进同一张 type_counts，状态列可区分；补采不会凭空增加记录，"
        "补完仍缺才叫漏采。")

    log("\n【结论】" + ("三项对账全部通过 ✓" if ok_all else "存在不一致 ✗，见上"))
    log("=" * 80)
    return ok_all, per_type
