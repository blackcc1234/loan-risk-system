# -*- coding: utf-8 -*-
"""取数层：在已通过 WAF 的页面里 fetch 调接口（live）或回放录制（replay）。

为什么是「页面内 fetch」而不是 requests：
    信用中国的接口除了 WAF（412 挑战）外，还会校验页面会话与一次性令牌；
    用浏览器打开首页并通过挑战后，`fetch(..., {credentials:'include'})` 发出的请求
    天然带上同一份 cookie 与同源头，服务端才认。纯 HTTP 客户端拿不到这层上下文。
    这一点是任务书点名的第一段代码（「页面内 fetch 调接口」）。

验证码：
    站点的检索入口开了图形码（vcode.js 里 vcodeswitch = 1）。真机采集时由
    CaptchaProvider 插槽解决：默认读环境变量 CRC_VCODE（人工过一次后填进来），
    也可换成打码平台/OCR 实现；replay 模式不需要验证码。
"""
import json
import os
import time
from pathlib import Path

import sub_config as cfg


class CaptchaRequired(Exception):
    """接口返回 10001（验证码失效）时抛出，交给上层补验证码重试。"""


class CaptchaProvider:
    """验证码插槽：默认从环境变量取，人工过一次后填 CRC_VCODE=xxxx。"""

    def solve(self, image_bytes: bytes | None = None) -> str:
        code = os.environ.get("CRC_VCODE", "").strip()
        if not code:
            raise CaptchaRequired("需要验证码：设置环境变量 CRC_VCODE 后重试")
        return code


class Fetcher:
    def __init__(self, mode="replay", page=None, captcha: CaptchaProvider | None = None):
        self.mode = mode
        self.page = page
        self.captcha = captcha or CaptchaProvider()
        self.calls = 0

    # ---------------------------------------------------------------- 公共
    def get(self, api: str, params: dict, fixture_key: str) -> dict:
        if self.mode == "replay":
            return self._replay(fixture_key, params)
        return self._live(api, params)

    # ---------------------------------------------------------------- 回放
    def _replay(self, key: str, params: dict) -> dict:
        path = cfg.FIX / "api" / key
        if not path.exists():
            empty = {"total": 0, "page": 1, "pageSize": 5, "list": []}
            return {"code": 200, "status": 1,
                    "data": empty if not key.startswith("summary_") else []}
        time.sleep(0.02)
        self.calls += 1
        return json.loads(path.read_text("utf-8"))

    # ---------------------------------------------------------------- 实采
    def _live(self, api: str, params: dict) -> dict:
        js = """async ({api, params}) => {
            const qs = new URLSearchParams(params).toString();
            const url = api + (qs ? ('?' + qs) : '');
            const r = await fetch(url, {credentials: 'include',
                headers: {'Accept': 'application/json, text/plain, */*'}});
            const t = await r.text();
            return {status: r.status, body: t};
        }"""
        for attempt in (1, 2):
            res = self.page.evaluate(js, {"api": cfg.API + api, "params": params})
            self.calls += 1
            if res["status"] != 200:
                time.sleep(cfg.INTERVAL[0] * attempt)
                continue
            data = json.loads(res["body"])
            if data.get("status") == 10001:
                params = dict(params, vcode=self.captcha.solve())
                continue
            return data
        raise RuntimeError(f"接口连续失败：{api} params={params}")

    # ---------------------------------------------------------------- 摘要
    def summary(self, credit_code: str) -> dict:
        """拿一个主体的 8 类条数摘要（页面上的「行政许可（12）」就是这里的 total）。"""
        return self.get("/creditSummary", {"keyword": credit_code}, f"summary_{credit_code}.json")

    def records(self, credit_code: str, rtype: dict, page: int) -> dict:
        params = {"keyword": credit_code, "page": page, "pageSize": rtype["page_size"]}
        return self.get(rtype["api"], params, f"{rtype['code']}_{credit_code}_p{page}.json")
