# -*- coding: utf-8 -*-
"""地址清洗：把营业执照上的住所整理成地理编码接口能吃的串。

为什么单独一层：
    高德对「看不懂的修饰」很敏感——括号备注、楼层、幢号、全角符号、多空格都会
    把匹配级别从「门牌号」拉到「道路」甚至「区县」。清洗的目标不是把地址改短，
    而是保留可定位部分、去掉不可定位部分，并显式记录「我改了什么」，方便回查。
"""
import re

# 不影响定位的修饰：楼栋/楼层/房间/园区后缀
NOISE = [
    r"[（(][^）)]*?详见[^）)]*?[）)]",          # （详见登记住所）
    r"[（(][^）)]*?托管[^）)]*?[）)]",
    r"\d+\s*[幢栋]\s*\d*\s*层?",                 # 3 幢 5 层
    r"\d+\s*层\s*\d*\s*室?",
    r"[A-Za-z]?\s*\d+\s*室",
    r"[（(]\s*[)）]",
]

FULL2HALF = {ord("（"): "(", ord("）"): ")", ord("，"): ",", ord("　"): " ",
             ord("－"): "-", ord("—"): "-", ord("～"): "~"}


def normalize(addr: str) -> str:
    """全角转半角、压缩空白、去首尾标点。"""
    if not addr:
        return ""
    s = addr.translate(FULL2HALF)
    s = re.sub(r"\s+", " ", s).strip(" ,;、")
    return s


def strip_noise(addr: str) -> str:
    s = normalize(addr)
    for pat in NOISE:
        s = re.sub(pat, "", s)
    return re.sub(r"\s+", " ", s).strip()


def ensure_city(addr: str, city: str) -> str:
    """地址里没有城市名时补上，避免高德按全国范围模糊匹配。"""
    if not city:
        return addr
    short = city.replace("市", "")
    return addr if short in addr else f"{city}{addr}"


def variants(raw: str, city: str) -> list[tuple[str, str]]:
    """返回 (策略名, 地址) 列表，按精度从高到低——这就是「三级兜底」的输入。"""
    clean = strip_noise(raw)
    out = [("结构化地址", clean)]
    with_city = ensure_city(clean, city)
    if with_city != clean:
        out.append(("补城市", with_city))
    # 去掉门牌号只留到道路：用于门牌匹配失败时退一步
    road = re.sub(r"\d+\s*号.*$", "", clean).strip()
    if road and road != clean:
        out.append(("退到道路", ensure_city(road, city)))
    return out


def clean_table(entities) -> list[dict]:
    rows = []
    for code, name, addr, city in entities:
        rows.append({
            "credit_code": code, "企业名称": name, "原始地址": addr,
            "清洗后地址": strip_noise(addr), "城市": city,
            "变更说明": "去括号备注/楼层幢号，压缩空白" if strip_noise(addr) != normalize(addr) else "仅规范化",
        })
    return rows
