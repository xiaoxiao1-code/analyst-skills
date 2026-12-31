#!/usr/bin/env python3
"""Meta 公开财报（2021A-2026E）三张战略分析图：年度规模与日活、15 季度量价拆解、区域与利润率双栏。

全部数字取自 Meta Platforms, Inc. SEC Form 10-K / 10-Q 与官方业绩会公开披露。
默认输出 3,360 x 1,860 px（11.2 x 6.2 英寸，300 DPI）PNG 图表。
"""
from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.font_manager import FontProperties
from matplotlib.ft2font import FT2Font
from matplotlib.patches import FancyBboxPatch
from PIL import Image

plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["text.parse_math"] = False

C_GREEN = "#177B57"
C_GREEN_L = "#5BAD82"
C_BRIGHT_G = "#5CCA83"
C_BLUE = "#0070C0"
C_BLUE_L = "#6BA3D6"
C_SKY = "#BFE4FF"
C_ORANGE = "#FF6600"
C_RED = "#C00000"
C_BLACK = "#000000"
C_DARK = "#1F2329"
C_GRAY = "#595959"
C_BG_GRAY = "#F2F2F2"
C_BG_GREEN = "#DEEEE6"
C_BG_BLUE = "#EBF5FB"
C_BG_YELLOW = "#FFF2CC"

FIGSIZE = (11.2, 6.2)
DPI = 300


def resolve_fonts(font_dir: Path | None = None) -> dict[str, FontProperties]:
    """跨平台查找中文黑体（优先思源黑体，其次 Noto / 微软雅黑 / 苹方）。"""
    search_dirs = []
    if font_dir:
        search_dirs.append(Path(font_dir))
    user_fonts = Path.home() / "Library/Fonts"
    if user_fonts.is_dir():
        search_dirs.append(user_fonts)
    for d in search_dirs:
        if d.is_dir():
            for p in d.iterdir():
                if p.is_file() and p.suffix.lower() in (".ttf", ".otf", ".ttc"):
                    try:
                        fm.fontManager.addfont(str(p))
                    except Exception:
                        pass
            direct = {
                "regular": d / "SourceHanSansCN-Regular.ttf",
                "medium": d / "SourceHanSansCN-Medium.ttf",
                "bold": d / "SourceHanSansCN-Bold.ttf",
            }
            if all(p.is_file() for p in direct.values()):
                return {k: FontProperties(fname=str(v)) for k, v in direct.items()}

    for family in [
        "Source Han Sans CN", "Source Han Sans SC", "Noto Sans CJK SC",
        "Noto Sans SC", "Microsoft YaHei", "PingFang SC", "SimHei",
    ]:
        found = {}
        for weight in ("regular", "medium", "bold"):
            try:
                prop = fm.FontProperties(family=[family], weight=weight)
                found[weight] = fm.findfont(prop, fallback_to_default=False)
            except ValueError:
                break
        if len(found) == 3 and FT2Font(found["bold"]).get_char_index(ord("广")):
            return {k: FontProperties(fname=v) for k, v in found.items()}
    raise RuntimeError("缺少中文字体，请安装思源黑体或通过 --font-dir 传入字体目录")


def fp(base: FontProperties, size: float) -> FontProperties:
    p = base.copy()
    p.set_size(size)
    return p


def draw_header_and_footer(fig, fonts, title, unit_text, footnote, badge=None):
    fig.patch.set_facecolor("#FFFFFF")
    fig.text(0.04, 0.952, title, fontproperties=fp(fonts["bold"], 14.2), color=C_BLACK, va="top")
    line_ax = fig.add_axes([0.04, 0.896, 0.92, 0.004])
    line_ax.axis("off")
    line_ax.axhline(0.5, color=C_BLACK, linewidth=2.2)
    fig.text(0.04, 0.880, unit_text, fontproperties=fp(fonts["regular"], 9.3), color=C_DARK, va="top")
    if badge:
        fig.text(
            0.96, 0.880, badge,
            fontproperties=fp(fonts["medium"], 8.8), color=C_GREEN, va="top", ha="right",
            bbox=dict(boxstyle="round,pad=0.30", facecolor=C_BG_GREEN, edgecolor=C_GREEN, linewidth=0.9),
        )
    fig.text(0.04, 0.018, footnote, fontproperties=fp(fonts["regular"], 8.0), color=C_GRAY, va="bottom", linespacing=1.35)


def chart1_revenue(out_dir: Path, fonts: dict[str, FontProperties]) -> Path:
    years = ["2021A", "2022A", "2023A", "2024A", "2025A", "2026E"]
    # 全部取自 Meta SEC Form 10-K / 10-Q；26Q4E 按 Q4 总营收指引中值 $74.5B x 26Q3 广告占比 97.6% 折算
    q1_q3 = np.array([82.30, 82.39, 93.21, 113.85, 138.07, 177.46])
    q4 = np.array([32.64, 31.25, 38.74, 46.78, 58.11, 72.74])
    total = q1_q3 + q4
    yoy = np.array([36.6, -1.1, 16.1, 21.7, 22.1, 27.5])
    dap = ["28.2 亿", "29.6 亿", "31.9 亿", "33.5 亿", "35.8 亿", "36.4 亿"]

    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    draw_header_and_footer(
        fig,
        fonts,
        "Meta 广告收入连续加速，2026E 突破 2,500 亿美元，应用家族日活达 36.4 亿",
        "单位：十亿美元（$B）｜柱体拆分为 Q1-Q3 实绩与 Q4 旺季（虚线块为指引折算），顶部折线为同比（%）",
        "注：① 2021A-2025A 及 2026Q1-Q3 广告收入、应用家族日活（DAP）均取自 Meta SEC Form 10-K / 10-Q；\n"
        "② 2026E 按 Q1-Q3 实绩 $177.5B 加 Q4 官方总营收指引中值（$74.5B）按 26Q3 广告占比 97.6% 折算；③ 日活为当年 12 月均值，2026E 栏标示 26Q3 均值。",
        badge="23-26E CAGR +23.8%",
    )

    ax = fig.add_axes([0.085, 0.178, 0.865, 0.545])
    ax.set_facecolor("#FFFFFF")
    x = np.arange(len(years))
    w = 0.50

    for i in range(len(years)):
        is_est_q4 = i == 5
        ax.bar(x[i], q1_q3[i], width=w, color=C_GREEN, edgecolor="none", zorder=3)
        ax.bar(
            x[i], q4[i], width=w, bottom=q1_q3[i],
            color=C_BLUE_L if is_est_q4 else C_BLUE,
            edgecolor=C_BLACK if is_est_q4 else "none",
            linestyle="--" if is_est_q4 else "-",
            linewidth=0.9 if is_est_q4 else 0.0,
            zorder=3,
        )

        q13_pct = q1_q3[i] / total[i] * 100
        q4_pct = q4[i] / total[i] * 100
        ax.text(x[i], q1_q3[i] / 2, f"{q1_q3[i]:.1f}\n({q13_pct:.0f}%)", ha="center", va="center",
                fontproperties=fp(fonts["medium"], 8.6), color="#FFFFFF", zorder=4)
        ax.text(x[i], q1_q3[i] + q4[i] / 2, f"{q4[i]:.1f}\n({q4_pct:.0f}%)", ha="center", va="center",
                fontproperties=fp(fonts["medium"], 8.4), color="#FFFFFF", zorder=4)
        ax.text(x[i], total[i] + 6, f"{total[i]:.1f}", ha="center", va="bottom",
                fontproperties=fp(fonts["bold"], 10.4), color=C_BLACK, zorder=5)

    pill_y = 296
    ax.text(-0.56, pill_y, "应用日活", ha="right", va="center", fontproperties=fp(fonts["medium"], 8.6), color=C_DARK)
    for i, s in enumerate(dap):
        ax.text(
            x[i], pill_y, s, ha="center", va="center",
            fontproperties=fp(fonts["medium"], 8.6), color=C_BLACK,
            bbox=dict(boxstyle="round,pad=0.26", facecolor="#FFFFFF", edgecolor=C_GRAY, linestyle="--", linewidth=0.9),
            zorder=5,
        )

    ax.set_ylim(0, 324)
    ax.set_xlim(-0.85, len(years) - 0.35)
    ax.set_xticks(x)
    ax.set_xticklabels(years, fontproperties=fp(fonts["medium"], 10.0), color=C_BLACK)
    ax.tick_params(axis="x", length=0, pad=7)
    ax.yaxis.set_visible(False)
    for sp in ("top", "left", "right"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(C_BLACK)
    ax.spines["bottom"].set_linewidth(1.0)

    ax2 = fig.add_axes([0.085, 0.735, 0.865, 0.115])
    ax2.patch.set_alpha(0.0)
    ax2.set_xlim(-0.85, len(years) - 0.35)
    ax2.set_ylim(-14, 60)
    ax2.axhline(0, color="#D9D9D9", linewidth=0.8, linestyle="--", zorder=1)
    ax2.plot(x[:5], yoy[:5], color=C_ORANGE, linewidth=2.2, marker="o", markersize=5.2, zorder=4)
    ax2.plot(x[4:], yoy[4:], color=C_ORANGE, linewidth=2.2, linestyle="--", marker="o", markersize=5.2, zorder=4)
    ax2.text(-0.56, 18, "广告 YoY", ha="right", va="center", fontproperties=fp(fonts["medium"], 8.6), color=C_ORANGE)
    for i, val in enumerate(yoy):
        col = C_RED if val < 0 else C_ORANGE
        y_off = 9 if val < 0 else 7
        ax2.text(x[i], val + y_off, f"{val:+.1f}%", ha="center", va="bottom",
                 fontproperties=fp(fonts["bold"], 8.8), color=col, zorder=5)
    ax2.axis("off")

    leg_ax = fig.add_axes([0.085, 0.095, 0.865, 0.036])
    leg_ax.axis("off")
    handles = [
        plt.Rectangle((0, 0), 1, 1, facecolor=C_GREEN, label="Q1-Q3 实绩广告收入"),
        plt.Rectangle((0, 0), 1, 1, facecolor=C_BLUE, label="Q4 旺季实绩（26Q4 为指引折算）"),
        plt.Line2D([0], [0], color=C_ORANGE, lw=2.2, marker="o", ms=5, label="广告收入同比（%）"),
    ]
    leg_ax.legend(handles=handles, loc="center", ncol=3, frameon=False, prop=fp(fonts["regular"], 9.0))

    out_path = out_dir / "01_meta_ad_revenue_2021_2026E.png"
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)
    return out_path


def chart2_volume_price(out_dir: Path, fonts: dict[str, FontProperties]) -> Path:
    quarters = [
        "23Q1", "23Q2", "23Q3", "23Q4",
        "24Q1", "24Q2", "24Q3", "24Q4",
        "25Q1", "25Q2", "25Q3", "25Q4",
        "26Q1", "26Q2", "26Q3",
    ]
    ad_rev = np.array([28.1, 31.5, 33.6, 38.7, 35.6, 38.3, 39.9, 46.8, 41.4, 46.6, 50.1, 58.1, 55.0, 59.4, 63.1])
    imp_yoy = np.array([26, 34, 31, 21, 20, 10, 7, 6, 5, 11, 14, 18, 19, 14, 10])
    prc_yoy = np.array([-17, -16, -6, 2, 6, 10, 11, 14, 10, 4, 6, 6, 12, 12, 14])

    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    draw_header_and_footer(
        fig,
        fonts,
        "23Q1-26Q3 量价拆解：23 年靠短视频扩量、24 年单价转正，25Q2 起连续六个季度量价同涨",
        "左轴：季度广告收入（$B，浅蓝柱）｜右轴：展示量与单次展示均价同比增速（%，折线）",
        "注：① 数据取自 Meta 2023Q1-2026Q3 官方财报（核心社交应用全球合并）；\n"
        "② 23Q4 单次展示均价同比首次转正，25Q2 起连续六个季度展示量与均价同步正增长；量价仅拆解数字构成，背后叠加时长增长、算法升级与竞价回暖。",
        badge="26Q3：量 +10% x 价 +14%",
    )

    ax = fig.add_axes([0.068, 0.175, 0.865, 0.645])
    ax.set_facecolor("#FFFFFF")
    x = np.arange(len(quarters))

    ax.axvspan(-0.5, 3.5, color=C_BG_GRAY, alpha=0.55, zorder=0)
    ax.axvspan(3.5, 7.5, color=C_BG_BLUE, alpha=0.55, zorder=0)
    ax.axvspan(7.5, 14.5, color=C_BG_GREEN, alpha=0.45, zorder=0)

    ax.bar(x, ad_rev, width=0.54, color=C_SKY, edgecolor="#8FBCE6", linewidth=0.7, zorder=2, label="季度广告收入（$B，左轴）")
    for i, val in enumerate(ad_rev):
        ax.text(x[i], 2.5, f"{val:.1f}", ha="center", va="bottom", fontproperties=fp(fonts["regular"], 7.8), color=C_DARK, zorder=3)

    ax.set_ylim(0, 128)
    ax.set_xlim(-0.6, len(quarters) - 0.4)
    ax.set_xticks(x)
    ax.set_xticklabels(quarters, fontproperties=fp(fonts["medium"], 8.9), color=C_BLACK)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_ylabel("季度广告收入（$B）", fontproperties=fp(fonts["medium"], 9.0), color=C_BLUE)
    ax.tick_params(axis="y", labelsize=8.5, colors=C_GRAY)
    ax.spines["top"].set_visible(False)
    ax.spines["left"].set_color("#CCCCCC")
    ax.spines["bottom"].set_color(C_BLACK)
    ax.spines["bottom"].set_linewidth(1.0)

    ax2 = ax.twinx()
    ax2.axhline(0, color=C_GRAY, linewidth=0.9, linestyle="--", zorder=2)
    ax2.plot(x, imp_yoy, color=C_GREEN, linewidth=2.3, marker="o", markersize=5.4, zorder=4, label="广告展示量 YoY（右轴）")
    ax2.plot(x, prc_yoy, color=C_ORANGE, linewidth=2.3, marker="s", markersize=5.0, zorder=4, label="单次展示均价 YoY（右轴）")

    halo = dict(facecolor="#FFFFFF", alpha=0.82, edgecolor="none", pad=0.8)
    for i in range(len(quarters)):
        iv, pv = imp_yoy[i], prc_yoy[i]
        if i in (6, 7, 8, 14):
            iy_off, iva = (-3.8 if i == 8 else -2.8), "top"
        else:
            iy_off, iva = 2.5, "bottom"
        ax2.text(x[i], iv + iy_off, f"{iv:+d}%", ha="center", va=iva,
                 fontproperties=fp(fonts["bold"], 8.2), color=C_GREEN,
                 bbox=halo if i in (7, 8) else None, zorder=5)

        p_col = C_RED if pv < 0 else C_ORANGE
        if i in (6, 7, 8, 14):
            py_off, pva = 2.5, "bottom"
        elif i == 9:
            py_off, pva = -5.4, "top"
        elif i == 3:
            py_off, pva = -3.6, "top"
        elif pv < 0:
            py_off, pva = -3.0, "top"
        else:
            py_off, pva = -3.4, "top"
        ax2.text(x[i], pv + py_off, f"{pv:+d}%", ha="center", va=pva,
                 fontproperties=fp(fonts["bold"], 8.2), color=p_col,
                 bbox=halo if i in (3, 9, 10, 11) else None, zorder=5)

    ax2.text(1.5, 44.5, "2023：Reels 扩量，单价承压", ha="center", va="center",
             fontproperties=fp(fonts["bold"], 9.0), color=C_DARK)
    ax2.text(5.5, 44.5, "2024：展示量趋稳，单价回升", ha="center", va="center",
             fontproperties=fp(fonts["bold"], 9.0), color=C_BLUE)
    ax2.text(11.0, 44.5, "25Q2-26Q3：展示量与均价同步增长", ha="center", va="center",
             fontproperties=fp(fonts["bold"], 9.0), color=C_GREEN)

    ax2.set_ylim(-26, 49)
    ax2.set_ylabel("同比增速（%）", fontproperties=fp(fonts["medium"], 9.0), color=C_BLACK)
    ax2.tick_params(axis="y", labelsize=8.5, colors=C_GRAY)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_color("#CCCCCC")

    leg_ax = fig.add_axes([0.068, 0.095, 0.865, 0.036])
    leg_ax.axis("off")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    leg_ax.legend(h1 + h2, l1 + l2, loc="center", ncol=3, frameon=False, prop=fp(fonts["regular"], 9.0))

    out_path = out_dir / "02_meta_volume_price_quarterly.png"
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)
    return out_path


def chart3_region_and_margin(out_dir: Path, fonts: dict[str, FontProperties]) -> Path:
    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    draw_header_and_footer(
        fig,
        fonts,
        "北美占 39%、亚太稳居第二；26Q3 算力折旧拉低利润率，Advantage+ 年化超 750 亿美元",
        "左图：分区域总营收（$B）｜右图：经营利润率（%）与核心产品年化规模",
        "注：① 左图按客户账单地统计，广告占 97.6%-97.9%，亚太含跨境广告主；② 集团整体利润率低于核心社交应用，主因 Reality Labs 硬件研发（VR 头显与 AI 眼镜）年亏损超百亿美元；\n"
        "③ 26Q3 核心社交应用（42.1%）与集团整体（35.4%）利润率均已剔除 $98.9 亿一次性诉讼计提（账面分别 26.7% 与 20.1%），年化规模取自 2024-2026 官方业绩会。",
    )

    ax1 = fig.add_axes([0.05, 0.165, 0.415, 0.615])
    ax1.set_facecolor("#FFFFFF")
    yrs = ["2023A", "2024A", "2025A"]
    usca = np.array([52.89, 63.21, 78.87])
    apac = np.array([36.15, 45.01, 53.82])
    eur = np.array([31.21, 38.36, 46.57])
    row = np.array([14.65, 17.92, 21.71])
    tot = usca + apac + eur + row

    x = np.arange(len(yrs))
    w = 0.52
    ax1.bar(x, usca, width=w, color=C_GREEN)
    ax1.bar(x, apac, width=w, bottom=usca, color=C_BLUE)
    ax1.bar(x, eur, width=w, bottom=usca + apac, color=C_BRIGHT_G)
    ax1.bar(x, row, width=w, bottom=usca + apac + eur, color=C_SKY)

    for i in range(len(yrs)):
        ax1.text(x[i], usca[i] / 2, f"{usca[i]:.1f}\n({usca[i]/tot[i]*100:.0f}%)", ha="center", va="center",
                 fontproperties=fp(fonts["medium"], 8.2), color="#FFFFFF")
        ax1.text(x[i], usca[i] + apac[i] / 2, f"{apac[i]:.1f}\n({apac[i]/tot[i]*100:.0f}%)", ha="center", va="center",
                 fontproperties=fp(fonts["medium"], 8.2), color="#FFFFFF")
        ax1.text(x[i], usca[i] + apac[i] + eur[i] / 2, f"{eur[i]:.1f}\n({eur[i]/tot[i]*100:.0f}%)", ha="center", va="center",
                 fontproperties=fp(fonts["medium"], 8.2), color=C_BLACK)
        ax1.text(x[i], usca[i] + apac[i] + eur[i] + row[i] / 2, f"{row[i]:.1f}", ha="center", va="center",
                 fontproperties=fp(fonts["medium"], 7.8), color=C_BLACK)
        ax1.text(x[i], tot[i] + 4.5, f"{tot[i]:.1f}", ha="center", va="bottom",
                 fontproperties=fp(fonts["bold"], 10.0), color=C_BLACK)

    cagrs = [
        (usca[2] / 2, "美国与加拿大\n+22.1%", C_GREEN),
        (usca[2] + apac[2] / 2, "亚太（含跨境）\n+22.0%", C_BLUE),
        (usca[2] + apac[2] + eur[2] / 2, "欧洲\n+22.2%", C_GREEN),
        (usca[2] + apac[2] + eur[2] + row[2] / 2, "其他地区\n+21.7%", C_GRAY),
    ]
    ax1.text(2.40, 222, "23-25 CAGR", ha="left", va="bottom", fontproperties=fp(fonts["bold"], 8.4), color=C_DARK)
    for cy, txt, col in cagrs:
        ax1.text(2.40, cy, txt, ha="left", va="center", fontproperties=fp(fonts["medium"], 8.1), color=col)

    ax1.set_title("分区域营收结构（$B）", fontproperties=fp(fonts["bold"], 10.8), color=C_BLACK, loc="left", pad=8)
    ax1.set_xlim(-0.5, 3.35)
    ax1.set_ylim(0, 238)
    ax1.set_xticks(x)
    ax1.set_xticklabels(yrs, fontproperties=fp(fonts["medium"], 9.6), color=C_BLACK)
    ax1.tick_params(axis="x", length=0, pad=6)
    ax1.yaxis.set_visible(False)
    for sp in ("top", "left", "right"):
        ax1.spines[sp].set_visible(False)
    ax1.spines["bottom"].set_color(C_BLACK)
    ax1.spines["bottom"].set_linewidth(1.0)

    ax2 = fig.add_axes([0.535, 0.445, 0.425, 0.335])
    ax2.set_facecolor("#FFFFFF")
    m_labels = ["2023A", "2024A", "2025A", "26Q3\n（经调整）"]
    foa_m = [47.3, 53.7, 51.6, 42.1]
    con_m = [35.0, 42.0, 41.0, 35.4]
    mx = np.arange(len(m_labels))
    mw = 0.34

    for i in range(4):
        ax2.bar(mx[i] - mw / 2, foa_m[i], width=mw, color=C_GREEN, label="核心社交应用" if i == 0 else "")
        ax2.text(mx[i] - mw / 2, foa_m[i] + 1.8, f"{foa_m[i]:.1f}%", ha="center", va="bottom",
                 fontproperties=fp(fonts["bold"], 8.4), color=C_GREEN)
    for i in range(4):
        pos = mx[i] + mw / 2
        ax2.bar(pos, con_m[i], width=mw, color=C_BLUE, label="集团整体（含硬件研发亏损）" if i == 0 else "")
        ax2.text(pos, con_m[i] + 1.8, f"{con_m[i]:.1f}%", ha="center", va="bottom",
                 fontproperties=fp(fonts["bold"], 8.4), color=C_BLUE)

    ax2.set_title("经营利润率（%）", fontproperties=fp(fonts["bold"], 10.8), color=C_BLACK, loc="left", pad=8)
    ax2.set_ylim(0, 74)
    ax2.set_xticks(mx)
    ax2.set_xticklabels(m_labels, fontproperties=fp(fonts["medium"], 8.9), color=C_BLACK)
    ax2.tick_params(axis="x", length=0, pad=5)
    ax2.yaxis.set_visible(False)
    for sp in ("top", "left", "right"):
        ax2.spines[sp].set_visible(False)
    ax2.spines["bottom"].set_color(C_BLACK)
    ax2.spines["bottom"].set_linewidth(1.0)
    ax2.legend(loc="upper right", frameon=False, ncol=2, prop=fp(fonts["regular"], 8.2))

    ax3 = fig.add_axes([0.535, 0.145, 0.425, 0.225])
    ax3.set_facecolor("#FFFFFF")
    ax3.axis("off")
    rect = FancyBboxPatch((0.0, 0.02), 1.0, 0.96, boxstyle="round,pad=0.0,rounding_size=0.04",
                          facecolor=C_BG_YELLOW, edgecolor="none")
    ax3.add_patch(rect)
    ax3.text(0.04, 0.83, "核心产品商业化年化规模（官方业绩会披露）", fontproperties=fp(fonts["bold"], 9.2), color=C_BLACK, va="center")
    ax3.text(0.04, 0.58, "• Advantage+：$20B（24末）→ $60B（25末）→ $75B+（26年）",
             fontproperties=fp(fonts["medium"], 8.1), color=C_DARK, va="center")
    ax3.text(0.04, 0.37, "• 创作者合投 Partnership Ads：26Q3 年化 $15B，YoY +97%",
             fontproperties=fp(fonts["medium"], 8.1), color=C_DARK, va="center")
    ax3.text(0.04, 0.16, "• Threads 月活超越 X（时长 +20%+）；旗下应用日活 36.4 亿（YoY +3%）",
             fontproperties=fp(fonts["medium"], 8.1), color=C_DARK, va="center")
    ax3.set_xlim(0, 1)
    ax3.set_ylim(0, 1)

    out_path = out_dir / "03_meta_region_and_margin.png"
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)
    return out_path


def main():
    ap = argparse.ArgumentParser(description="生成 Meta 公开财报三张分析图")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "figures")
    ap.add_argument("--font-dir", type=Path, default=None)
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    fonts = resolve_fonts(args.font_dir)
    paths = [
        chart1_revenue(args.out, fonts),
        chart2_volume_price(args.out, fonts),
        chart3_region_and_margin(args.out, fonts),
    ]
    sizes = {}
    for p in paths:
        with Image.open(p) as im:
            sizes[p.name] = im.size
    print("Generated charts:", sizes)
    assert len(set(sizes.values())) == 1, f"Chart sizes mismatch: {sizes}"


if __name__ == "__main__":
    main()
