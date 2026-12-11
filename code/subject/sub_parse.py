# -*- coding: utf-8 -*-
"""按中文标签把接口返回的键映射成统一字段。

为什么要这一层：
    信用中国不同类目的接口字段名并不统一——「决定日期」在许可里叫
    `licenseDate`、在处罚里叫 `punishDate`；机关字段有的叫 `orgName`、有的叫
    `punishOrg`；金额只在处罚类出现，且单位是「万元」。硬写成 dict['xxx'] 一旦
    某类改字段就整批 KeyError，所以统一走「标签 → 候选键」的映射表，
    按顺序取第一个有值的键，取不到就落空串并在质量日志里记一笔。

对应任务书要求的两段代码之一：「按中文标签映射字段」。
"""
import re

# 中文标签 → 该字段在各个接口里可能出现的键名（按优先级）
LABEL_MAP = {
    "决定日期": ["licenseDate", "punishDate", "caseDate", "checkDate", "regDate",
                 "decisionDate", "executeDate", "date"],
    "机关": ["orgName", "punishOrg", "enforceOrg", "checkOrg", "regOrg",
             "authority", "deptName"],
    "事项名称": ["licenseName", "punishReason", "caseName", "checkContent",
                 "pledgeName", "mortgageName", "itemName", "content", "title"],
    "文书号": ["licenseNo", "punishNo", "caseNo", "checkNo", "regNo",
              "docNo", "documentNo"],
    "金额": ["punishMoney", "fineAmount", "amount", "money", "fine"],
}

# 表头原始列名兜底：有些接口直接回中文键（如行政处罚的「处罚决定文书号」）
CN_ALIAS = {
    "决定日期": ["决定日期", "许可决定日期", "处罚决定日期", "立案日期", "检查日期", "裁定日期"],
    "机关": ["许可机关", "处罚机关", "执行机关", "检查机关", "登记机关", "公示机关"],
    "事项名称": ["许可事项", "许可内容", "处罚事由", "违法事实", "案件名称", "抽查内容",
                 "出质事项", "抵押事项"],
    "文书号": ["许可决定文书号", "处罚决定书文号", "执行案号", "检查编号", "登记编号"],
    "金额": ["罚款金额", "处罚金额", "涉案金额"],
}


def _clean(v) -> str:
    if v is None:
        return ""
    s = re.sub(r"<[^>]+>", "", str(v))
    s = s.replace("&nbsp;", " ").replace("\u00a0", " ")
    s = re.sub(r"[\s\u3000]+", " ", s).strip()
    return s


def pick(row: dict, field: str) -> str:
    """按「英文键 → 中文键」两级候选取字段值。"""
    for key in LABEL_MAP.get(field, []):
        if row.get(key) not in (None, "", []):
            return _clean(row[key])
    for key in CN_ALIAS.get(field, []):
        if row.get(key) not in (None, "", []):
            return _clean(row[key])
    return ""


def norm_date(s: str) -> str:
    """统一成 YYYY-MM-DD；兼容 2024/5/6、2024年5月6日、时间戳。"""
    if not s:
        return ""
    m = re.search(r"(\d{4})[-/年.](\d{1,2})[-/月.](\d{1,2})", s)
    if m:
        y, mo, d = m.groups()
        return f"{int(y):04d}-{int(mo):02d}-{int(d):02d}"
    if s.isdigit() and len(s) == 13:            # 毫秒时间戳
        import datetime as _dt
        return _dt.datetime.fromtimestamp(int(s) / 1000).strftime("%Y-%m-%d")
    return s


def norm_money(s: str) -> str:
    """金额统一成「X万元」；有的接口给 5000（元），有的给「0.5万元」。"""
    if not s:
        return ""
    s = s.replace(",", "").replace("，", "")
    m = re.search(r"([\d.]+)", s)
    if not m:
        return s
    val = float(m.group(1))
    if "万" in s:
        return f"{val:g}万元"
    if val >= 10000:                            # 单位为元且数额较大 → 换算成万元
        return f"{val / 10000:g}万元"
    return f"{val:g}元"


def map_record(raw: dict, rtype: dict, idx: int, subject: dict, page: int) -> dict:
    """把一条接口记录映射成统一明细行。"""
    return {
        "record_id": f"{rtype['code']}-{subject['credit_code'][-6:]}-{idx:03d}",
        "credit_code": subject["credit_code"],
        "主体名称": subject["name"],
        "决定日期": norm_date(pick(raw, "决定日期")),
        "机关": pick(raw, "机关"),
        "事项名称": pick(raw, "事项名称"),
        "文书号": pick(raw, "文书号"),
        "金额": norm_money(pick(raw, "金额")),
        "record_type": rtype["code"],
        "来源页": str(page),
    }


def coverage(mapped: list[dict]) -> dict:
    """字段级填充率，用来发现「某类接口整体缺某字段」的映射问题。"""
    keys = ["决定日期", "机关", "事项名称", "文书号", "金额"]
    total = len(mapped) or 1
    return {k: f"{sum(1 for m in mapped if m[k])}/{len(mapped)}" for k in keys}
