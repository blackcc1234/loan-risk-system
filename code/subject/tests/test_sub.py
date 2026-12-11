# -*- coding: utf-8 -*-
"""单元测试：把「字段映射 / 归一化 / 结构不变量」这三块最容易悄悄坏掉的地方钉住。

运行：cd 01_采集代码/subject && python -m unittest discover -v
不依赖网络与浏览器，纯函数级验证，改一次映射表就能立刻发现哪一类接口会崩。
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sub_config as cfg
from sub_parse import LABEL_MAP, coverage, map_record, norm_date, norm_money, pick

SUBJECT = {"name": "测试主体", "credit_code": "91330106MA2CD8K410"}


class TestLabelMap(unittest.TestCase):
    def test_every_type_key_is_mapped(self):
        """8 类接口里用到的英文键，必须都能在 LABEL_MAP 里找到落点。"""
        known = {k for keys in LABEL_MAP.values() for k in keys}
        used = {
            "xzxk": ["licenseDate", "orgName", "licenseName", "licenseNo"],
            "xzcf": ["punishDate", "punishOrg", "punishReason", "punishNo", "punishMoney"],
            "sxzc": ["caseDate", "enforceOrg", "caseName", "caseNo"],
            "jyyc": ["decisionDate", "regOrg", "content", "docNo"],
            "yzwf": ["decisionDate", "authority", "content", "docNo"],
            "gqcz": ["regDate", "regOrg", "pledgeName", "regNo", "amount"],
            "dcbd": ["regDate", "regOrg", "mortgageName", "regNo", "amount"],
            "ccjc": ["checkDate", "checkOrg", "checkContent", "checkNo"],
        }
        for code, keys in used.items():
            for k in keys:
                self.assertIn(k, known, f"{code} 的键 {k} 没有映射规则")

    def test_types_cover_eight_categories(self):
        self.assertEqual(len(cfg.TYPES), 8)
        self.assertEqual(len({t["code"] for t in cfg.TYPES}), 8)


class TestNormalize(unittest.TestCase):
    def test_date_variants(self):
        self.assertEqual(norm_date("2024-3-5"), "2024-03-05")
        self.assertEqual(norm_date("2024/03/05"), "2024-03-05")
        self.assertEqual(norm_date("2024年3月5日"), "2024-03-05")
        self.assertEqual(norm_date(""), "")

    def test_money_units(self):
        self.assertEqual(norm_money("5000"), "5000元")
        self.assertEqual(norm_money("20000"), "2万元")
        self.assertEqual(norm_money("0.5万元"), "0.5万元")
        self.assertEqual(norm_money("12,000元"), "1.2万元")


class TestMapping(unittest.TestCase):
    def test_license_record(self):
        raw = {"licenseDate": "2023-6-1", "orgName": "杭州市市场监督管理局",
               "licenseName": "食品经营许可", "licenseNo": "XK-001"}
        r = map_record(raw, cfg.TYPES[0], 1, SUBJECT, 1)
        self.assertEqual(r["决定日期"], "2023-06-01")
        self.assertEqual(r["机关"], "杭州市市场监督管理局")
        self.assertEqual(r["事项名称"], "食品经营许可")
        self.assertTrue(r["record_id"].startswith("xzxk-"))

    def test_punish_money_converted(self):
        raw = {"punishDate": "2024-1-9", "punishOrg": "杭州市市场监督管理局",
               "punishReason": "未按期报送年报", "punishNo": "CF-9", "punishMoney": 20000}
        r = map_record(raw, cfg.TYPES[1], 2, SUBJECT, 1)
        self.assertEqual(r["金额"], "2万元")

    def test_cn_alias_fallback(self):
        """接口偶尔直接回中文键，要能兜住。"""
        raw = {"许可决定文书号": "XK-CN-01", "许可决定日期": "2022/8/8"}
        self.assertEqual(pick(raw, "文书号"), "XK-CN-01")
        self.assertEqual(norm_date(pick(raw, "决定日期")), "2022-08-08")

    def test_missing_field_is_empty_not_error(self):
        r = map_record({}, cfg.TYPES[2], 1, SUBJECT, 1)
        self.assertEqual(r["决定日期"], "")
        self.assertEqual(r["金额"], "")

    def test_coverage_counts(self):
        rows = [{"决定日期": "2024-01-01", "机关": "A", "事项名称": "", "文书号": "x", "金额": ""},
                {"决定日期": "", "机关": "B", "事项名称": "y", "文书号": "", "金额": ""}]
        cov = coverage(rows)
        self.assertEqual(cov["机关"], "2/2")
        self.assertEqual(cov["决定日期"], "1/2")


class TestStructureInvariants(unittest.TestCase):
    def test_detail_cols_cover_record_cols(self):
        for col in ("record_id", "credit_code", "决定日期", "机关", "事项名称", "金额", "采集阶段"):
            self.assertIn(col, cfg.DETAIL_COLS, f"明细表缺列 {col}")

    def test_city_prefix_known(self):
        """20 个主体的信用代码前缀都要能查到城市，否则机关会写成「市辖区」。"""
        for _, code in cfg.SUBJECTS:
            self.assertIn(code[2:6], cfg.CITY, f"{code} 的城市前缀缺失")


if __name__ == "__main__":
    unittest.main()
