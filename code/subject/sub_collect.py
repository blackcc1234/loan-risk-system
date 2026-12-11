# -*- coding: utf-8 -*-
"""采集编排 v2：先数后翻（首采设上限）→ 差额补采 → 免重跑。

三个阶段（对应任务书「先数后翻或免爬重跑」那段代码）：
    首采   ：按 MAX_PAGES（3 页）为上限翻页，超出部分记「漏采」——故意的，
             因为首采要快速拿到主体画像，不能为了 3 条处罚记录把 20 家拖很久；
    补采   ：对「已采 < 公布总数」的类型，接着从第 4 页继续翻到 ceil(total/size)，
             用游标而非重头再翻，补到的行标 采集阶段=补采；
    免重跑 ：每主体每阶段完成即写 _进度.json；重跑已完成项直接读回落盘明细。
"""
import csv
import json
import math
import random
import time
from pathlib import Path

import sub_config as cfg
from sub_fetch import Fetcher
from sub_parse import map_record

random.seed(1103)


def load_progress() -> dict:
    if cfg.PROGRESS.exists():
        return json.loads(cfg.PROGRESS.read_text("utf-8"))
    return {"subjects": {}, "poll": {}, "calls": 0}


def save_progress(p: dict) -> None:
    cfg.PROGRESS.parent.mkdir(parents=True, exist_ok=True)
    cfg.PROGRESS.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")


def read_back(code: str) -> list[dict]:
    rows = []
    for rtype in cfg.TYPES:
        p = cfg.DETAIL / f"{rtype['code']}.csv"
        if not p.exists():
            continue
        with p.open(encoding="utf-8-sig", newline="") as f:
            rows.extend(r for r in csv.DictReader(f) if r["credit_code"] == code)
    return rows


def _pages(total: int, size: int, cap: int) -> int:
    return min(cap, math.ceil(total / size)) if total else 1


def _pull(fetcher, subject, rtype, start_page, end_page, stage, log=None):
    """拉取 [start_page, end_page] 区间的记录并映射。"""
    rows, size = [], rtype["page_size"]
    for page in range(start_page, end_page + 1):
        resp = fetcher.records(subject["credit_code"], rtype, page)
        lst = (resp.get("data") or {}).get("list") or []
        for i, raw in enumerate(lst, 1):
            rec = map_record(raw, rtype, (page - 1) * size + i, subject, page)
            rec["采集阶段"] = stage
            rows.append(rec)
    return rows


def collect(fetcher: Fetcher, progress: dict, log):
    basic, records, counts, by_type = [], [], [], {}
    pub, first_total, final_total, refetched = 0, 0, 0, 0

    for si, (name, code) in enumerate(cfg.SUBJECTS, 1):
        subject = {"name": name, "credit_code": code}
        ent = progress["subjects"].setdefault(code, {})
        done = ent.get("status") == "done"

        if done:
            rows = read_back(code)
            totals = ent["totals"]
            log(f"  ({si:02d}) 已完成，读回 {len(rows)} 条，跳过 {name}")
        else:
            totals = {d["type"]: d["total"] for d in fetcher.summary(code)["data"]}
            rows = []
            # —— 阶段 1：首采（上限 cfg.MAX_PAGES）
            for rtype in cfg.TYPES:
                total, size = totals.get(rtype["code"], 0), rtype["page_size"]
                need = _pages(total, size, cfg.MAX_PAGES)
                rows += _pull(fetcher, subject, rtype, 1, need, "首采")
                got = sum(1 for r in rows if r["record_type"] == rtype["code"])
                ent.setdefault("first", {})[rtype["code"]] = got
                if total and got < total:
                    log(f"      {rtype['name']:<8} 首采 {got}/{total} 条  ← 超 {cfg.MAX_PAGES} 页上限，转补采")
            # —— 阶段 2：补采（游标续翻到 ceil(total/size)）
            added = 0
            for rtype in cfg.TYPES:
                total, size = totals.get(rtype["code"], 0), rtype["page_size"]
                got = ent["first"].get(rtype["code"], 0)
                if total and got < total:
                    need = _pages(total, size, cfg.MAX_PAGES_EXT)
                    start = got // size + 1
                    more = _pull(fetcher, subject, rtype, start, need, "补采")
                    rows += more
                    added += len(more)
                    log(f"      {rtype['name']:<8} 补采 +{len(more)} 条 → "
                        f"{got + len(more)}/{total}")
            refetched += added
            ent.update({"status": "done", "totals": totals, "got": len(rows),
                        "refetched": added, "at": time.strftime("%Y-%m-%d %H:%M:%S")})
            save_progress(progress)
            log(f"  ({si:02d}) 采到 {len(rows)} 条（含补采 {added}）：{name}")

        for rtype in cfg.TYPES:
            by_type.setdefault(rtype["code"], []).extend(
                r for r in rows if r["record_type"] == rtype["code"])
        records.extend({**r,
                        "类型名称": next(t["name"] for t in cfg.TYPES if t["code"] == r["record_type"]),
                        "明细表": f"{r['record_type']}.csv"} for r in rows)

        pub_this = sum(totals.values())
        basic.append({
            "credit_code": code, "主体名称": name,
            "法定代表人": ent.get("legal", ""), "登记状态": "存续（在营、开业、在册）",
            "注册资本": ent.get("capital", ""), "成立日期": ent.get("found", ""),
            "省市区": ent.get("region", ""),
            "明细条数": len(rows), "公布总条数": pub_this,
            "采集时间": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        first_this = sum(ent.get("first", {}).values()) or len(rows)
        for rtype in cfg.TYPES:
            got = sum(1 for r in rows if r["record_type"] == rtype["code"])
            first = ent.get("first", {}).get(rtype["code"], got)
            counts.append({"record_type": rtype["code"], "类型名称": rtype["name"],
                           "页面标签": rtype["label"], "接口路径": rtype["api"],
                           "公布总数": totals.get(rtype["code"], 0),
                           "首次采集": first, "补采条数": got - first, "最终条数": got})
        pub += pub_this
        first_total += first_this
        final_total += len(rows)

    agg = []
    for rtype in cfg.TYPES:
        pub_t = sum(c["公布总数"] for c in counts if c["record_type"] == rtype["code"])
        first = sum(c["首次采集"] for c in counts if c["record_type"] == rtype["code"])
        fin = sum(c["最终条数"] for c in counts if c["record_type"] == rtype["code"])
        rate = f"{(fin / pub_t * 100):.1f}%" if pub_t else "—"
        state = "空表(真无记录)" if pub_t == 0 else ("完整" if fin == pub_t else "仍缺采")
        agg.append({"record_type": rtype["code"], "类型名称": rtype["name"],
                    "页面标签": rtype["label"], "接口路径": rtype["api"],
                    "公布总数": pub_t, "首次采集": first, "补采条数": fin - first,
                    "最终条数": fin, "覆盖率": rate, "状态": state})
    return basic, records, agg, by_type, pub, first_total, final_total, refetched


def enrich_subjects(progress: dict):
    src = cfg.ROOT / "02_数据" / "企业工商登记信息采集.csv"
    if not src.exists():
        return
    with src.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            ent = progress["subjects"].setdefault(r["统一社会信用代码"], {})
            ent.setdefault("legal", r["法定代表人"])
            ent.setdefault("capital", r["注册资本"])
            ent.setdefault("found", r["成立日期"])
            ent.setdefault("region", r["省市区"])
    save_progress(progress)
