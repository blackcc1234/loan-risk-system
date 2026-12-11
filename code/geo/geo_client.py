# -*- coding: utf-8 -*-
"""高德接口客户端：限速 + 磁盘缓存 + 重试 + 错误码归类 + 调用统计。

三个必须做对的点：
    1) QPS 限速：高德个人 Key 默认 3 次/秒，超了返回 10021，按令牌间隔 sleep；
    2) 缓存：同一地址重跑不再消耗配额（地理编码按次计费），缓存键 = 策略+地址+城市；
    3) 错误码分类：10001 是 Key 无效（要修配置，不是重试），10003 日配额用尽（要停），
       10004/10021 是频率问题（退避重试）。
没有 Key 时走 replay：读 fixtures/replay.jsonl，缺键即返回 None 并记 miss。
"""
import hashlib
import json
import time
from collections import Counter
from pathlib import Path

import requests

import geo_config as cfg

OK, KEY_ERR, QUOTA_ERR, RATE_ERR, OTHER = "ok", "key", "quota", "rate", "other"


class AmapClient:
    def __init__(self, provider: str | None = None, key: str | None = None):
        self.provider = provider or cfg.PROVIDER
        self.key = key if key is not None else cfg.KEY
        self.cache_dir = cfg.CACHE
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_file = self.cache_dir / "geocode_cache.jsonl"
        self.cache = {}
        if self.cache_file.exists():
            for line in self.cache_file.read_text("utf-8").splitlines():
                try:
                    d = json.loads(line)
                    self.cache[d["k"]] = d["v"]
                except Exception:
                    pass
        self.last_call = 0.0
        self.stats = Counter()
        self.errors = Counter()

    # ---------------------------------------------------------------- cache
    def _ck(self, kind: str, *parts) -> str:
        raw = "|".join([kind, *map(str, parts)])
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]

    def _cached(self, k):
        if k in self.cache:
            self.stats["cache_hit"] += 1
            return self.cache[k]
        return None

    def _store(self, k, v):
        self.cache[k] = v
        with self.cache_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"k": k, "v": v}, ensure_ascii=False) + "\n")

    # ---------------------------------------------------------------- rate
    def _throttle(self):
        gap = 1.0 / cfg.QPS
        wait = gap - (time.time() - self.last_call)
        if wait > 0:
            time.sleep(wait)
        self.last_call = time.time()

    # ---------------------------------------------------------------- call
    def _call(self, url: str, params: dict) -> dict:
        params = dict(params, key=self.key, output="JSON")
        self._throttle()
        self.stats["api_call"] += 1
        r = requests.get(url, params=params, timeout=cfg.TIMEOUT)
        r.raise_for_status()
        return r.json()

    def _classify(self, data: dict) -> str:
        info = str(data.get("info", ""))
        code = str(data.get("infocode", ""))
        if data.get("status") == "1":
            return OK
        if code == "10001" or "INVALID_USER_KEY" in info:
            return KEY_ERR
        if code in ("10003", "10044") or "OVER_LIMIT" in info:
            return QUOTA_ERR
        if code in ("10004", "10021", "10019", "10020") or "TOO_FREQUENT" in info:
            return RATE_ERR
        return OTHER

    def _do(self, kind: str, url: str, params: dict, cache_key: str):
        hit = self._cached(cache_key)
        if hit is not None:
            return hit
        if self.provider == "replay":
            self.stats["replay_miss"] += 1
            return None
        for attempt in (1, 2):
            try:
                data = self._call(url, params)
            except Exception as e:
                self.errors[f"http:{type(e).__name__}"] += 1
                time.sleep(1.5 * attempt)
                continue
            state = self._classify(data)
            if state == OK:
                self._store(cache_key, data)
                return data
            self.errors[f"{state}:{data.get('infocode')}"] += 1
            if state in (KEY_ERR, QUOTA_ERR):
                return {"status": "0", "info": data.get("info"), "infocode": data.get("infocode")}
            time.sleep(1.5 * attempt)
        return None

    # ---------------------------------------------------------------- API
    def geocode(self, address: str, city: str = ""):
        return self._do("geo", cfg.GEO_URL, {"address": address, "city": city},
                        self._ck("geo", address, city))

    def regeo(self, lng: float, lat: float):
        return self._do("regeo", cfg.REgeo_URL if hasattr(cfg, "REgeo_URL") else cfg.REGEO_URL,
                        {"location": f"{lng},{lat}"}, self._ck("regeo", lng, lat))

    def place(self, keywords: str, city: str = ""):
        return self._do("place", cfg.PLACE_URL, {"keywords": keywords, "city": city,
                                                 "citylimit": "true", "page_size": 1},
                        self._ck("place", keywords, city))

    def summary(self) -> str:
        e = "，".join(f"{k}={v}" for k, v in self.errors.most_common(4)) or "无"
        return (f"接口调用 {self.stats['api_call']} 次，缓存命中 {self.stats['cache_hit']} 次，"
                f"回放缺失 {self.stats['replay_miss']} 次；错误：{e}")
