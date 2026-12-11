# -*- coding: utf-8 -*-
"""任务 6 用图：6-1 分层架构 / 部署图 / 存储选型；6-2 E-R 图 / 逻辑模型。"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import rcParams
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False
S = Path(__file__).resolve().parent.parent / "03_截图"


def canvas(w=13, h=7.6, title=""):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
    if title:
        ax.text(50, 96, title, ha="center", fontsize=15, fontweight="bold", color="#132a3e")
    return fig, ax


def box(ax, x, y, w, h, text, fc="#eaf2fb", ec="#5b8db8", fs=10, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.35,rounding_size=1.0",
                                linewidth=1.3, edgecolor=ec, facecolor=fc))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", color="#1f3b57", linespacing=1.5)


def arrow(ax, p1, p2, color="#5d6d7e", ls="-", lw=1.3, style="-|>"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=13,
                                 color=color, lw=lw, linestyle=ls, shrinkA=2, shrinkB=2))


# ---------------- 6-1 分层架构
def fig_layers():
    fig, ax = canvas(13, 8.2, "")
    layers = [
        ("接入层", "浏览器 / 移动端 H5\nNginx 反向代理 · HTTPS · 静态资源", 76, "#e8f1fa", "#7aa6c2"),
        ("应用层", "Django 5.2（MTV）\n视图 · 模板 · 表单校验 · 会话", 57, "#eaf5ec", "#7fae8b"),
        ("服务层", "查询服务 · 评分服务 · 导入服务 · 日志服务\n（自研 Python 模块，被视图调用）", 38, "#fdf1e3", "#d9a066"),
        ("数据层", "MySQL 9.4（事务/主数据）　Elasticsearch（全文检索/聚合）\n本地缓存 + CSV 归档", 19, "#f3ecf9", "#9a7fb5"),
    ]
    for name, body, y, fc, ec in layers:
        box(ax, 8, y, 84, 15, f"{name}\n{body}", fc=fc, ec=ec, fs=9.6, bold=False)
    for y1, y2 in ((76, 72), (57, 53), (38, 34)):
        arrow(ax, (50, y1 - 0.2), (50, y2 + 0.2), lw=1.6)
    fig.tight_layout(); fig.savefig(S / "75_图1_分层架构.png", dpi=160, facecolor="white")


# ---------------- 6-1 部署图
def fig_deploy():
    fig, ax = canvas(13, 7.4, "")
    box(ax, 4, 62, 24, 14, "客户端\nChrome / Edge\n1280×720+", fc="#e8f1fa")
    box(ax, 36, 62, 26, 14, "Nginx\n443/80 · 静态资源\n反向代理 → 8000", fc="#eaf5ec")
    box(ax, 70, 58, 26, 22, "应用服务器\nGunicorn 4 workers\nDjango 5.2 + 评分服务\n（单机 2C4G）", fc="#fdf1e3")
    box(ax, 36, 20, 26, 16, "MySQL 9.4\nloan_risk 库\n主数据 + 指标", fc="#f3ecf9")
    box(ax, 70, 20, 26, 16, "Elasticsearch 8.x\n企业名/案由全文索引\n聚合统计", fc="#fdeaea")
    arrow(ax, (28, 69), (36, 69)); ax.text(30.5, 71, "HTTPS", fontsize=8.5, color="#5d6d7e")
    arrow(ax, (62, 69), (70, 69)); ax.text(64, 71, "HTTP", fontsize=8.5, color="#5d6d7e")
    arrow(ax, (79, 58), (52, 36)); ax.text(60, 45, "SQL 3306", fontsize=8.5, color="#5d6d7e")
    arrow(ax, (86, 58), (86, 36)); ax.text(87.5, 47, "9200", fontsize=8.5, color="#5d6d7e")
    ax.text(50, 8, "课程阶段：以上组件同机部署（Docker Compose 可选）；生产阶段按此拓扑拆分。",
            ha="center", fontsize=9, color="#5d6d7e")
    fig.tight_layout(); fig.savefig(S / "76_图2_部署视图.png", dpi=160, facecolor="white")


# ---------------- 6-1 存储选型
def fig_storage():
    fig, ax = canvas(13, 7.2, "")
    box(ax, 6, 58, 34, 24, "MySQL 9.4\n\n事务一致 · 主键唯一 · 关联查询\n适合：企业主数据、指标快照、日志",
        fc="#f3ecf9", fs=9.6)
    box(ax, 60, 58, 34, 24, "Elasticsearch 8.x\n\n分词检索 · 聚合 · 近似排序\n适合：企业名模糊查、案由全文、区县聚合",
        fc="#fdeaea", fs=9.6)
    box(ax, 22, 22, 56, 16, "应用层统一查询接口（QueryService）\n写入 MySQL 为准 → 同步索引到 ES；读时按场景路由",
        fc="#eaf5ec", fs=9.6)
    arrow(ax, (40, 58), (40, 38)); arrow(ax, (60, 58), (60, 38))
    ax.text(41.5, 47, "写 + 强一致读", fontsize=8.5, color="#5d6d7e")
    ax.text(61.5, 47, "模糊/聚合读", fontsize=8.5, color="#5d6d7e")
    ax.text(50, 12, "被否决：① 纯 MySQL LIKE '%关键词%' 全表扫（10 万行 P95 > 3s，索引失效）；\n"
                   "② 纯 ES 做主存（无事务、更新非实时、丢数据难恢复）；③ 上商业搜索引擎（授权费 + 运维成本）。",
            ha="center", fontsize=8.8, color="#b03a2e", linespacing=1.6)
    fig.tight_layout(); fig.savefig(S / "77_图3_存储选型.png", dpi=160, facecolor="white")


# ---------------- 6-2 ER
def fig_er6():
    fig, ax = canvas(13, 7.6, "")
    box(ax, 6, 52, 34, 26, "企业基础信息 enterprise\n\nPK credit_code\nent_name / legal_person\nreg_capital / found_date\nprovince / city / district",
        fc="#e8f1fa", fs=9)
    box(ax, 60, 52, 34, 26, "风险指标 risk_metric\n\nPK id\nFK credit_code\nmetric_date / debt_ratio\nscore_total / credit_level",
        fc="#eaf5ec", fs=9)
    ax.annotate("", xy=(60, 65), xytext=(40, 65),
                arrowprops=dict(arrowstyle="-|>", color="#5d6d7e", lw=1.4))
    ax.text(44, 68, "1 : N", fontsize=10, color="#1f3b57")
    ax.text(50, 60.5, "一家企业多个指标期", fontsize=8.5, color="#5d6d7e")
    ax.text(50, 22, "业务规则：credit_code 全库唯一；risk_metric 以（credit_code, metric_date）唯一；\n"
                    "删除企业时限制级联（ON DELETE RESTRICT），保证指标不被孤儿引用。",
            ha="center", fontsize=9, color="#1f3b57", linespacing=1.6)
    fig.tight_layout(); fig.savefig(S / "78_图4_ER图.png", dpi=160, facecolor="white")


# ---------------- 6-2 逻辑模型
def fig_logic():
    fig, ax = canvas(13, 7.2, "")
    box(ax, 4, 48, 44, 34, "enterprise（企业基础信息表）\n\nPK  credit_code  char(18)\n     ent_name     varchar(100)  [idx]\n     legal_person varchar(50)\n     reg_capital  decimal(12,2)\n     found_date   date\n     province/city/district  [idx]\n     industry     varchar(50)\n     created_at   datetime",
        fc="#e8f1fa", fs=8.6)
    box(ax, 54, 48, 42, 34, "risk_metric（风险指标表）\n\nPK  id            bigint\nFK  credit_code   char(18)\n     metric_date   date   [uk: code+date]\n     debt_ratio    decimal(5,2)\n     current_ratio decimal(6,2)\n     net_margin    decimal(5,2)\n     penalty_cnt / lawsuit_cnt  int\n     score_total   decimal(5,2) [idx]\n     rule_version  varchar(10)",
        fc="#eaf5ec", fs=8.6)
    arrow(ax, (48, 58), (54, 58), lw=1.6)
    ax.text(50.5, 61, "FK", fontsize=9, color="#1f3b57")
    ax.text(50, 30, "索引策略：企业名（前缀匹配）、省市区（组合）、分数（范围排序）；\n"
                    "唯一键 uk_code_date 防同一企业同一天重复快照；外键 ON UPDATE CASCADE。",
            ha="center", fontsize=9, color="#1f3b57", linespacing=1.6)
    fig.tight_layout(); fig.savefig(S / "79_图5_逻辑模型.png", dpi=160, facecolor="white")


if __name__ == "__main__":
    fig_layers(); fig_deploy(); fig_storage(); fig_er6(); fig_logic()
    for n in ("75_图1_分层架构.png", "76_图2_部署视图.png", "77_图3_存储选型.png",
              "78_图4_ER图.png", "79_图5_逻辑模型.png"):
        print(n, (S / n).stat().st_size // 1024, "KB")
