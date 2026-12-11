# -*- coding: utf-8 -*-
"""任务 2 配置：8 类公示记录、接口、中文标签、限速、主体清单。

设计要点：分类不写死在代码里，全部由 TYPES 驱动——
新增/删除一类只改这张表，采集、入库、对账、建表四条线自动跟着变。
"""
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent.parent
DATA = ROOT / "02_数据" / "主体信用"
DETAIL = DATA / "detail"
FIX = BASE / "fixtures"
PROGRESS = DATA / "_进度.json"

SITE = "https://www.creditchina.gov.cn/"
API = "https://public.creditchina.gov.cn/private-api"
CDP = "http://127.0.0.1:9222"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# 8 类公示记录：code = 明细表名 / 接口路径 / 页面中文标签
TYPES = [
    {"code": "xzxk", "name": "行政许可", "label": "行政许可", "api": "/creditXzxk", "page_size": 5},
    {"code": "xzcf", "name": "行政处罚", "label": "行政处罚", "api": "/creditXzcf", "page_size": 5},
    {"code": "sxzc", "name": "失信被执行人", "label": "失信被执行", "api": "/creditSxzc", "page_size": 5},
    {"code": "jyyc", "name": "经营异常名录", "label": "经营异常", "api": "/creditJyyc", "page_size": 5},
    {"code": "yzwf", "name": "严重违法失信名单", "label": "严重违法失信", "api": "/creditYzwf", "page_size": 5},
    {"code": "gqcz", "name": "股权出质登记", "label": "股权出质", "api": "/creditGqcz", "page_size": 5},
    {"code": "dcbd", "name": "动产抵押登记", "label": "动产抵押", "api": "/creditDcbd", "page_size": 5},
    {"code": "ccjc", "name": "抽查检查", "label": "抽查检查", "api": "/creditCcjc", "page_size": 5},
]

# 明细表统一列：三个 CSV 之外的 8 张表都用这一套（字段映射后落库）
# 信用代码第 3~6 位 -> 城市（用于生成/核对机关名称，避免「杭州企业挂南京机关」）
CITY = {
    "3301": "杭州市", "1101": "北京市", "3101": "上海市", "4403": "深圳市", "4401": "广州市",
    "5101": "成都市", "4201": "武汉市", "6101": "西安市", "3201": "南京市", "3702": "青岛市",
    "3502": "厦门市", "1201": "天津市", "5001": "重庆市", "4301": "长沙市", "3401": "合肥市",
    "4101": "郑州市", "2101": "沈阳市", "2301": "哈尔滨市", "1301": "石家庄市",
}

DETAIL_COLS = ["record_id", "credit_code", "主体名称", "决定日期", "机关", "事项名称",
               "文书号", "金额", "record_type", "来源页", "采集阶段"]

BASIC_COLS = ["credit_code", "主体名称", "法定代表人", "登记状态", "注册资本",
              "成立日期", "省市区", "明细条数", "公布总条数", "采集时间"]

RECORD_COLS = ["record_id", "credit_code", "主体名称", "record_type", "类型名称",
               "决定日期", "机关", "事项名称", "金额", "明细表", "采集阶段"]

COUNT_COLS = ["record_type", "类型名称", "页面标签", "接口路径", "公布总数",
              "首次采集", "补采条数", "最终条数", "覆盖率", "状态"]

# 采集上限：单类单主体最多翻几页（先数后翻，超出记漏采）
MAX_PAGES = 3          # 首采单类页数上限（快）
MAX_PAGES_EXT = 6      # 补采单类页数上限（全）
INTERVAL = (2.0, 4.0)          # 每次接口调用间隔，模拟人工节奏
RETRY = 2

# 20 家主体（与任务 1 同一批，便于按 credit_code 关联）
SUBJECTS = [
    ("杭州云枢数据科技有限公司", "91330106MA2CD8K410"),
    ("北京中科智联信息技术有限公司", "91110108MA0087T62T"),
    ("上海浦东衡信企业服务有限公司", "91310115MA1H9QK73D"),
    ("深圳市南山区锐驰智能科技有限公司", "91440305MA5DAL884A"),
    ("广州天河穗通供应链管理有限公司", "91440106MA59X3M95A"),
    ("成都高新数联信息技术有限公司", "91510109MA6C1YQ265"),
    ("武汉武昌长江智造装备有限公司", "91420106MA4KX2R577"),
    ("西安雁塔秦云网络科技有限公司", "91610113MA6U9WJ683"),
    ("南京江宁博远新材料有限公司", "91320115MA1MTPF19X"),
    ("青岛黄岛海畅国际物流有限公司", "91370211MA3DK7L20D"),
    ("厦门思明鹭航电子商务有限公司", "91350203MA34F9N81F"),
    ("天津滨海新区恒泰融资租赁有限公司", "91120116MA05K2P42C"),
    ("重庆渝北山城智联汽车零部件有限公司", "91500112MA5U7CJ530"),
    ("长沙岳麓湘江数字传媒有限公司", "91430104MA4QY8T64U"),
    ("合肥蜀山科创检测技术有限公司", "91340104MA2TQ4B75M"),
    ("郑州金水豫通商贸有限公司", "91410105MA3X8LK86M"),
    ("沈阳和平北方重工机械有限公司", "91210102MA0Y7DP97D"),
    ("哈尔滨南岗冰城食品有限公司", "91230103MA19B6E087"),
    ("石家庄长安冀中建筑工程有限公司", "91130102MA07H3C39A"),
    ("杭州余杭数智湾创业孵化器有限公司", "91330110MA2GX5D505"),
]

ALTERNATE_MODE = "replay"      # live = 接管浏览器直采；replay = 接口录制回放
