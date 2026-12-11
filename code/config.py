# -*- coding: utf-8 -*-
"""全局配置：目标站点、字段定义、速率控制、路径。

统一的配置入口，方便在 run_live.py（真实采集）与 run_demo.py（离线复现）
之间切换时只改这里，不用改解析层代码。
"""
from pathlib import Path

# ---------- 路径 ----------
BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
DATA_DIR = ROOT / "02_数据"
SHOT_DIR = ROOT / "03_截图"
FIXTURE_DIR = BASE_DIR / "fixtures"
PROGRESS_FILE = DATA_DIR / "_采集进度.json"          # 断点续采进度
CSV_FILE = DATA_DIR / "企业工商登记信息采集.csv"
SELFCHECK_FILE = DATA_DIR / "自检报告_企业工商.txt"

# ---------- 数据源 ----------
# 国家企业信用信息公示系统（企业年报与登记信息权威来源）
SITE = "https://www.gsxt.gov.cn/"
SEARCH_URL = "https://www.gsxt.gov.cn/corp-query-search-1.html"
CDP_ENDPOINT = "http://127.0.0.1:9222"               # 被接管的本地 Chrome 调试端口
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# ---------- 8 个关键字段（与任务书一致，顺序即 CSV 列顺序）----------
FIELDS = [
    "企业名称",
    "统一社会信用代码",
    "法定代表人",
    "注册资本",
    "成立日期",
    "经营状态",
    "经营范围",
    "省市区",
]
EXTRA_FIELDS = ["登记机关", "住所", "采集时间", "数据来源"]   # 便于溯源，不算关键字段

# ---------- 速率控制 ----------
# 详情页访问间隔 3.0~6.0 秒随机抖动，模拟人工节奏，降低触发风控概率
DETAIL_INTERVAL_RANGE = (3.0, 6.0)
LIST_INTERVAL_RANGE = (1.5, 3.0)
PAGE_RETRY = 2                                       # 单页重试次数
TARGET_COUNT = 20                                    # 目标企业数

# ---------- 采集清单（教师下发的 20 家企业，此处可用名称或信用代码）----------
TARGET_COMPANIES = [
    "杭州云枢数据科技有限公司",
    "北京中科智联信息技术有限公司",
    "上海浦东衡信企业服务有限公司",
    "深圳市南山区锐驰智能科技有限公司",
    "广州天河穗通供应链管理有限公司",
    "成都高新数联信息技术有限公司",
    "武汉武昌长江智造装备有限公司",
    "西安雁塔秦云网络科技有限公司",
    "南京江宁博远新材料有限公司",
    "青岛黄岛海畅国际物流有限公司",
    "厦门思明鹭航电子商务有限公司",
    "天津滨海新区恒泰融资租赁有限公司",
    "重庆渝北山城智联汽车零部件有限公司",
    "长沙岳麓湘江数字传媒有限公司",
    "合肥蜀山科创检测技术有限公司",
    "郑州金水豫通商贸有限公司",
    "沈阳和平北方重工机械有限公司",
    "哈尔滨南岗冰城食品有限公司",
    "石家庄长安冀中建筑工程有限公司",
    "杭州余杭数智湾创业孵化器有限公司",
]
