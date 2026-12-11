# 银行企业放贷指标查询系统（Loan Risk Index System）

企业数据开发综合实训项目仓库。围绕「银行企业放贷指标查询系统」完成数据采集 → 需求分析 → 系统设计 → 框架搭建 → 界面实现的全链路实践。

## 一、项目结构

```
loan-risk-system/
├─ code/                          采集与系统代码
│  ├─ config.py / parse_list.py / parse_detail.py / validate.py     任务1 工商登记采集
│  ├─ subject/                    任务2 信用档案采集（8 类明细 + 三项对账）
│  ├─ geo/                        任务3 地理编码（高德 API、两轮消歧、缓存）
│  ├─ wenshu_client.py            任务4 裁判文书网（AES ciphertext、三道闸）
│  └─ lending_index_query_system/ Django 5.2 工程（query 应用 + web 界面应用）
├─ docs/                          各课次交付文档（Word）
├─ screenshots/                   关键运行证据截图
└─ scripts/                       图表与文档生成脚本（可复现）
```

## 二、技术栈

| 层 | 选型 |
| --- | --- |
| 语言 | Python 3.11.9 |
| 采集 | requests、BeautifulSoup、Playwright（浏览器接管） |
| Web | Django 5.2（MTV） |
| 数据库 | MySQL 9.4（InnoDB，utf8mb4） |
| 加密 | pycryptodome（AES-CBC，复刻站点 ciphertext） |
| 文档 | python-docx、matplotlib |

## 三、核心表设计

| 表 | 主键 | 关键约束 |
| --- | --- | --- |
| enterprise | credit_code CHAR(18) | 企业主数据，idx_region 组合索引 |
| risk_metric | id BIGINT | 唯一键 uk_code_date(code, date)、外键 fk_metric_ent |

评分口径 V1.0：8 项指标权重合计 100，输出 0~100 综合分与 A/B/C 分档。

## 四、本地运行

```bash
# 1) 建库
mysql -u root -P 3307 -e "CREATE DATABASE lending_index_query DEFAULT CHARACTER SET utf8mb4;"
# 2) 迁移
cd code/lending_index_query_system
python manage.py migrate
# 3) 起服务
python manage.py runserver 8011
```

打开 http://127.0.0.1:8011/ 即可看到查询界面。

## 五、说明

- 仓库不含任何密钥、Cookie、登录态文件；地理编码 Key 仅保存在本地。
- 采集脚本均遵守目标站点约束（单关键词 ≤3 页、单次 ≤10 请求、日 ≤5 次、2 秒以上间隔）。
- 涉诉文书相关数据已脱敏，当事人姓名打码，不存身份证与联系方式。
