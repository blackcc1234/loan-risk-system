# -*- coding: utf-8 -*-
"""任务 7-1 用图：菜单结构图 / 交互流程图 / 主界面线框原型 / 子界面线框原型。"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import rcParams
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False
S = Path(__file__).resolve().parent.parent / "03_截图"

PRIMARY, DARK, LINE, TEXT, GRAY = "#1F5FA9", "#123B6B", "#B9C6D6", "#1B2A3A", "#7A8B9C"


def canvas(w=13, h=7.6):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fc="#E8F1FB", ec=PRIMARY, fs=9.5, bold=False, ls="-", lw=1.3):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.0",
                                linewidth=lw, edgecolor=ec, facecolor=fc, linestyle=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", color=TEXT, linespacing=1.5)


def arrow(ax, p1, p2, color=GRAY, ls="-"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=13,
                                 color=color, lw=1.3, linestyle=ls, shrinkA=2, shrinkB=2))


# ---------------- 图1 菜单结构
def fig_menu():
    fig, ax = canvas(13, 7.2)
    box(ax, 26, 84, 48, 9, "顶部导航栏（一级）", fc="#DCE9F8", fs=11, bold=True)
    items = [("企业查询", 4), ("口径配置", 28), ("查询日志", 52), ("系统管理", 76)]
    for name, x in items:
        box(ax, x, 66, 18, 9, name, fs=10)
        arrow(ax, (50, 84), (x + 9, 75))
    subs = {
        "企业查询": ["搜索首页", "授信画像", "结果导出"],
        "口径配置": ["权重编辑", "版本历史"],
        "查询日志": ["日志列表", "慢查询"],
        "系统管理": ["用户与角色", "数据字典"],
    }
    for name, x in items:
        for i, s in enumerate(subs[name]):
            y = 54 - i * 12
            box(ax, x, 54 - i * 12, 18, 8, s, fc="#F4F7FC", ec=LINE, fs=9)
            if i == 0:
                arrow(ax, (x + 9, 66), (x + 9, 62))
            else:
                arrow(ax, (x + 9, 54 - (i - 1) * 12), (x + 9, 62 - i * 12 + 8 - 8 + (54 - i * 12) - (54 - (i - 1) * 12) + 8), ls="--")
    ax.text(50, 6, "一级菜单 4 项，二级页面 9 个；登录后默认落「企业查询 → 搜索首页」",
            ha="center", fontsize=9, color=GRAY)
    fig.tight_layout(); fig.savefig(S / "95_图1_菜单结构.png", dpi=160, facecolor="white")


# ---------------- 图2 交互流程
def fig_flow():
    fig, ax = canvas(13, 7.2)
    steps = [("输入企业名称/代码", 86), ("点击查询", 74)]
    for t, y in steps:
        box(ax, 34, y, 32, 8, t, fs=9.5)
    arrow(ax, (50, 86), (50, 82))
    # 菱形判断
    ax.add_patch(plt.Polygon([[50, 72], [66, 63], [50, 54], [34, 63]], closed=True,
                             fill=False, edgecolor=PRIMARY, lw=1.4))
    ax.text(50, 63, "命中企业？", ha="center", va="center", fontsize=9.5, color=TEXT)
    arrow(ax, (50, 74), (50, 72))
    box(ax, 68, 58, 28, 10, "结果列表\n（名称/代码/分数/分档）", fc="#EAF5EC", ec="#7FAE8B", fs=9)
    arrow(ax, (66, 63), (68, 63)); ax.text(66.6, 65.5, "是", fontsize=8.5, color=GRAY)
    box(ax, 4, 54, 26, 10, "提示「未找到该企业」\n保留关键词可修改", fc="#FBEAEA", ec="#C98A8A", fs=9)
    arrow(ax, (34, 58), (30, 58), color="#C0392B", ls="--"); ax.text(31, 60, "否", fontsize=8.5, color="#C0392B")
    box(ax, 68, 40, 28, 10, "点击「查看详情」\n→ 授信画像页", fs=9)
    arrow(ax, (82, 58), (82, 50))
    box(ax, 68, 24, 28, 10, "指标卡 + 综合分环形\n+ 基础信息表", fc="#FDF1E3", ec="#D9A066", fs=9)
    arrow(ax, (82, 40), (82, 34))
    box(ax, 68, 8, 28, 10, "导出 PDF / 查看日志", fc="#EAF5EC", ec="#7FAE8B", fs=9)
    arrow(ax, (82, 24), (82, 18))
    box(ax, 4, 20, 26, 22, "全局动作（每页可触发）\n\n· 顶部菜单切换\n· 面包屑返回\n· 日志自动留痕\n· 口径版本提示",
        fc="#F4F7FC", ec=LINE, fs=8.8)
    fig.tight_layout(); fig.savefig(S / "96_图2_交互流程图.png", dpi=160, facecolor="white")


# ---------------- 图3 主界面线框
def wire_frame(ax):
    ax.add_patch(Rectangle((2, 2), 96, 96, fill=False, edgecolor="#666", lw=1.2))
    ax.add_patch(Rectangle((2, 89), 96, 9, facecolor="#EDEDED", edgecolor="#999", lw=1))
    ax.text(6, 93.5, "LOGO", fontsize=8.5, color="#333", va="center")
    for i, m in enumerate(["企业查询", "口径配置", "查询日志", "系统管理"]):
        ax.text(30 + i * 14, 93.5, m, fontsize=7.5, color="#333", va="center", ha="center")
    ax.text(92, 93.5, "用户名", fontsize=7.5, color="#333", va="center", ha="center")


def fig_wire_main():
    fig, ax = canvas(13, 8.2)
    wire_frame(ax)
    ax.add_patch(Rectangle((6, 74), 88, 12, facecolor="#F7F9FC", edgecolor="#BBB", lw=1))
    ax.text(8, 83, "标题：企业授信前尽调查询", fontsize=9, color="#222")
    ax.text(8, 79.5, "副标题：输入企业名称或信用代码，返回指标与评分", fontsize=7.5, color="#666")
    ax.add_patch(Rectangle((8, 75.5), 64, 2.6, facecolor="#fff", edgecolor="#999", lw=1))
    ax.text(9, 76.8, "输入框（占位提示）", fontsize=7, color="#999", va="center")
    ax.add_patch(Rectangle((74, 75.5), 18, 2.6, facecolor="#1F5FA9", edgecolor="#1F5FA9"))
    ax.text(83, 76.8, "查询按钮", fontsize=7.5, color="#fff", ha="center", va="center")

    for i in range(4):
        x = 6 + i * 22.5
        ax.add_patch(Rectangle((x, 62), 20, 9, facecolor="#fff", edgecolor="#CCC", lw=1))
        ax.text(x + 1.5, 68.5, ["已入库企业", "本次命中", "口径版本", "今日查询"][i], fontsize=7, color="#666")
        ax.text(x + 1.5, 64.5, ["4 家", "4 条", "V1.0", "18 次"][i], fontsize=10, color="#111")

    ax.add_patch(Rectangle((6, 22), 88, 37, facecolor="#fff", edgecolor="#CCC", lw=1))
    ax.text(8, 56.4, "结果表格", fontsize=8.5, color="#222")
    ax.plot([8, 92], [53, 53], color="#DDD", lw=1)
    heads = ["企业名称", "信用代码", "区县", "综合分", "分档", "操作"]
    xs = [9, 32, 56, 68, 76, 86]
    for h, x in zip(heads, xs):
        ax.text(x, 54.4, h, fontsize=7, color="#666")
    for r in range(4):
        y = 47 - r * 7
        ax.plot([8, 92], [y - 2.2, y - 2.2], color="#EEE", lw=1)
        for c in range(6):
            ax.add_patch(Rectangle((xs[c] - 1, y - 1.4), 11 if c < 2 else 6, 2.4,
                                   facecolor="#F2F4F7", edgecolor="none"))
        ax.text(xs[5] + 0.2, y - 0.2, "按钮", fontsize=6.5, color="#1F5FA9")

    ax.text(50, 15, "页脚：数据来源说明 · 口径版本", fontsize=7.5, color="#888", ha="center")
    ax.text(7, 87.5, "① 搜索区（首屏完成主任务）", fontsize=7.5, color="#1F5FA9")
    ax.text(56, 60.6, "② 关键指标概览　③ 结果表（20 条/页）", fontsize=7.2, color="#1F5FA9", ha="center")
    fig.tight_layout(); fig.savefig(S / "97_图3_主界面线框.png", dpi=160, facecolor="white")


# ---------------- 图4 子界面线框
def fig_wire_result():
    fig, ax = canvas(13, 8.2)
    wire_frame(ax)
    ax.text(6, 85.5, "面包屑：企业查询 / 企业名称", fontsize=7.5, color="#888")

    ax.add_patch(Rectangle((6, 70), 88, 13, facecolor="#fff", edgecolor="#CCC", lw=1))
    ax.add_patch(Circle((13, 76.5), 5.2, fill=False, edgecolor="#1F5FA9", lw=3))
    ax.text(13, 76.5, "94.2", fontsize=9, color="#111", ha="center", va="center")
    ax.text(13, 73.4, "综合分", fontsize=6.5, color="#888", ha="center")
    ax.text(21, 80, "企业名称（H1）", fontsize=10, color="#111")
    ax.text(21, 76.5, "信用代码 · 省市区 · 行业", fontsize=7.5, color="#666")
    ax.text(21, 73, "分档徽标 · 口径版本 · 指标日期", fontsize=7.5, color="#666")
    ax.add_patch(Rectangle((79, 76), 13, 3, facecolor="#1F5FA9", edgecolor="#1F5FA9"))
    ax.text(85.5, 77.5, "导出 PDF", fontsize=7, color="#fff", ha="center", va="center")

    for i in range(6):
        col, row = i % 4, i // 4
        x, y = 6 + col * 22.5, 54 - row * 12
        ax.add_patch(Rectangle((x, y), 20, 9.5, facecolor="#fff", edgecolor="#CCC", lw=1))
        ax.text(x + 1.5, y + 7, "指标名", fontsize=6.8, color="#666")
        ax.text(x + 1.5, y + 4.2, "数值", fontsize=10.5, color="#2E9E7B")
        ax.text(x + 1.5, y + 1.6, "参考阈值", fontsize=6.2, color="#999")

    ax.add_patch(Rectangle((6, 12), 88, 16, facecolor="#fff", edgecolor="#CCC", lw=1))
    ax.text(8, 25, "企业基础信息表", fontsize=8.5, color="#222")
    heads = ["法定代表人", "注册资本", "成立日期", "登记状态", "所属行业"]
    for i, h in enumerate(heads):
        ax.text(10 + i * 17, 21.5, h, fontsize=6.8, color="#666")
    for i in range(5):
        ax.add_patch(Rectangle((9 + i * 17, 15.5), 13, 2.4, facecolor="#F2F4F7", edgecolor="none"))
    fig.tight_layout(); fig.savefig(S / "98_图4_子界面线框.png", dpi=160, facecolor="white")


if __name__ == "__main__":
    fig_menu(); fig_flow(); fig_wire_main(); fig_wire_result()
    for n in ("95_图1_菜单结构.png", "96_图2_交互流程图.png", "97_图3_主界面线框.png", "98_图4_子界面线框.png"):
        print(n, (S / n).stat().st_size // 1024, "KB")
