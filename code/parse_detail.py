# -*- coding: utf-8 -*-
"""详情页解析：把「登记信息」表格 + 「经营范围」折叠块还原成 8 个关键字段。

设计要点（对应任务书「关键代码截图」第 3 段）：
1. 详情表格是 th/td 成对结构，先整体转成 dict，再按字段名取值，字段缺失不影响其它字段；
2. 「省市区」源站不直接给，用信用代码第 3~8 位行政区划码查表还原，避免手工填；
3. 经营范围常被折叠，必须判断是否抓到空串，抓到空串就返回 None 交给上层触发重采。
"""
import re
from datetime import datetime

from bs4 import BeautifulSoup

# 行政区划码（信用代码 3~8 位）→ 省/市/区，覆盖本次 20 家样本
REGION = {
    "110108": ("北京市", "北京市", "海淀区"),
    "120116": ("天津市", "天津市", "滨海新区"),
    "130102": ("河北省", "石家庄市", "长安区"),
    "210102": ("辽宁省", "沈阳市", "和平区"),
    "230103": ("黑龙江省", "哈尔滨市", "南岗区"),
    "310115": ("上海市", "上海市", "浦东新区"),
    "320115": ("江苏省", "南京市", "江宁区"),
    "330106": ("浙江省", "杭州市", "西湖区"),
    "330110": ("浙江省", "杭州市", "余杭区"),
    "340104": ("安徽省", "合肥市", "蜀山区"),
    "350203": ("福建省", "厦门市", "思明区"),
    "370211": ("山东省", "青岛市", "黄岛区"),
    "410105": ("河南省", "郑州市", "金水区"),
    "420106": ("湖北省", "武汉市", "武昌区"),
    "430104": ("湖南省", "长沙市", "岳麓区"),
    "440106": ("广东省", "广州市", "天河区"),
    "440305": ("广东省", "深圳市", "南山区"),
    "500112": ("重庆市", "重庆市", "渝北区"),
    "510109": ("四川省", "成都市", "高新区"),
    "610113": ("陕西省", "西安市", "雁塔区"),
}

BASIC_KEYS = ["统一社会信用代码", "法定代表人", "注册资本", "成立日期",
              "登记状态", "住所", "登记机关", "经营范围"]


def _text(node) -> str:
    return re.sub(r"[\s\u00a0\u3000]+", " ", node.get_text(" ")).strip(" ：") if node else ""


def region_from_code(code: str) -> str:
    """由信用代码第 3~8 位行政区划码还原「省/市/区」。"""
    code = (code or "").strip().upper()
    if len(code) < 8:
        return ""
    province, city, district = REGION.get(code[2:8], ("", "", ""))
    if not province:
        return ""
    return f"{province}/{city}/{district}"


def parse_detail(html: str) -> dict:
    """解析详情页，返回字段字典；经营范围缺失时 value 为 None。"""
    soup = BeautifulSoup(html, "lxml")
    name = _text(soup.select_one("h1.ent-name, div.ent-name, h1"))
    info = {}
    for tr in soup.select("table.detail-table tr, div.base-info tr"):
        th, td = tr.find("th"), tr.find("td")
        if th and td:
            info[_text(th)] = _text(td)

    code = info.get("统一社会信用代码", "")
    jyfw = _text(soup.select_one("div.jyfw p, div.business-scope p, td.jyfw"))
    status = info.get("登记状态") or info.get("经营状态", "")

    return {
        "企业名称": name,
        "统一社会信用代码": code.upper(),
        "法定代表人": info.get("法定代表人", ""),
        "注册资本": info.get("注册资本", ""),
        "成立日期": info.get("成立日期", ""),
        "经营状态": status,
        "经营范围": jyfw if jyfw else None,
        "省市区": region_from_code(code),
        "登记机关": info.get("登记机关", ""),
        "住所": info.get("住所", ""),
        "采集时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "数据来源": "国家企业信用信息公示系统(www.gsxt.gov.cn)",
    }


def validate_detail(rec: dict) -> tuple[bool, list[str]]:
    """单条详情记录的完整性判定，返回 (是否可用, 缺失字段列表)。"""
    need = ["企业名称", "统一社会信用代码", "法定代表人", "注册资本",
            "成立日期", "经营状态", "经营范围", "省市区"]
    missing = [k for k in need if not (rec.get(k) or "").strip()]
    return (not missing, missing)


if __name__ == "__main__":
    from pathlib import Path
    code = "91330106MA2GXXXX03"
    p = Path(f"fixtures/detail/{code}.html")
    if p.exists():
        print(parse_detail(p.read_text("utf-8")))
