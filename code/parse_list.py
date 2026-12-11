# -*- coding: utf-8 -*-
"""列表页解析：从搜索结果卡片里抽取「企业名称 / 信用代码 / 法定代表人 / 登记机关」。

设计要点（对应任务书「关键代码截图」第 2 段）：
1. 用 CSS 选择器批量取卡片，再在卡片内部按字段名定位，避免整页正则误匹配；
2. 文本统一做 全角冒号/空格/换行 归一化，防止「统一社会信用代码：」后跟不可见字符；
3. 顺带解析出详情页 URL，供第二阶段按 code 精确入库，而不是按列表顺序对齐（防错位）。
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

_NORMALIZE = [
    (re.compile(r"[\u00a0\u3000\s]+"), " "),
    (re.compile(r"[:：]\s*"), "："),
]


def _clean(text: str) -> str:
    if not text:
        return ""
    text = text.replace("\n", " ").replace("\r", " ")
    for pattern, repl in _NORMALIZE:
        text = pattern.sub(repl, text)
    return text.strip(" ：")


def _pick(card, label: str) -> str:
    """在卡片内按「标签名」抓取相邻文本，标签不写死冒号全半角。"""
    for node in card.find_all(["p", "span", "li", "div"]):
        txt = _clean(node.get_text(" "))
        if txt.startswith(label):
            return _clean(txt.split("：", 1)[-1])
    return ""


def parse_list(html: str, base_url: str = "https://www.gsxt.gov.cn/") -> list[dict]:
    """解析一页搜索结果，返回记录列表。"""
    soup = BeautifulSoup(html, "lxml")
    rows = []
    for card in soup.select("div.search-item, div.search_list_item, li.result-item"):
        a = card.select_one("h1 a, a.ent-name, a[title]")
        name = _clean(a.get("title") or a.get_text()) if a else ""
        if not name:
            continue
        href = urljoin(base_url, a.get("href", "")) if a else ""
        rows.append({
            "企业名称": name,
            "统一社会信用代码": _pick(card, "统一社会信用代码").upper(),
            "法定代表人": _pick(card, "法定代表人"),
            "成立日期": _pick(card, "成立日期"),
            "登记机关": _pick(card, "登记机关"),
            "详情链接": href,
        })
    return rows


def parse_total_page(html: str) -> int:
    """从分页控件读取总页数，用于翻页控制（默认 1 页）。"""
    soup = BeautifulSoup(html, "lxml")
    nums = [int(n) for n in re.findall(r"共\s*(\d+)\s*页", _clean(soup.get_text(" ")))]
    link_nums = [int(t.get_text(strip=True)) for t in soup.select("a.page_num")
                 if t.get_text(strip=True).isdigit()]
    return max(nums + link_nums + [1])


if __name__ == "__main__":
    from pathlib import Path
    html = Path("fixtures/list/page_1.html").read_text("utf-8")
    data = parse_list(html)
    print(f"解析到 {len(data)} 条列表记录，总页数 {parse_total_page(html)}")
    for r in data[:3]:
        print(r)
