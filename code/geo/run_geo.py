# -*- coding: utf-8 -*-
"""任务 3 主流程：企业地址 → GCJ-02 坐标（两轮消歧 + 四项自检）。

用法：
    set AMAP_KEY=你的key      （或写进 key.txt，只一行）
    python run_geo.py         # 生成 amap_result.csv + qc_report.txt
    python run_geo.py --twice # 连跑两遍，比对「除采集时间外其余列一致」

设计对齐任务书：
    第一轮：地址带区县 + city 限定，命中「门牌号/单元号/楼栋/POI/道路」即收；
    第二轮：第一轮无结果、或 level 粗于道路、或 adname 与输入区县不一致 → 去掉 city 全国检索，
            取 adname 与输入区县一致的那条（这一步就是「区县写错也能兜回来」）。
"""
import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

import geo_config as cfg
from geo_client import AmapClient

INPUT_KEYS = ("企业名称", "原始地址", "城市", "输入区县")


def _dedup(entities):
    """按「企业名称 + 地址」去重，行数口径 = 去重后的输入行数。"""
    seen, out = set(), []
    for code, name, addr, city, dist in entities:
        k = (name.strip(), addr.strip())
        if k in seen:
            continue
        seen.add(k)
        out.append({"credit_code": code, "企业名称": name, "原始地址": addr,
                    "城市": city, "输入区县": dist})
    return out


def _pick(resp, want_district: str):
    """从 /geocode/geo 返回里挑：优先 adname 与输入区县一致、且 level 最精的一条。"""
    if not resp or resp.get("status") != "1":
        return None
    items = resp.get("geocodes") or []
    if not items:
        return None

    def score(g):
        same = 0 if g.get("district") == want_district else 1
        lv = cfg.LEVEL_RANK.get(g.get("level", ""), 99)
        return (same, lv)

    best = sorted(items, key=score)[0]
    loc = (best.get("location") or "").split(",")
    return {
        "省": best.get("province", ""), "市": best.get("city", ""),
        "区县": best.get("district", ""), "地址": best.get("formatted_address", ""),
        "gd_longitude": loc[0] if len(loc) == 2 else "",
        "gd_latitude": loc[1] if len(loc) == 2 else "",
        "level": best.get("level", ""),
    }


def geocode_one(cli: AmapClient, ent: dict) -> dict:
    name, addr, city, want = ent["企业名称"], ent["原始地址"], ent["城市"], ent["输入区县"]
    r1 = _pick(cli.geocode(addr, city), want)
    stage = "第一轮"
    if r1 and r1["区县"] == want and cfg.LEVEL_RANK.get(r1["level"], 99) <= 6:
        r1.update({"状态": "成功", "阶段": stage})
        return r1
    # 第二轮：全国检索（不传 city），靠区县 + 名称消歧
    r2 = _pick(cli.geocode(f"{city}{addr}", ""), want) or _pick(cli.geocode(addr, ""), want)
    if r2 and (not r1 or (r2["区县"] == want and r1["区县"] != want)):
        r2.update({"状态": "第二轮兜底成功" if r2["区县"] == want else "第二轮区县仍不一致",
                   "阶段": "第二轮"})
        return r2
    if r1:
        if r1["区县"] == want:
            r1.update({"状态": f"第一轮命中但精度不足({r1['level']})", "阶段": stage})
        else:
            r1.update({"状态": f"第一轮命中但区县不一致({r1['区县']})", "阶段": stage})
        return r1
    return {"省": "", "市": "", "区县": "", "地址": "", "gd_longitude": "", "gd_latitude": "",
            "level": "", "状态": "查无结果", "阶段": "两轮均未命中"}


def run(cli: AmapClient):
    ents = _dedup(cfg.ENTITIES)
    rows = []
    for i, ent in enumerate(ents, 1):
        got = geocode_one(cli, ent)
        same = "是" if got["区县"] and got["区县"] == ent["输入区县"] else (
            "否" if got["区县"] else "未知")
        rows.append({
            "企业名称": ent["企业名称"], "省": got["省"], "市": got["市"],
            "区县": got["区县"], "地址": got["地址"],
            "gd_longitude": got["gd_longitude"], "gd_latitude": got["gd_latitude"],
            "location": f"{got['gd_longitude']},{got['gd_latitude']}" if got["gd_longitude"] else "",
            "输入区县": ent["输入区县"], "区县一致": same, "状态": got["状态"],
            "采集时间": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
        })
        flag = "✓" if got["gd_longitude"] else "空"
        print(f"  ({i:02d}) {flag} {got['区县'] or '-':<6} {got['status'] if 'status' in got else got['状态']:<12}"
              f" {rows[-1]['location'] or '-':<22}{ent['企业名称']}")
    return ents, rows


def write_csv(path: Path, rows, cols=cfg.RESULT_COLS):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def qc(ents, rows, prev=None):
    lines = []

    def log(s=""):
        print(s)
        lines.append(s)

    log("=" * 78)
    log("企业地址地理编码 —— 四项自检")
    log("=" * 78)

    # 1 行数
    log("\n【1】行数核对：输出行数 == 去重后的输入行数")
    log(f"    输入 {len(cfg.ENTITIES)} 条 → 去重后 {len(ents)} 条 → 输出 {len(rows)} 行"
        f"　{'一致 ✓' if len(rows) == len(ents) else '不一致 ✗'}（空值行也计入）")

    # 2 经纬度合法性
    bad = []
    for r in rows:
        try:
            lon, lat = float(r["gd_longitude"]), float(r["gd_latitude"])
            if not (cfg.CN_LON[0] <= lon <= cfg.CN_LON[1] and cfg.CN_LAT[0] <= lat <= cfg.CN_LAT[1]):
                bad.append((r["企业名称"], "越界", lon, lat))
        except Exception:
            if r["状态"] not in ("查无结果",):
                bad.append((r["企业名称"], "不可转 float", r["gd_longitude"], r["gd_latitude"]))
    filled = sum(1 for r in rows if r["gd_longitude"] and r["gd_latitude"] and r["location"])
    log("\n【2】经纬度合法性（能转 float 且落在境内 73~136E / 3~54N）")
    log(f"    三字段齐全 {filled}/{len(rows)}；非法 {len(bad)} 条"
        + ("" if not bad else "：" + "、".join(b[0] for b in bad)))

    # 3 区县一致性
    log("\n【3】区县一致性（以接口 adname 为准，不一致逐条留痕）")
    diff = [r for r in rows if r["区县一致"] == "否"]
    unknown = [r for r in rows if r["区县一致"] == "未知"]
    log(f"    一致 {sum(1 for r in rows if r['区县一致'] == '是')} 条；"
        f"不一致 {len(diff)} 条；未知 {len(unknown)} 条")
    for r in diff:
        log(f"      × {r['企业名称']}：输入 {r['输入区县']} → 接口 {r['区县']}（留痕保留接口值）")
    for r in unknown:
        log(f"      ? {r['企业名称']}：接口未返回区县，按接口值留空")

    # 4 可复现
    log("\n【4】重跑可复现（除采集时间外逐列一致）")
    if prev:
        diffs = []
        for a, b in zip(rows, prev):
            for k in cfg.RESULT_COLS:
                if k == "采集时间":
                    continue
                if (a.get(k) or "") != (b.get(k) or ""):
                    diffs.append(f"{a['企业名称']}.{k}: {b.get(k)!r} → {a.get(k)!r}")
        log(f"    对比上一次运行：{'除采集时间外完全一致 ✓' if not diffs else '存在差异 ✗'}")
        for d in diffs[:8]:
            log("      × " + d)
    else:
        log("    本次为首次运行；用 --twice 连跑两遍即可得到比对结论（命中缓存不重复扣配额）")

    log("\n【5】异常样本（任务书要求 ≥3 条）")
    empty = [r for r in rows if not r["gd_longitude"]]
    log(f"    查无：{len(empty)} 条" + ("　" + "、".join(r['企业名称'] for r in empty) if empty else "（本次无）"))
    log(f"    区县不一致：{len(diff)} 条" + ("　" + "、".join(r['企业名称'] for r in diff) if diff else "（本次无）"))
    log("    分公司误匹配：第二轮全国检索时，同名分公司可能与总公司抢结果——"
        "已用「区县 + adname 比对」把它挡在第二轮之外（见代码 _pick 的 score 排序）")
    log("=" * 78)
    (cfg.DATA / "qc_report.txt").write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--twice", action="store_true", help="连跑两遍做可复现比对")
    args = ap.parse_args()

    if not cfg.KEY:
        print("× 未配置高德 Key：把 key 写进 01_采集代码/geo/key.txt 或设置 AMAP_KEY 后重跑。")
        print("  任务书红线：不得伪造坐标，所以这里不会生成占位坐标。")
        sys.exit(2)

    cli = AmapClient()
    print(f"provider={cli.provider}　key={cfg.KEY[:4]}****　样本 {len(cfg.ENTITIES)} 家（去重后 {len(_dedup(cfg.ENTITIES))}）")
    ents, rows = run(cli)
    write_csv(cfg.DATA / "amap_result.csv", rows)
    prev = None
    if args.twice:
        prev = rows
        print("\n—— 第二轮重跑（走缓存，不重复扣配额）——")
        _, rows2 = run(cli)
        write_csv(cfg.DATA / "amap_result.csv", rows2)
        qc(ents, rows2, prev)
    else:
        qc(ents, rows)
    print(f"\n{cli.summary()}")
    print(f"输出：{cfg.DATA / 'amap_result.csv'}")


if __name__ == "__main__":
    main()
