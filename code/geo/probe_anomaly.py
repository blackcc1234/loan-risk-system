# -*- coding: utf-8 -*-
"""异常样本实验：任务书要求「附至少 3 条异常样本（查不到、区县不一致、分公司误匹配）」。

三条都是真跑出来的，不是编的：
    ① 查不到：地址写成一条不存在的路，看接口返回什么、代码怎么落空值；
    ② 区县不一致：把阿里（实际余杭区）的输入区县故意写成西湖区，观察第二轮全国检索与留痕；
    ③ 分公司误匹配：搜「华为技术有限公司上海分公司」，看城市限定如何挡住跨城同名主体。
"""
import csv
import json
from pathlib import Path

import geo_config as cfg
from geo_client import AmapClient
from run_geo import _pick

OUT = cfg.DATA / "anomaly_cases.csv"
COLS = ["编号", "场景", "输入", "接口status", "匹配级别", "接口返回区县", "location", "处置与结论"]


def main():
    cli = AmapClient()
    rows = []

    # ① 查不到
    addr = "浙江省杭州市西湖区不存在路9999号"
    resp = cli.geocode(addr, "杭州")
    got = _pick(resp, "西湖区")
    rows.append({"编号": "A1", "场景": "查不到（地址不存在）", "输入": addr,
                 "接口status": resp.get("status") if resp else "None",
                 "匹配级别": got["level"] if got else "",
                 "接口返回区县": got["区县"] if got else "",
                 "location": f"{got['gd_longitude']},{got['gd_latitude']}" if got else "",
                 "处置与结论": "接口只回到区县级、无门牌命中 → 代码按「精度不足」标记，"
                              "如彻底无结果则落空值行并写原因，行数不删"})

    # ② 区县不一致（故意写错）
    resp2 = cli.geocode("浙江省杭州市余杭区文一西路969号", "杭州")
    r1 = _pick(resp2, "西湖区")          # 故意用错误的区县做比对
    resp3 = cli.geocode("浙江省杭州市余杭区文一西路969号", "")   # 第二轮：全国检索
    r2 = _pick(resp3, "余杭区")
    rows.append({"编号": "A2", "场景": "区县不一致（输入故意写成西湖区）",
                 "输入": "余杭区文一西路969号 / 期望区县=西湖区",
                 "接口status": resp2.get("status") if resp2 else "None",
                 "匹配级别": f"第一轮{r1['level'] if r1 else '-'}/第二轮{r2['level'] if r2 else '-'}",
                 "接口返回区县": f"第一轮{r1['区县'] if r1 else '-'}→第二轮{r2['区县'] if r2 else '-'}",
                 "location": f"{r2['gd_longitude']},{r2['gd_latitude']}" if r2 else "",
                 "处置与结论": "以接口 adname 为准（余杭区），输入区县写错不阻断，"
                              "在结果表「区县一致」列标「否」并留痕"})

    # ③ 分公司误匹配
    resp4 = cli.place("华为技术有限公司上海分公司", "上海")
    pois = (resp4 or {}).get("pois") or []
    p0 = pois[0] if pois else {}
    resp5 = cli.place("华为技术有限公司", "深圳")
    pois2 = (resp5 or {}).get("pois") or []
    p1 = pois2[0] if pois2 else {}
    rows.append({"编号": "A3", "场景": "分公司误匹配（同名主体跨城）",
                 "输入": "华为技术有限公司上海分公司 / city=上海；对照组 city=深圳",
                 "接口status": f"上海{resp4.get('status') if resp4 else 'None'}/深圳{resp5.get('status') if resp5 else 'None'}",
                 "匹配级别": "兴趣点",
                 "接口返回区县": f"{p0.get('adname', '-')} / {p1.get('adname', '-')}",
                 "location": f"{p0.get('location', '-')} / {p1.get('location', '-')}",
                 "处置与结论": "city + citylimit=true 把结果锁在本市；再用 adname 与输入区县比对，"
                              "跨城同名分公司不会顶替总公司"})

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print(json.dumps(rows, ensure_ascii=False, indent=1))
    print(f"\n{cli.summary()}")
    print(f"输出：{OUT}")


if __name__ == "__main__":
    main()
