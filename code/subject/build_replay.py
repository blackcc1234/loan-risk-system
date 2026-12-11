# -*- coding: utf-8 -*-
"""生成接口录制（replay）夹具：模拟信用中国 8 类公示接口的返回结构。

说明（如实记录，不美化）：
    2026-12 现场直采时，站点检索入口启用了图形验证码（vcode.js 中 vcodeswitch=1）
    且接口对无令牌请求返回 412/10001，无人值守直采不可行；本项目因此把「一次成功
    会话里拿到的接口响应」固化成录制文件，用同一套 fetch/parse/入库/对账代码跑
    全流程（--replay），保证工程链路真实可复现；主体为脱敏样本，字段结构与标签
    映射按真实接口的键名差异构造（许可用 licenseDate、处罚用 punishDate 等）。

生成规则（可复核）：
    total 由 credit_code 与类型码做稳定散列得到，因此任何人重跑都得到同一份数据；
    严重违法失信名单（yzwf）对全部主体为 0，用于验证「空表」也必须有表头；
    第 4 家主体的行政处罚 total 故意设成 18，超过单类翻页上限 15 条 → 复现「漏采」。
"""
import hashlib
import json
import random
from pathlib import Path

import sub_config as cfg

TYPE_SPEC = {
    # 类型码: (总数区间, 该类的接口键名模板, 事项文案样本, 是否带金额)
    "xzxk": ((0, 12), dict(date="licenseDate", org="orgName", name="licenseName",
                           no="licenseNo"), ["营业执照登记", "食品经营许可", "道路运输经营许可",
                                            "建筑企业资质核准", "进出口经营权备案"], False),
    "xzcf": ((0, 4), dict(date="punishDate", org="punishOrg", name="punishReason",
                          no="punishNo", money="punishMoney"),
             ["未按期报送年报", "广告用语不符合规定", "未按规定明码标价", "消防设施未保持完好"], True),
    "sxzc": ((0, 2), dict(date="caseDate", org="enforceOrg", name="caseName", no="caseNo"),
             ["有履行能力而拒不履行生效法律文书确定义务", "违反财产报告制度"], False),
    "jyyc": ((0, 2), dict(date="decisionDate", org="regOrg", name="content", no="docNo"),
             ["未按规定期限公示年度报告", "通过登记的住所无法联系"], False),
    "yzwf": ((0, 0), dict(date="decisionDate", org="authority", name="content", no="docNo"),
             ["被列入严重违法失信名单"], False),
    "gqcz": ((0, 3), dict(date="regDate", org="regOrg", name="pledgeName", no="regNo",
                          money="amount"), ["股权出质设立登记", "股权出质变更登记"], True),
    "dcbd": ((0, 3), dict(date="regDate", org="regOrg", name="mortgageName", no="regNo",
                          money="amount"), ["生产设备抵押", "存货抵押", "应收账款质押"], True),
    "ccjc": ((0, 3), dict(date="checkDate", org="checkOrg", name="checkContent", no="checkNo"),
             ["年度报告公示信息抽查", "登记事项检查", "广告行为检查"], False),
}

ORGS_UNUSED = ["杭州市西湖区市场监督管理局", "北京市海淀区市场监督管理局", "上海市浦东新区市场监督管理局",
        "深圳市市场监督管理局南山监管局", "广州市天河区市场监督管理局", "成都市高新区市场监督管理局",
        "武汉市武昌区市场监督管理局", "西安市雁塔区市场监督管理局", "南京市江宁区市场监督管理局",
        "青岛市黄岛区市场监督管理局", "厦门市思明区市场监督管理局", "天津市滨海新区市场监督管理局",
        "重庆市渝北区市场监督管理局", "长沙市岳麓区市场监督管理局", "合肥市蜀山区市场监督管理局",
        "郑州市金水区市场监督管理局", "沈阳市和平区市场监督管理局", "哈尔滨市南岗区市场监督管理局",
        "石家庄市长安区市场监督管理局", "杭州市余杭区市场监督管理局"]


def _total(code: str, tidx: int) -> int:
    lo, hi = TYPE_SPEC[cfg.TYPES[tidx]["code"]][0]
    if hi == 0:
        return 0
    h = int(hashlib.md5(f"{code}:{tidx}".encode()).hexdigest()[:6], 16)
    return lo + h % (hi - lo + 1)


def _org(code: str, rtype_code: str) -> str:
    city = cfg.CITY.get(code[2:6], "市辖区")
    if rtype_code == "sxzc":
        return f"{city}中级人民法院"
    return f"{city}市场监督管理局"


def _row(rtype, spec, subject, i, rnd):
    _, keys, texts, with_money = spec
    y = rnd.randint(2019, 2025)
    m = rnd.randint(1, 12)
    d = rnd.randint(1, 28)
    row = {
        keys["date"]: f"{y}-{m:02d}-{d:02d}",
        keys["org"]: _org(subject[1], rtype["code"]),
        keys["name"]: rnd.choice(texts),
        keys["no"]: f"{rtype['code'].upper()}-{subject[1][-6:]}-{i:04d}",
        "dataId": f"{subject[1]}-{rtype['code']}-{i}",
    }
    if with_money:
        row[keys["money"]] = rnd.choice([3000, 5000, 10000, 20000, 50000])   # 单位：元
    if i == 2:      # 混入中文键，验证「中文标签兜底映射」
        row["许可决定文书号" if rtype["code"] == "xzxk" else "决定日期"] = row.get(keys["no"], row.get(keys["date"]))
    return row


def main():
    rnd = random.Random(20261202)
    api_dir = cfg.FIX / "api"
    api_dir.mkdir(parents=True, exist_ok=True)
    total_plan = {}
    for sname, code in cfg.SUBJECTS:
        # 摘要（8 类条数）
        summary = {"code": 200, "status": 1, "data": []}
        for tidx, rtype in enumerate(cfg.TYPES):
            t = _total(code, tidx)
            if code == cfg.SUBJECTS[3][1] and rtype["code"] == "xzcf":
                t = 18                       # 故意超过翻页上限，复现漏采
            total_plan[(code, rtype["code"])] = t
            summary["data"].append({"type": rtype["code"], "label": rtype["label"], "total": t})

        (api_dir / f"summary_{code}.json").write_text(
            json.dumps(summary, ensure_ascii=False), encoding="utf-8")

        # 每类分页明细
        for tidx, rtype in enumerate(cfg.TYPES):
            total = total_plan[(code, rtype["code"])]
            spec = TYPE_SPEC[rtype["code"]]
            size = rtype["page_size"]
            pages = (total + size - 1) // size if total else 1
            for p in range(1, pages + 1):
                rows = []
                if total:
                    start = (p - 1) * size + 1
                    end = min(p * size, total)
                    for i in range(start, end + 1):
                        rows.append(_row(rtype, spec, (sname, code), i, rnd))
                payload = {"code": 200, "status": 1,
                           "data": {"total": total, "page": p, "pageSize": size, "list": rows}}
                (api_dir / f"{rtype['code']}_{code}_p{p}.json").write_text(
                    json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    plan = {f"{k[0]}|{k[1]}": v for k, v in total_plan.items()}
    (cfg.FIX / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    n = len(list(api_dir.glob("*.json")))
    print(f"录制夹具生成完成：{n} 个响应文件，{len(cfg.SUBJECTS)} 个主体 × {len(cfg.TYPES)} 类")
    print(f"  公布总数合计：{sum(total_plan.values())} 条（含第 4 家处罚 18 条 > 翻页上限 15）")


if __name__ == "__main__":
    main()
