# -*- coding: utf-8 -*-
"""2.2 信用中国解析层：列表 → 详情信用档案（行政许可/处罚/失信/红黑名单/信用等级）。"""
import re
from datetime import datetime

from bs4 import BeautifulSoup


def _t(node) -> str:
    return re.sub(r"[\s\u00a0\u3000]+", " ", node.get_text(" ")).strip(" ：") if node else ""


def _count(head_text: str) -> int:
    """标题形如「行政许可（3）」，从括号里取条数。"""
    m = re.search(r"[（(]\s*(\d+)\s*[)）]", head_text or "")
    return int(m.group(1)) if m else 0


def parse_credit_list(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for li in soup.select("li.result-item"):
        a = li.select_one("a")
        if not a:
            continue
        out.append({"企业名称": _t(a),
                    "统一社会信用代码": _t(li.select_one("span.code")),
                    "详情链接": a.get("href", "")})
    return out


def parse_credit_detail(html: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    base = {}
    for tr in soup.select("table.base-table tr"):
        th, td = tr.find("th"), tr.find("td")
        if th and td:
            base[_t(th)] = _t(td)

    panels = {}
    for p in soup.select("div.tab-panel"):
        head = p.find("h3")
        key = _t(head).split("（")[0]
        panels[key] = {
            "count": _count(_t(head)),
            "items": [_t(li) for li in p.select("li") if "暂无数据" not in _t(li)],
        }

    grade = _t(soup.select_one("div.credit-grade em.value"))
    return {
        "企业名称": _t(soup.select_one("h2.ent-title")),
        "统一社会信用代码": base.get("统一社会信用代码", "").upper(),
        "法定代表人": base.get("法定代表人", ""),
        "登记机关": base.get("登记机关", ""),
        "信用等级": grade,
        "行政许可数量": panels.get("行政许可", {}).get("count", 0),
        "行政处罚数量": panels.get("行政处罚", {}).get("count", 0),
        "失信被执行人数量": panels.get("失信被执行人", {}).get("count", 0),
        "红名单": "在册" if panels.get("红名单", {}).get("count") else "不在册",
        "黑名单": "在册" if panels.get("黑名单", {}).get("count") else "不在册",
        "信用承诺": base.get("信用承诺", ""),
        "许可文号": "、".join(panels.get("行政许可", {}).get("items", [])),
        "处罚文号": "；".join(panels.get("行政处罚", {}).get("items", [])) or "—",
        "采集时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "数据来源": "信用中国(www.creditchina.gov.cn)",
    }
