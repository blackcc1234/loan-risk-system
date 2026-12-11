from django.db import connection
from query.models import Enterprise, RiskMetric
from decimal import Decimal
import datetime

if not Enterprise.objects.exists():
    rows = [
        ("914403001922038216", "华为技术有限公司", "赵明", "4030000.00", "1987-09-15", "广东省", "深圳市", "龙岗区", "86.50", "A"),
        ("91440300708461136T", "腾讯科技（深圳）有限公司", "马化腾", "2000000.00", "1998-11-11", "广东省", "深圳市", "南山区", "94.20", "A"),
        ("91330100799655058B", "阿里巴巴（中国）有限公司", "张勇", "150000.00", "2007-03-26", "浙江省", "杭州市", "余杭区", "91.80", "A"),
        ("91110108551385082Q", "小米科技有限责任公司", "雷军", "185000.00", "2010-03-03", "北京市", "北京市", "海淀区", "72.40", "B"),
    ]
    for code, name, lp, cap, fd, prov, city, dist, score, lvl in rows:
        Enterprise.objects.create(credit_code=code, ent_name=name, legal_person=lp,
                                  reg_capital=Decimal(cap), found_date=fd, province=prov,
                                  city=city, district=dist, industry="软件和信息技术服务业")
        RiskMetric.objects.create(credit_code_id=code, metric_date=datetime.date(2026, 12, 1),
                                  debt_ratio=Decimal("55.20"), current_ratio=Decimal("1.85"),
                                  net_margin=Decimal("8.10"), credit_level=lvl,
                                  penalty_cnt=0, lawsuit_cnt=2, score_total=Decimal(score))
print("企业数:", Enterprise.objects.count(), "指标数:", RiskMetric.objects.count())
for m in RiskMetric.objects.select_related("credit_code").order_by("-score_total"):
    print(f"  {m.credit_code.ent_name} | {m.metric_date} | {m.score_total} | {m.credit_level}")
