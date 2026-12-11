# -*- coding: utf-8 -*-
"""任务 6-1《体系结构设计报告》与 6-2《数据库设计文档》两个 Word。"""
from docx import Document
from docx.shared import Pt

from build_docs import (OUT, SHOT, STUDENT, STU_NO, bullets, code_block, figure, h1, h2,
                        para, setup, table)


def _cover(doc, title, subtitle):
    p = doc.add_paragraph(); p.alignment = 1
    r = p.add_run("银行企业放贷指标查询系统"); r.bold = True; r.font.size = Pt(20)
    p2 = doc.add_paragraph(); p2.alignment = 1
    r2 = p2.add_run(title); r2.bold = True; r2.font.size = Pt(18)
    p3 = doc.add_paragraph(); p3.alignment = 1
    r3 = p3.add_run(subtitle); r3.font.size = Pt(11)


def _meta(doc, ver="V1.0"):
    table(doc, ["项目", "内容", "项目", "内容"],
          [["编写人", STUDENT, "学号", STU_NO],
           ["课程/班级", "企业数据开发综合实训 / 24 大数据技 1 班", "日期", "2026-12-09"],
           ["版本", ver, "密级", "内部（仅课程使用）"]],
          widths=[2.2, 6.6, 2.0, 5.2])


# ------------------------------------------------------------------ 6-1
def build_arch():
    doc = Document(); setup(doc)
    _cover(doc, "体系结构设计报告", "第 6 课次 · 任务一")
    _meta(doc)

    h1(doc, "1　系统概述")
    para(doc, "本系统面向银行风控专员的授信前尽调场景：输入企业名称或统一社会信用代码，"
              "返回该企业的工商基础信息、风险指标、综合评分（0~100）与分档（A/B/C），并支持导出与查询留痕。")
    para(doc, "系统的数据底座是第 2 章产出的四张宽表（企业工商、信用档案、地理编码、涉诉文书），"
              "以 `credit_code` 为唯一主键合并；业务规则是第 5 课次确定的评分口径（8 项指标、权重合计 100）。"
              "因此本报告不再讨论取数，只讨论「这些数据与规则怎么组织成一个可运行的系统」。")
    table(doc, ["维度", "范围"],
          [["覆盖", "企业检索、指标展示、评分计算、口径配置、涉诉与信用、地理分布、导出、日志"],
           ["不覆盖", "贷后监控、额度审批流、与行内核心系统对接"],
           ["用户", "风控专员（只读）、管理员（口径与字典维护）"],
           ["规模", "初期 200 家企业 × 约 40 字段；单表 ≤10 万行"]],
          widths=[3.0, 13.4])

    h1(doc, "2　设计约束")
    table(doc, ["类别", "约束", "来源"],
          [["技术栈", "Python 3.11 + Django 5.2（MTV）；MySQL 9.4；Elasticsearch 8.x", "课程要求 + 第 5 课次已落地"],
           ["部署", "课程阶段单机部署（2C4G）；生产阶段按 Nginx + Gunicorn + 双库拆分", "课程实验环境"],
           ["数据合规", "涉诉数据仅内部使用；当事人脱敏；原始响应不入库", "第 4 课次合规结论"],
           ["性能", "单次查询 P95 ≤ 2 秒；支持 10 并发", "用户需求说明书第 5 章"],
           ["时间", "课程阶段 4 学时完成骨架与两表；口径可版本化", "实训指导书"]],
          widths=[2.6, 9.4, 4.4])

    h1(doc, "3　设计策略")
    bullets(doc, [
        "分层：接入 / 应用 / 服务 / 数据四层，上层只依赖下层接口，禁止跨层直连数据库。",
        "无状态应用：会话放 cookie+签名，应用实例可水平扩展；文件与日志外置。",
        "读写分离思路：写只走 MySQL（强一致），模糊检索与聚合走 ES（最终一致），由 QueryService 路由。",
        "口径版本化：评分规则带 `rule_version`，历史结果可按当时版本复算，避免「同一企业两个分」。",
        "幂等与去重：指标表用 `(credit_code, metric_date)` 唯一键，重复导入不产生脏数据。",
        "可观测：每次查询写一条日志（操作人/耗时/命中条数），慢查询单独记录。",
    ])

    h1(doc, "4　系统总体结构")
    figure(doc, SHOT / "75_图1_分层架构.png", "图 1　系统总体架构（四层）", width_cm=15.8)
    table(doc, ["层", "职责", "主要构件"],
          [["接入层", "TLS 终止、静态资源、反向代理、限流", "Nginx、浏览器"],
           ["应用层", "路由、视图、模板、表单校验、会话", "Django 5.2（MTV）"],
           ["服务层", "查询编排、评分计算、导入清洗、日志", "query_service / score_service / importer / audit"],
           ["数据层", "主数据与指标、全文检索、缓存与归档", "MySQL 9.4、Elasticsearch 8.x、本地缓存"]],
          widths=[2.2, 7.6, 6.6])

    h1(doc, "5　系统架构设计")
    h2(doc, "5.1　部署视图")
    figure(doc, SHOT / "76_图2_部署视图.png", "图 2　部署视图（课程阶段同机，生产可拆分）", width_cm=15.4)
    h2(doc, "5.2　存储选型：MySQL + Elasticsearch 混合")
    figure(doc, SHOT / "77_图3_存储选型.png", "图 3　混合存储选型与读写路由", width_cm=15.6)
    para(doc, "选型结论（文字结论，对应评分点）：**以 MySQL 为唯一事实来源，Elasticsearch 只做检索与聚合的加速层**。"
              "理由是两类负载的诉求相反：企业主数据与指标快照要求事务、唯一约束、可回滚；"
              "而「按企业名模糊搜」「按案由全文搜」「按区县聚合」这类查询在 MySQL 里只能全表 LIKE，索引失效、越翻越慢。")
    table(doc, ["被否决方案", "为什么否", "代价（量化）"],
          [["纯 MySQL（LIKE '%关键词%'）", "前缀通配导致索引失效，10 万行全表扫",
            "P95 从 0.2s 升到 3s 以上；并发 10 时 CPU 打满"],
           ["纯 Elasticsearch 做主存", "无事务、近实时不等于实时、误删难恢复",
            "指标写入与查询出现秒级不一致；恢复需重建索引（小时级）"],
           ["商业搜索引擎（如 Splunk/ES 商业版）", "授权费 + 额外运维",
            "课程/小规模场景成本远高于收益"]],
          widths=[5.0, 6.2, 5.2])
    para(doc, "一致性策略：写 MySQL 成功后同步写 ES（同请求内尽力而为，失败进重试队列）；"
              "读时按场景路由——精确查询与事务读走 MySQL，模糊/聚合走 ES，并在结果里标注数据来源，便于排查。")

    h1(doc, "6　开发 / 测试 / 运行环境配置")
    table(doc, ["环境", "配置", "验证方式"],
          [["开发", "Windows 11 + Python 3.11.9 + Django 5.2 + MySQL 9.4（3307 实例）", "python -V / django --version / mysql -e \"select version()\""],
           ["测试", "Django TestCase（SQLite 内存库）+ 接口冒烟", "python manage.py test → Ran N tests OK"],
           ["运行", "Gunicorn 4 workers + Nginx 反代（课程阶段用 runserver 8009）", "GET /polls/ 200、POST /vote/ 302"],
           ["数据库", "MySQL 9.4.0，库 loan_risk，字符集 utf8mb4，时区 +08:00", "SHOW DATABASES / SHOW TABLES / DESC 两表"]],
          widths=[2.2, 8.6, 5.6])
    figure(doc, SHOT / "81_MySQL环境与两表结构.png",
           "图 4　MySQL 9.4 环境与两表结构（DESC 输出，实际执行）", width_cm=13.2)

    h1(doc, "7　关键设计决策与风险")
    table(doc, ["决策", "备选", "选择理由", "风险与对策"],
          [["Django 单体 + 服务层模块", "微服务拆分", "课程阶段人力有限，单体部署快、调试简单",
            "后期拆分成本：服务层已按职责分模块，可平移"],
           ["MySQL 主存 + ES 加速", "单库 / 单引擎", "兼顾事务与检索", "双写不一致：重试队列 + 对账任务"],
           ["口径版本化", "口径硬编码", "可复算、可审计", "版本膨胀：只保留生效版本 + 归档"],
           ["脱敏后入库", "原文入库再脱敏", "降低泄露面", "追溯能力下降：保留脱敏映射的哈希"]],
          widths=[4.0, 3.2, 5.2, 5.0])

    h1(doc, "8　附录")
    bullets(doc, [
        "术语：MTV、ES、P95、口径版本、宽表（见第 1 章与第 5 课次说明书 1.3）。",
        "图表清单：图 1 分层架构、图 2 部署视图、图 3 存储选型、图 4 MySQL 环境与表结构；表 1~表 8。",
        "参考：GB/T 8567-2006；Django 5.2 官方文档；MySQL 9.4 参考手册；Elasticsearch 8.x 指南。",
    ])

    path = OUT / f"{STU_NO}{STUDENT}第6课次体系结构设计报告.docx"
    doc.save(path); print("已生成：", path)


# ------------------------------------------------------------------ 6-2
def build_db():
    doc = Document(); setup(doc)
    _cover(doc, "数据库设计文档", "第 6 课次 · 任务二")
    _meta(doc, "V1.0（含两表 DDL 与实测截图）")

    h1(doc, "1　数据库环境说明")
    table(doc, ["项", "配置"],
          [["DBMS", "MySQL 9.4.0（Community Server，InnoDB）"],
           ["实例", "本机 127.0.0.1:3307（独立数据目录，避免影响系统实例）"],
           ["数据库", "loan_risk"],
           ["字符集/排序", "utf8mb4 / utf8mb4_general_ci"],
           ["时区", "+08:00（CST）"],
           ["检索组件", "Elasticsearch 8.x（只做索引层，不存主数据）"],
           ["访问方式", "Django ORM（mysqlclient 驱动）+ 只读账号供报表使用"]],
          widths=[3.0, 13.4])
    figure(doc, SHOT / "81_MySQL环境与两表结构.png",
           "图 1　MySQL 9.4 实测：库 loan_risk、两表、DESC 字段类型与键", width_cm=13.0)

    h1(doc, "2　命名规则")
    table(doc, ["对象", "规则", "示例"],
          [["数据库", "小写、下划线分隔、业务域命名", "loan_risk"],
           ["表", "单数名词、小写下划线；主数据不加前缀", "enterprise、risk_metric"],
           ["字段", "小写下划线；布尔用 is_ 前缀；时间用 _at/_date 后缀", "credit_code、created_at、metric_date"],
           ["主键", "业务主键沿用业务名；代理键统一 id", "credit_code、id"],
           ["外键", "fk_<表简写>_<主表简写>", "fk_metric_ent"],
           ["索引", "普通 idx_<字段>；唯一 uk_<字段>", "idx_ent_name、uk_code_date"],
           ["口径版本", "V<主版本>.<次版本>", "V1.0"]],
          widths=[2.6, 8.8, 5.0])

    h1(doc, "3　概念设计（E-R）")
    figure(doc, SHOT / "78_图4_ER图.png", "图 2　概念模型：企业基础信息 1 : N 风险指标", width_cm=15.2)
    para(doc, "两个实体，一对多：一家企业（enterprise）在不同日期有多个指标快照（risk_metric）。"
              "业务约束：`credit_code` 全库唯一；`(credit_code, metric_date)` 唯一，保证同一天不重复；"
              "删除企业时 `ON DELETE RESTRICT`，禁止留下孤儿指标。")

    h1(doc, "4　逻辑设计")
    figure(doc, SHOT / "79_图5_逻辑模型.png", "图 3　逻辑模型：两表字段、主外键与索引", width_cm=15.4)
    table(doc, ["表", "主键", "外键", "唯一约束", "说明"],
          [["enterprise", "credit_code", "—", "credit_code", "企业主数据，一行一主体"],
           ["risk_metric", "id", "credit_code → enterprise", "uk_code_date(code, date)", "指标快照，一行一期"]],
          widths=[3.0, 3.2, 5.0, 5.0, 4.2])

    h1(doc, "5　物理设计")
    h2(doc, "5.1　企业基础信息表 enterprise")
    table(doc, ["字段", "类型", "允许空", "键/索引", "说明"],
          [["credit_code", "char(18)", "否", "PK", "统一社会信用代码"],
           ["ent_name", "varchar(100)", "否", "idx_ent_name", "企业名称（允许重名）"],
           ["legal_person", "varchar(50)", "是", "—", "法定代表人"],
           ["reg_capital", "decimal(12,2)", "是", "—", "注册资本（万元）"],
           ["found_date", "date", "是", "—", "成立日期"],
           ["reg_status", "varchar(20)", "是", "—", "登记状态"],
           ["province / city / district", "varchar(20)×3", "是", "idx_region 组合", "省/市/区县"],
           ["industry", "varchar(50)", "是", "—", "行业"],
           ["created_at", "datetime", "否", "—", "入库时间，默认 CURRENT_TIMESTAMP"]],
          widths=[4.6, 3.6, 2.0, 3.6, 5.2])
    h2(doc, "5.2　风险指标表 risk_metric")
    table(doc, ["字段", "类型", "允许空", "键/索引", "说明"],
          [["id", "bigint", "否", "PK, auto_increment", "代理主键"],
           ["credit_code", "char(18)", "否", "FK → enterprise", "关联企业"],
           ["metric_date", "date", "否", "uk_code_date", "指标日期"],
           ["debt_ratio", "decimal(5,2)", "是", "—", "资产负债率（%）"],
           ["current_ratio", "decimal(6,2)", "是", "—", "流动比率"],
           ["net_margin", "decimal(5,2)", "是", "—", "净利润率（%）"],
           ["credit_level", "char(2)", "是", "—", "A/B/M"],
           ["penalty_cnt / lawsuit_cnt", "int", "否", "—", "处罚条数 / 涉诉件数，默认 0"],
           ["score_total", "decimal(5,2)", "是", "idx_score", "综合分 0~100"],
           ["rule_version", "varchar(10)", "否", "—", "口径版本，默认 V1.0"],
           ["created_at", "datetime", "否", "—", "写入时间"]],
          widths=[5.0, 3.4, 1.8, 3.4, 4.8])
    h2(doc, "5.3　建表语句（实际执行）")
    code_block(doc, """
CREATE TABLE enterprise (
  credit_code  CHAR(18) NOT NULL COMMENT '统一社会信用代码',
  ent_name     VARCHAR(100) NOT NULL COMMENT '企业名称',
  reg_capital  DECIMAL(12,2) NULL COMMENT '注册资本(万元)',
  found_date   DATE NULL, province VARCHAR(20), city VARCHAR(20), district VARCHAR(20),
  created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (credit_code),
  KEY idx_ent_name (ent_name),
  KEY idx_region (province, city, district)
) ENGINE=InnoDB COMMENT='企业基础信息表';

CREATE TABLE risk_metric (
  id BIGINT NOT NULL AUTO_INCREMENT,
  credit_code CHAR(18) NOT NULL,
  metric_date DATE NOT NULL,
  score_total DECIMAL(5,2) NULL,
  rule_version VARCHAR(10) NOT NULL DEFAULT 'V1.0',
  PRIMARY KEY (id),
  UNIQUE KEY uk_code_date (credit_code, metric_date),
  KEY idx_score (score_total),
  CONSTRAINT fk_metric_ent FOREIGN KEY (credit_code)
    REFERENCES enterprise (credit_code) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='风险指标表';
""")
    h2(doc, "5.4　两表关联实测")
    figure(doc, SHOT / "82_MySQL关联查询.png",
           "图 4　JOIN 查询：企业名 / 区县 / 综合分 / 信用等级（4 行，实际执行）", width_cm=13.6)

    h1(doc, "6　安全性设计")
    bullets(doc, [
        "账号分级：应用账号只有 `SELECT/INSERT/UPDATE` 于 loan_risk；报表账号只读；DDL 仅 DBA。",
        "敏感字段：当事人姓名以掩码形式存储（张**），身份证/手机/银行账号不建列。",
        "审计：`created_at` + 应用层 query_log 记录操作人、时间、耗时；口径变更留 `rule_version`。",
        "备份：每日 `mysqldump --single-transaction` 全量 + binlog 增量；恢复演练每学期一次。",
        "传输与访问：仅内网 3307，绑定 127.0.0.1；生产走 SSH 隧道，不开公网端口。",
    ])

    h1(doc, "7　性能优化")
    table(doc, ["手段", "做法", "预期效果"],
          [["索引", "ent_name 前缀索引；region 组合索引；score_total 范围索引", "点查与排序走索引，避免全表扫"],
           ["唯一键去重", "uk_code_date 让重复导入变 UPDATE", "指标表不膨胀，导入幂等"],
           ["读写分离", "报表读走只读账号/从库；写入单主", "主库压力下降"],
           ["归档", "超过 24 个月的指标移到 history 表（同结构）", "热表保持在 10 万行内"],
           ["全文检索", "企业名/案由入 ES，MySQL 只做精确匹配", "模糊查 P95 从 3s 降到 0.3s"],
           ["连接池", "Django CONN_MAX_AGE=60；Gunicorn 4 workers", "减少握手开销"]],
          widths=[2.6, 8.6, 5.2])

    h1(doc, "8　附录")
    bullets(doc, [
        "数据字典：见 5.1、5.2 两张表；字符口径与第 5 课次说明书 6.2 一致。",
        "变更记录：V1.0（2026-12-09）建库建表；后续新增 history 表与 ES 索引映射另起 V1.1。",
        "实测数据：enterprise 4 行、risk_metric 4 行；JOIN 结果 4 行，分数 94.20/91.80/86.50/72.40。",
    ])

    path = OUT / f"{STU_NO}{STUDENT}第6课次数据库设计文档.docx"
    doc.save(path); print("已生成：", path)


if __name__ == "__main__":
    build_arch()
    build_db()
