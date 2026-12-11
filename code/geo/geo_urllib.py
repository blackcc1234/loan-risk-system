# -*- coding: utf-8 -*-
"""同一套地理编码逻辑的 urllib 版（任务书点名的「urllib 带参 GET 与 status 判定」）。

为什么留两份实现：requests 写起来短，但课程要求展示标准库的请求构建过程——
urlencode 拼参数、Request 设 UA、urlopen 读字节流、json.loads 解析、先判 status
再取 geocodes。这段代码就是那三件事（请求 / 判状态 / 拆经纬度）的最小闭环。
"""
import json
import time
import urllib.parse
import urllib.request

import geo_config as cfg


def get_json(url: str, params: dict, retry: int = cfg.RETRY) -> dict:
    """urllib 带参 GET：参数用 urlencode 拼进 query，返回解析后的 JSON。"""
    params = dict(params, key=cfg.KEY, output="JSON")
    full = f"{url}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(full, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) geo-course/1.0"})
    last = None
    for attempt in range(retry + 1):
        try:
            time.sleep(cfg.MIN_INTERVAL)              # 红线：间隔 ≥0.2 秒
            with urllib.request.urlopen(req, timeout=cfg.TIMEOUT) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:                        # 网络抖动/超时
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"请求失败：{last}")


def geocode_by_name(name: str, city: str) -> dict:
    """名称转坐标：先判 status，再取 pois[0].location。"""
    data = get_json(cfg.PLACE_URL, {"keywords": name, "city": city,
                                    "citylimit": "true", "page_size": 1})
    if str(data.get("status")) != "1":               # 10001/10003/10021 都落这里
        return {"ok": False, "info": data.get("info"), "infocode": data.get("infocode")}
    pois = data.get("pois") or []
    if not pois:
        return {"ok": False, "info": "EMPTY_RESULT", "infocode": "none"}
    p0 = pois[0]
    lng, lat = split_location(p0.get("location", ""))
    return {"ok": True, "name": p0.get("name"), "lng": lng, "lat": lat,
            "adname": p0.get("adname"), "address": p0.get("address")}


def split_location(location: str):
    """把 "经度,纬度" 拆成两个 float；格式不对返回 ('', '')，绝不猜。"""
    parts = (location or "").split(",")
    if len(parts) != 2:
        return "", ""
    try:
        return float(parts[0]), float(parts[1])
    except ValueError:
        return "", ""


if __name__ == "__main__":
    r = geocode_by_name("华为技术有限公司", "深圳")
    print(r)
