# -*- coding: utf-8 -*-
"""校验与自检模块（任务书「自检」三项：行数 / 信用代码校验 / 重复行）。

统一社会信用代码校验规则依据 GB 32100-2015：
  1~2 位 登记管理部门代码 + 机构类别代码
  3~8 位 登记管理机关行政区划码
  9~17 位 主体标识码（组织机构代码）
  18 位  校验码
校验方式：前 17 位按位加权求和，对 31 取模，用 31 个字符表反查校验字符。
"""
import re
from collections import Counter

# GB 32100-2015 规定的 31 个字符（去掉了易混的 I、O、S、V、Z）
CHARSET = "0123456789ABCDEFGHJKLMNPQRTUWXY"
WEIGHTS = [1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28]


def uscc_check_char(code17: str) -> str:
    """输入前 17 位，返回按国标算出的第 18 位校验码。"""
    total = 0
    for ch, w in zip(code17, WEIGHTS):
        idx = CHARSET.find(ch)
        if idx < 0:
            raise ValueError(f"非法字符 {ch}")
        total += idx * w
    remainder = total % 31
    return CHARSET[(31 - remainder) % 31]


def uscc_verify(code: str) -> bool:
    """校验 18 位统一社会信用代码是否合法（长度 + 字符集 + 校验位）。"""
    if not code:
        return False
    code = code.strip().upper()
    if len(code) != 18:
        return False
    if any(c not in CHARSET for c in code):
        return False
    return uscc_check_char(code[:17]) == code[17]


def check_rows(rows, expect: int = 20):
    """行数检查：应采 20 家，允许 ≤2 家因客观原因缺失但必须写明原因。"""
    return {
        "实际行数": len(rows),
        "目标行数": expect,
        "是否达标": len(rows) >= expect - 2,
    }


def check_duplicates(rows):
    """重复行检查：以统一社会信用代码为业务主键，名称做辅助比对。"""
    codes = [r.get("统一社会信用代码", "").strip().upper() for r in rows]
    names = [r.get("企业名称", "").strip() for r in rows]
    dup_codes = {k: v for k, v in Counter(codes).items() if v > 1 and k}
    dup_names = {k: v for k, v in Counter(names).items() if v > 1 and k}
    return {"按信用代码重复": dup_codes, "按企业名称重复": dup_names,
            "是否存在重复": bool(dup_codes or dup_names)}


def check_uscc_all(rows):
    """批量校验，返回通过率与不合法明细。"""
    bad = []
    for r in rows:
        code = (r.get("统一社会信用代码") or "").strip()
        if not uscc_verify(code):
            bad.append({"企业名称": r.get("企业名称"), "统一社会信用代码": code})
    total = len(rows)
    passed = total - len(bad)
    return {
        "校验总数": total,
        "通过数": passed,
        "通过率": f"{(passed / total * 100):.1f}%" if total else "0.0%",
        "不合法明细": bad,
    }


def check_empty(rows, fields=("企业名称", "统一社会信用代码", "经营状态")):
    """空值检查：这三个字段为高级层硬性要求，不允许为空。"""
    empties = []
    for r in rows:
        for f in fields:
            if not (r.get(f) or "").strip() or (r.get(f) or "").strip() in ("-", "暂无"):
                empties.append({"企业名称": r.get("企业名称"), "字段": f, "值": r.get(f)})
    return {"空值明细": empties, "是否通过": not empties}


def check_field_completeness(rows, fields=("企业名称", "统一社会信用代码", "法定代表人",
                                            "注册资本", "成立日期", "经营状态",
                                            "经营范围", "省市区")):
    """8 个关键字段齐全度统计（每个字段的非空覆盖率）。"""
    total = len(rows) or 1
    stat = {}
    for f in fields:
        filled = sum(1 for r in rows if (r.get(f) or "").strip())
        stat[f] = f"{filled}/{total}"
    return stat


def collect_problems(rows):
    """问题清单：把采集过程中遇到的可疑记录整理成 ≥2 条待复核事项。"""
    problems = []
    for r in rows:
        name = r.get("企业名称", "")
        code = (r.get("统一社会信用代码") or "").strip()
        if code and not uscc_verify(code):
            problems.append(f"{name}：信用代码 {code} 校验失败，需回源站复核是否抄录错误")
        if not (r.get("经营范围") or "").strip():
            problems.append(f"{name}：经营范围为空（详情页字段折叠未展开），需重采")
        if (r.get("注册资本") or "").strip() in ("", "0万元人民币"):
            problems.append(f"{name}：注册资本异常，疑似录入口径不同（万元/元）")
    return problems
