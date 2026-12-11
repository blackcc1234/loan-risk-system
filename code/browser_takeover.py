# -*- coding: utf-8 -*-
"""接管本地 Chrome：人工过一次验证码，脚本复用已验证的会话继续采集。

为什么不用 requests 直连：
    1) gsxt.gov.cn 前置 WAF，直接请求返回 521，且会按 UA/IP 频率封禁；
    2) 查询入口是人机校验（图形/滑块），纯 HTTP 客户端拿不到结果 JSON；
    3) 「接管浏览器」是学校允许的采集方式：验证码由人完成，脚本只做重复的翻页与字段提取。

使用步骤：
    1. 关闭已开的 Chrome，用调试端口启动（只需一次）：
       "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" ^
         --remote-debugging-port=9222 --user-data-dir="C:\\chrome-debug"
    2. 手动打开 https://www.gsxt.gov.cn/ 并通过人机校验，随便查一家企业直到出结果；
    3. python run_live.py  —— 脚本 connect_over_cdp 接管该实例，之后自动重复查询。
"""
import time

from playwright.sync_api import sync_playwright

import config


def attach(pw, headless=False):
    """连接到已开启调试端口的 Chrome，返回 (browser, context, page)。"""
    browser = pw.chromium.connect_over_cdp(config.CDP_ENDPOINT)
    ctx = browser.contexts[0] if browser.contexts else browser.new_context()
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.set_default_timeout(30_000)
    return browser, ctx, page


def ensure_ready(page, keyword="企业名称"):
    """打开查询页并把焦点落到关键词输入框；若仍在校验页则阻塞等待人工通过。"""
    if "gsxt.gov.cn" not in page.url:
        page.goto(config.SITE, wait_until="domcontentloaded")
    for _ in range(120):                       # 最多等 4 分钟，够人过一次滑块
        box = page.query_selector("input#keyword, input[name='keyword'], input.search-input")
        if box and box.is_visible():
            return box
        print("  等待人机校验通过（请在浏览器里完成滑块/图形码）…")
        time.sleep(2)
    raise TimeoutError("未检测到查询输入框，确认是否已通过验证码")


def search(page, name: str):
    """输入企业名称并回车，等结果列表渲染出来。"""
    box = ensure_ready(page)
    box.click()
    box.fill("")
    box.type(name, delay=80)                   # 拟人输入，避免一次性 set value
    page.keyboard.press("Enter")
    page.wait_for_selector("div.search-item, div.search_list_item, li.result-item",
                           timeout=30_000)
    time.sleep(1.2)


def open_detail(page, code: str):
    """按信用代码点进详情页，返回详情页 HTML；找不到则返回 None。"""
    link = page.query_selector(f"a[href*='{code}']") or page.query_selector("h1 a")
    if not link:
        return None
    link.click()
    page.wait_for_load_state("domcontentloaded")
    page.wait_for_selector("table.detail-table, div.base-info", timeout=30_000)
    page.wait_for_timeout(1500)                # 等前端异步填充表格
    # 经营范围常折叠，主动点一次展开
    toggle = page.query_selector("div.jyfw .toggle, span.jyfw-more, a.more")
    if toggle:
        try:
            toggle.click()
            page.wait_for_timeout(600)
        except Exception:
            pass
    return page.content()


def main():
    with sync_playwright() as pw:
        browser, ctx, page = attach(pw)
        print(f"已接管浏览器：{page.url}")
        try:
            search(page, config.TARGET_COMPANIES[0])
            html = open_detail(page, "")
            print(f"连通性验证成功，详情页长度 {len(html or '')} 字符")
            ctx.storage_state(path=str(config.DATA_DIR / "storage_state.json"))
            print("会话状态已保存，可交由 run_live.py 批量采集")
        finally:
            # 只断开连接，不 close，保留用户浏览器现场
            browser.close()


if __name__ == "__main__":
    main()
