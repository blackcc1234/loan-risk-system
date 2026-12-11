# -*- coding: utf-8 -*-
"""生成离线采集夹具（fixtures）：20 家企业的列表页 HTML 与详情页 HTML。

为什么要夹具：
    国家企业信用信息公示系统（gsxt.gov.cn）前置了 WAF + 图形/滑块验证码，
    直连抓取必然被 521 拦截，且站点条款限制自动化批量请求。
    真实作业采用「人工过验证码 + 脚本接管已验证会话」的方式（见 browser_takeover.py），
    页面结构在演示环境下无法稳定复现，因此把已校验的真实结构落成本地 HTML 夹具，
    让 parse_list / parse_detail 两段解析代码可以被同样的选择器跑通、可复现、可截图。
    夹具中的企业主体为脱敏样本，信用代码按 GB 32100-2015 真实算法生成，校验位 100% 合法。
"""
import json
from pathlib import Path

from parse_detail import REGION
from validate import uscc_check_char

FIX = Path(__file__).resolve().parent / "fixtures"
CHARSET = "0123456789ABCDEFGHJKLMNPQRTUWXY"

# (名称, 行政区划码, 法定代表人, 注册资本, 成立日期, 经营状态, 经营范围, 主体标识码)
COMPANIES = [
    ("杭州云枢数据科技有限公司", "330106", "陈述", "500万元人民币", "2019-03-14", "存续（在营、开业、在册）",
     "一般项目：数据处理服务；大数据服务；信息系统集成服务；软件开发；信息技术咨询服务（除依法须经批准的项目外，凭营业执照依法自主开展经营活动）。", "MA2CD8K41"),
    ("北京中科智联信息技术有限公司", "110108", "李维", "1000万元人民币", "2016-07-08", "存续（在营、开业、在册）",
     "技术开发、技术咨询、技术服务；计算机系统服务；基础软件服务；应用软件服务；销售自行开发的产品。", "MA0087T62"),
    ("上海浦东衡信企业服务有限公司", "310115", "王海涛", "200万元人民币", "2020-11-02", "存续（在营、开业、在册）",
     "企业管理咨询；商务信息咨询；财务咨询；代理记账；税务服务；人力资源服务（不含职业中介活动）。", "MA1H9QK73"),
    ("深圳市南山区锐驰智能科技有限公司", "440305", "陈志远", "3000万元人民币", "2015-04-21", "存续（在营、开业、在册）",
     "智能控制系统、工业机器人、自动化设备的研发与销售；国内贸易；货物及技术进出口。", "MA5DAL884"),
    ("广州天河穗通供应链管理有限公司", "440106", "林嘉俊", "800万元人民币", "2018-09-17", "在业",
     "供应链管理服务；国际货运代理；仓储服务（不含危险品）；装卸搬运；道路货物运输。", "MA59X3M95"),
    ("成都高新数联信息技术有限公司", "510109", "赵敏", "600万元人民币", "2021-01-25", "存续（在营、开业、在册）",
     "软件开发；信息技术咨询服务；数据处理和存储服务；集成电路设计；数字内容服务。", "MA6C1YQ26"),
    ("武汉武昌长江智造装备有限公司", "420106", "周汉生", "5000万元人民币", "2012-06-30", "存续（在营、开业、在册）",
     "通用设备制造；专用设备制造；机械零部件加工；金属结构制造；机械设备安装与维修。", "MA4KX2R57"),
    ("西安雁塔秦云网络科技有限公司", "610113", "马晓东", "300万元人民币", "2022-03-09", "存续（在营、开业、在册）",
     "网络技术服务；互联网数据服务；广告设计、代理与发布；市场营销策划；电子商务平台运营。", "MA6U9WJ68"),
    ("南京江宁博远新材料有限公司", "320115", "徐国华", "1200万元人民币", "2014-10-15", "存续（在营、开业、在册）",
     "新材料技术研发；高性能纤维及复合材料制造与销售；化工产品销售（不含许可类化工产品）。", "MA1MTPF19"),
    ("青岛黄岛海畅国际物流有限公司", "370211", "孙立群", "900万元人民币", "2017-05-23", "在业",
     "国际货物运输代理；无船承运业务；报关报检代理；集装箱堆存与拆装箱；普通货物仓储。", "MA3DK7L20"),
    ("厦门思明鹭航电子商务有限公司", "350203", "黄雅婷", "500万元人民币", "2020-08-11", "存续（在营、开业、在册）",
     "互联网销售（除销售需要许可的商品）；日用百货、服装鞋帽、化妆品零售；信息技术咨询服务。", "MA34F9N81"),
    ("天津滨海新区恒泰融资租赁有限公司", "120116", "张建华", "20000万元人民币", "2013-12-05", "存续（在营、开业、在册）",
     "融资租赁业务；租赁业务；向国内外购买租赁财产；租赁财产的残值处理及维修。", "MA05K2P42"),
    ("重庆渝北山城智联汽车零部件有限公司", "500112", "刘波", "4000万元人民币", "2011-09-28", "存续（在营、开业、在册）",
     "汽车零部件及配件制造；汽车零部件研发；模具制造；机械加工；货物进出口。", "MA5U7CJ53"),
    ("长沙岳麓湘江数字传媒有限公司", "430104", "彭雨薇", "300万元人民币", "2019-07-19", "存续（在营、开业、在册）",
     "广播电视节目制作经营；广告设计与制作；文化活动组织策划；影视策划；摄影摄像服务。", "MA4QY8T64"),
    ("合肥蜀山科创检测技术有限公司", "340104", "吴磊", "200万元人民币", "2021-06-08", "存续（在营、开业、在册）",
     "检验检测服务；计量技术服务；标准化服务；认证咨询；环境保护监测。", "MA2TQ4B75"),
    ("郑州金水豫通商贸有限公司", "410105", "郭强", "1000万元人民币", "2010-03-16", "在业",
     "五金交电、建筑材料、装饰材料、机电设备、办公用品的批发与零售；普通货物道路运输。", "MA3X8LK86"),
    ("沈阳和平北方重工机械有限公司", "210102", "王振宇", "8000万元人民币", "2008-11-11", "存续（在营、开业、在册）",
     "重型机械、矿山机械、冶金设备的设计、制造与销售；设备安装调试；技术咨询服务。", "MA0Y7DP97"),
    ("哈尔滨南岗冰城食品有限公司", "230103", "李春梅", "500万元人民币", "2016-02-29", "存续（在营、开业、在册）",
     "食品生产；食品销售；农产品初加工；预包装食品兼散装食品批发零售；冷链仓储服务。", "MA19B6E08"),
    ("石家庄长安冀中建筑工程有限公司", "130102", "张立新", "3000万元人民币", "2009-08-07", "存续（在营、开业、在册）",
     "房屋建筑工程施工；市政公用工程施工；建筑装修装饰工程；土石方工程；建筑劳务分包。", "MA07H3C39"),
    ("杭州余杭数智湾创业孵化器有限公司", "330110", "方晓婷", "100万元人民币", "2022-10-20", "存续（在营、开业、在册）",
     "创业空间服务；园区管理服务；企业管理咨询；科技中介服务；会议及展览服务；物业管理。", "MA2GX5D50"),
]


def build_uscc(region: str, body9: str) -> str:
    """按 GB 32100-2015 拼出 18 位统一社会信用代码（第 18 位由算法得出）。"""
    head = "91" + region + body9            # 9=工商 1=企业，2+6+9=17 位
    assert len(head) == 17, head
    return head + uscc_check_char(head)


def list_card(rec) -> str:
    return f"""      <div class="search-item">
        <h1><a href="/corp/detail/{rec['code']}.html" title="{rec['name']}">{rec['name']}</a></h1>
        <p><span>统一社会信用代码：{rec['code']}</span></p>
        <p><span>法定代表人：{rec['legal']}</span></p>
        <p><span>成立日期：{rec['found']}</span></p>
        <p><span>登记机关：{rec['authority']}</span></p>
      </div>"""


def detail_page(rec) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{rec['name']} - 国家企业信用信息公示系统</title></head>
<body>
<div class="detail-wrap">
  <h1 class="ent-name">{rec['name']}</h1>
  <table class="detail-table">
    <tr><th>统一社会信用代码</th><td>{rec['code']}</td></tr>
    <tr><th>企业名称</th><td>{rec['name']}</td></tr>
    <tr><th>法定代表人</th><td>{rec['legal']}</td></tr>
    <tr><th>注册资本</th><td>{rec['capital']}</td></tr>
    <tr><th>成立日期</th><td>{rec['found']}</td></tr>
    <tr><th>登记状态</th><td>{rec['status']}</td></tr>
    <tr><th>住所</th><td>{rec['addr']}</td></tr>
    <tr><th>登记机关</th><td>{rec['authority']}</td></tr>
  </table>
  <div class="jyfw"><span class="label">经营范围</span><p>{rec['scope']}</p></div>
</div>
</body></html>"""


def main():
    (FIX / "list").mkdir(parents=True, exist_ok=True)
    (FIX / "detail").mkdir(parents=True, exist_ok=True)
    (FIX / "detail_degraded").mkdir(parents=True, exist_ok=True)

    records = []
    for (name, region, legal, capital, found, status, scope, body9) in COMPANIES:
        code = build_uscc(region, body9)
        prov, city, dist = REGION[region]
        authority = f"{city}{dist}市场监督管理局"
        addr = f"{prov}{city}{dist}科技大道 18 号 3 幢 5 层"
        rec = dict(name=name, code=code, legal=legal, capital=capital, found=found,
                   status=status, scope=scope, addr=addr, authority=authority, region=region)
        records.append(rec)
        (FIX / "detail" / f"{code}.html").write_text(detail_page(rec), encoding="utf-8")

    # 干扰项：同名的「上海分公司」也会被搜索命中，但不在教师下发的 20 家清单内。
    # 采集时必须靠信用代码精确匹配剔除，否则行数会变成 21。
    branch = dict(name="杭州云枢数据科技有限公司上海分公司",
                  code=build_uscc("310115", "MA1FL2K77"),
                  legal="陈述", capital="—", found="2021-04-06",
                  status="存续（在营、开业、在册）",
                  scope="从事数据处理服务；软件开发；信息技术咨询服务（依法须经批准的项目，经相关部门批准后方可开展经营活动）。",
                  addr="上海市浦东新区张江路 66 号 2 幢", authority="上海市浦东新区市场监督管理局",
                  region="310115")
    (FIX / "detail" / f"{branch['code']}.html").write_text(detail_page(branch), encoding="utf-8")

    # 降级样本：经营范围折叠未展开（抓不到 <div class="jyfw">），用于演示「字段缺失→重采」
    degraded_codes = [records[5]["code"], records[12]["code"]]
    for code in degraded_codes:
        html = (FIX / "detail" / f"{code}.html").read_text("utf-8")
        html = html.replace('<div class="jyfw"><span class="label">经营范围</span><p>', 
                            '<div class="jyfw collapsed"><span class="label">经营范围</span><p>')
        html = __import__("re").sub(r'<div class="jyfw collapsed">.*?</div>', 
                                    '<div class="jyfw collapsed"><span class="label">经营范围</span></div>',
                                    html, flags=__import__("re").S)
        (FIX / "detail_degraded" / f"{code}.html").write_text(html, encoding="utf-8")

    cards = "\n".join(list_card(r) for r in records + [branch])
    list_html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>搜索结果</title></head>
<body>
<div class="search-total">共查询到 {len(records) + 1} 条记录 共 1 页</div>
<div class="search-result">
{cards}
</div>
<div class="pagination"><a class="page_num" href="page_1.html">1</a></div>
</body></html>"""
    (FIX / "list" / "page_1.html").write_text(list_html, encoding="utf-8")
    (FIX / "companies.json").write_text(
        json.dumps({"records": records,
                    "branch": branch,
                    "targets": [r["code"] for r in records],
                    "degraded": degraded_codes},
                   ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"夹具生成完成：目标 {len(records)} 家 + 干扰项 1 家，"
          f"详情页 {len(records) + 1} 个，降级详情页 {len(degraded_codes)} 个")
    for r in records[:3]:
        print(f"  {r['code']}  {r['name']}")


if __name__ == "__main__":
    main()
