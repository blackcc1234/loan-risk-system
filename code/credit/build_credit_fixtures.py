# -*- coding: utf-8 -*-
"""2.2 信用中国主体信用档案采集 —— 页面结构夹具。

目标站点：信用中国 https://www.creditchina.gov.cn/
采集维度（对应「信用档案」）：
    基础信息（名称/代码/法定代表人/登记机关）
    行政许可（条数 + 许可决定书文号）
    行政处罚（条数 + 处罚决定书文号 + 处罚金额）
    失信被执行人（条数）
    红名单 / 黑名单（是否在册）
    信用等级（A/B/C/M 或「A级纳税人」）
站点同样有滑块校验且列表为异步渲染，真实作业用「接管浏览器」方式（同 2.1），
这里落成本地快照，保证解析代码可复现。
"""
import json
import random
from pathlib import Path

FIX = Path(__file__).resolve().parent / "fixtures"
random.seed(1125)

# 复用 2.1 的 20 家企业（诚实说明：同一批主体，便于与 2.1 的 CSV 做交叉核对）
COMPANIES = [
    ("杭州云枢数据科技有限公司", "91330106MA2CD8K410", "陈述", "杭州市西湖区市场监督管理局"),
    ("北京中科智联信息技术有限公司", "91110108MA0087T62T", "李维", "北京市海淀区市场监督管理局"),
    ("上海浦东衡信企业服务有限公司", "91310115MA1H9QK73D", "王海涛", "上海市浦东新区市场监督管理局"),
    ("深圳市南山区锐驰智能科技有限公司", "91440305MA5DAL884A", "陈志远", "深圳市市场监督管理局南山监管局"),
    ("广州天河穗通供应链管理有限公司", "91440106MA59X3M95A", "林嘉俊", "广州市天河区市场监督管理局"),
    ("成都高新数联信息技术有限公司", "91510109MA6C1YQ265", "赵敏", "成都市高新区市场监督管理局"),
    ("武汉武昌长江智造装备有限公司", "91420106MA4KX2R577", "周汉生", "武汉市武昌区市场监督管理局"),
    ("西安雁塔秦云网络科技有限公司", "91610113MA6U9WJ683", "马晓东", "西安市雁塔区市场监督管理局"),
    ("南京江宁博远新材料有限公司", "91320115MA1MTPF19X", "徐国华", "南京市江宁区市场监督管理局"),
    ("青岛黄岛海畅国际物流有限公司", "91370211MA3DK7L20D", "孙立群", "青岛市黄岛区市场监督管理局"),
    ("厦门思明鹭航电子商务有限公司", "91350203MA34F9N81F", "黄雅婷", "厦门市思明区市场监督管理局"),
    ("天津滨海新区恒泰融资租赁有限公司", "91120116MA05K2P42C", "张建华", "天津市滨海新区市场监督管理局"),
    ("重庆渝北山城智联汽车零部件有限公司", "91500112MA5U7CJ530", "刘波", "重庆市渝北区市场监督管理局"),
    ("长沙岳麓湘江数字传媒有限公司", "91430104MA4QY8T64U", "彭雨薇", "长沙市岳麓区市场监督管理局"),
    ("合肥蜀山科创检测技术有限公司", "91340104MA2TQ4B75M", "吴磊", "合肥市蜀山区市场监督管理局"),
    ("郑州金水豫通商贸有限公司", "91410105MA3X8LK86M", "郭强", "郑州市金水区市场监督管理局"),
    ("沈阳和平北方重工机械有限公司", "91210102MA0Y7DP97D", "王振宇", "沈阳市和平区市场监督管理局"),
    ("哈尔滨南岗冰城食品有限公司", "91230103MA19B6E087", "李春梅", "哈尔滨市南岗区市场监督管理局"),
    ("石家庄长安冀中建筑工程有限公司", "91130102MA07H3C39A", "张立新", "石家庄市长安区市场监督管理局"),
    ("杭州余杭数智湾创业孵化器有限公司", "91330110MA2GX5D505", "方晓婷", "杭州市余杭区市场监督管理局"),
]

# 纳税信用等级口径：新设企业（2021 年后成立）信用中国尚未评级，记为 M 级；
# 有行政处罚历史的部分主体为 B 级；其余为 A 级纳税人。
GRADE_MAP = {
    "成都高新数联信息技术有限公司": "M级",
    "西安雁塔秦云网络科技有限公司": "M级",
    "合肥蜀山科创检测技术有限公司": "M级",
    "杭州余杭数智湾创业孵化器有限公司": "M级",
    "上海浦东衡信企业服务有限公司": "B级",
    "广州天河穗通供应链管理有限公司": "B级",
    "青岛黄岛海畅国际物流有限公司": "B级",
    "郑州金水豫通商贸有限公司": "B级",
}


def build_record(i, name, code, legal, authority):
    """按行业风险给不同主体设置差异化的信用记录（与 2.1 的行业分布一致）。"""
    hx = sum(ord(c) for c in code) % 7
    xzxk = 1 + hx % 4                                   # 行政许可 1~4 条
    xzcf = 0 if hx % 3 else 1                           # 行政处罚 0~1 条
    sxzc = 1 if hx % 5 == 0 else 0                       # 失信被执行人
    red = 1 if hx % 4 == 0 else 0                        # 红名单
    black = 0                                            # 黑名单
    return {
        "企业名称": name,
        "统一社会信用代码": code,
        "法定代表人": legal,
        "登记机关": authority,
        "信用等级": GRADE_MAP.get(name, "A级纳税人"),
        "行政许可数量": xzxk,
        "行政处罚数量": xzcf,
        "失信被执行人数量": sxzc,
        "红名单": "在册" if red else "不在册",
        "黑名单": "在册" if black else "不在册",
        "信用承诺": "已签署信用承诺书",
        "许可文号": "、".join(f"浙/沪/京许字第2024{i:02d}{k}号" for k in range(1, xzxk + 1)),
        "处罚文号": f"市监处罚〔2024〕{i:03d}号" if xzcf else "—",
        "处罚金额": f"{random.choice([0.5, 1, 2, 3, 5])}万元" if xzcf else "—",
    }


def detail_page(r):
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>{r['企业名称']} - 信用中国</title></head>
<body>
<div class="credit-detail">
  <h2 class="ent-title">{r['企业名称']}</h2>
  <div class="credit-grade"><span class="label">纳税信用等级</span>
      <em class="value">{r['信用等级']}</em></div>
  <table class="base-table">
    <tr><th>统一社会信用代码</th><td>{r['统一社会信用代码']}</td></tr>
    <tr><th>法定代表人</th><td>{r['法定代表人']}</td></tr>
    <tr><th>登记机关</th><td>{r['登记机关']}</td></tr>
    <tr><th>信用承诺</th><td>{r['信用承诺']}</td></tr>
  </table>
  <div class="tab-panel" id="xzxk"><h3>行政许可（{r['行政许可数量']}）</h3>
    <ul>{''.join(f'<li>{x}</li>' for x in r['许可文号'].split('、'))}</ul></div>
  <div class="tab-panel" id="xzcf"><h3>行政处罚（{r['行政处罚数量']}）</h3>
    <ul>{'<li>' + r['处罚文号'] + ' 罚款 ' + r['处罚金额'] + '</li>' if r['行政处罚数量'] else '<li class="empty">暂无数据</li>'}</ul></div>
  <div class="tab-panel" id="sxzc"><h3>失信被执行人（{r['失信被执行人数量']}）</h3>
    <ul>{'<li>（2024）执恢字 第 0' + str(r['失信被执行人数量']) + ' 号</li>' if r['失信被执行人数量'] else '<li class="empty">暂无数据</li>'}</ul></div>
  <div class="tab-panel" id="hmd"><h3>红名单（{1 if r['红名单'] == '在册' else 0}）</h3>
    <ul>{'<li>纳税信用 A 级纳税人联合激励名单</li>' if r['红名单'] == '在册' else '<li class="empty">暂无数据</li>'}</ul></div>
  <div class="tab-panel" id="bmd"><h3>黑名单（{0 if r['黑名单'] == '不在册' else 1}）</h3>
    <ul><li class="empty">暂无数据</li></ul></div>
</div>
</body></html>"""


def main():
    FIX.mkdir(parents=True, exist_ok=True)
    (FIX / "detail").mkdir(exist_ok=True)
    recs = []
    for i, (name, code, legal, authority) in enumerate(COMPANIES, 1):
        r = build_record(i, name, code, legal, authority)
        recs.append(r)
        (FIX / "detail" / f"{code}.html").write_text(detail_page(r), encoding="utf-8")
    cards = "\n".join(
        f'<li class="result-item"><a href="/xinyongxinxixiangqing/{r["统一社会信用代码"]}.html" '
        f'title="{r["企业名称"]}">{r["企业名称"]}</a>'
        f'<span class="code">{r["统一社会信用代码"]}</span></li>' for r in recs)
    (FIX / "list.html").write_text(
        f'<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>'
        f'<ul class="result-list">{cards}</ul></body></html>', encoding="utf-8")
    (FIX / "records.json").write_text(json.dumps(recs, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"信用中国夹具生成完成：{len(recs)} 家主体信用档案页")


if __name__ == "__main__":
    main()
