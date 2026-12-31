#!/usr/bin/env python3
"""横向咨询风产品演进矩阵单页渲染器 + Meta 7 条广告产品线示例（3,360 x 1,860 px，300 DPI）。"""
from __future__ import annotations

import argparse
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image

from meta_charts import resolve_fonts, fp

plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["text.parse_math"] = False

C_BLACK = "#111111"
C_DARK = "#1A1A1A"
C_GRAY = "#444444"
C_FOOT = "#595959"
C_GREEN = "#1D7A56"
C_BLUE = "#245BDB"
C_ORANGE = "#E8710A"
C_BG_GREEN = "#ECF6F1"
C_BG_BLUE = "#EEF3FC"
C_BG_ORANGE = "#FEF4EB"
C_HDR_BG = "#EEF1F5"
C_BORDER = "#DDE3EB"

FIGSIZE = (11.2, 6.2)
DPI = 300


def render_horizontal_matrix_slide(
    out_path: Path,
    fonts,
    title,
    subtitle,
    badge_text,
    col_headers,
    tiers,
    footnote,
    badge_color=C_GREEN,
    badge_bg=C_BG_GREEN,
    col_widths=(0.056, 0.228, 0.214, 0.220),
):
    """渲染统一咨询风横向产品矩阵页（3,360 x 1,860 px）。"""
    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    fig.patch.set_facecolor("#FFFFFF")

    fig.text(0.04, 0.952, title, fontproperties=fp(fonts["bold"], 14.0), color=C_BLACK, va="top")
    line_ax = fig.add_axes([0.04, 0.896, 0.92, 0.004])
    line_ax.axis("off")
    line_ax.axhline(0.5, color=C_BLACK, linewidth=2.2)

    fig.text(0.04, 0.880, subtitle, fontproperties=fp(fonts["regular"], 8.9), color=C_DARK, va="top")
    if badge_text:
        fig.text(
            0.96, 0.880, badge_text,
            fontproperties=fp(fonts["medium"], 8.5), color=badge_color, va="top", ha="right",
            bbox=dict(boxstyle="round,pad=0.30", facecolor=badge_bg, edgecolor=badge_color, linewidth=0.9),
        )

    ax = fig.add_axes([0.04, 0.062, 0.92, 0.770])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    gap_x = 0.008
    w_spine, w_prod, w_c1, w_c2 = col_widths
    w_c3 = 1.0 - (w_spine + w_prod + w_c1 + w_c2 + 4 * gap_x)

    x_spine = 0.0
    x_prod = x_spine + w_spine + gap_x
    x_c1 = x_prod + w_prod + gap_x
    x_c2 = x_c1 + w_c1 + gap_x
    x_c3 = x_c2 + w_c2 + gap_x

    n_rows = sum(len(t[3]) for t in tiers)
    hdr_h = 0.056 if n_rows >= 7 else 0.062
    hdr_y = 1.0 - hdr_h
    headers = [
        (x_spine, w_spine + gap_x + w_prod, col_headers[0]),
        (x_c1, w_c1, col_headers[1]),
        (x_c2, w_c2, col_headers[2]),
        (x_c3, w_c3, col_headers[3]),
    ]
    for hx, hw, htxt in headers:
        ax.add_patch(FancyBboxPatch(
            (hx, hdr_y), hw, hdr_h,
            boxstyle="round,pad=0.0,rounding_size=0.006",
            facecolor=C_HDR_BG, edgecolor="#D4DCE6", linewidth=0.8, zorder=2
        ))
        ax.text(
            hx + hw / 2.0, hdr_y + hdr_h / 2.0, htxt,
            fontproperties=fp(fonts["bold"], 9.0), color=C_BLACK,
            va="center", ha="center", zorder=3
        )

    if n_rows >= 7:
        row_gap, tier_gap = 0.008, 0.016
        fs_prod, fs_sub, fs_badge = 8.7, 7.2, 6.9
        fs_hl, fs_det = 8.2, 7.4
        pad_top, off_sub, off_det, pad_bot = 0.013, 0.047, 0.049, 0.011
        ls_det = 1.34
    elif n_rows == 6:
        row_gap, tier_gap = 0.010, 0.020
        fs_prod, fs_sub, fs_badge = 9.1, 7.5, 7.2
        fs_hl, fs_det = 8.6, 7.7
        pad_top, off_sub, off_det, pad_bot = 0.017, 0.056, 0.057, 0.015
        ls_det = 1.40
    elif n_rows == 5:
        row_gap, tier_gap = 0.012, 0.024
        fs_prod, fs_sub, fs_badge = 9.5, 7.8, 7.5
        fs_hl, fs_det = 9.0, 8.1
        pad_top, off_sub, off_det, pad_bot = 0.022, 0.068, 0.067, 0.018
        ls_det = 1.45
    else:
        row_gap, tier_gap = 0.015, 0.028
        fs_prod, fs_sub, fs_badge = 10.0, 8.1, 7.8
        fs_hl, fs_det = 9.4, 8.4
        pad_top, off_sub, off_det, pad_bot = 0.028, 0.082, 0.078, 0.022
        ls_det = 1.50

    top_y = hdr_y - 0.014
    n_within = sum(len(t[3]) - 1 for t in tiers)
    n_between = len(tiers) - 1
    row_h = (top_y - n_within * row_gap - n_between * tier_gap) / n_rows

    curr_top = top_y
    for t_label, ac, bg, rows in tiers:
        n_t = len(rows)
        tier_h = n_t * row_h + (n_t - 1) * row_gap
        tier_bottom = curr_top - tier_h

        ax.add_patch(FancyBboxPatch(
            (x_spine, tier_bottom), w_spine, tier_h,
            boxstyle="round,pad=0.0,rounding_size=0.008",
            facecolor=ac, edgecolor="none", zorder=2
        ))
        ax.text(
            x_spine + w_spine / 2.0, tier_bottom + tier_h / 2.0, t_label,
            fontproperties=fp(fonts["bold"], 8.4 if n_rows >= 7 else 8.7), color="#FFFFFF",
            va="center", ha="center", linespacing=1.32, zorder=3
        )

        for r_i, (pname, psub, badge, c1, c2, c3) in enumerate(rows):
            ry = curr_top - (r_i + 1) * row_h - r_i * row_gap

            ax.add_patch(FancyBboxPatch(
                (x_prod, ry), w_prod, row_h,
                boxstyle="round,pad=0.0,rounding_size=0.007",
                facecolor=bg, edgecolor=ac, linewidth=0.85, zorder=2
            ))
            ax.text(
                x_prod + 0.010, ry + row_h - pad_top, pname,
                fontproperties=fp(fonts["bold"], fs_prod), color=C_BLACK,
                va="top", ha="left", zorder=4
            )
            ax.text(
                x_prod + 0.010, ry + row_h - off_sub, psub,
                fontproperties=fp(fonts["medium"], fs_sub), color=C_GRAY,
                va="top", ha="left", zorder=4
            )
            ax.text(
                x_prod + 0.010, ry + pad_bot, badge,
                fontproperties=fp(fonts["medium"], fs_badge), color=ac,
                va="bottom", ha="left",
                bbox=dict(boxstyle="round,pad=0.16", facecolor="#FFFFFF", edgecolor=ac, linewidth=0.75),
                zorder=4
            )

            for cx, cw, (hl, detail) in [(x_c1, w_c1, c1), (x_c2, w_c2, c2), (x_c3, w_c3, c3)]:
                ax.add_patch(FancyBboxPatch(
                    (cx, ry), cw, row_h,
                    boxstyle="round,pad=0.0,rounding_size=0.007",
                    facecolor="#FFFFFF", edgecolor=C_BORDER, linewidth=0.8, zorder=2
                ))
                ax.text(
                    cx + 0.010, ry + row_h - pad_top, hl,
                    fontproperties=fp(fonts["bold"], fs_hl), color=ac,
                    va="top", ha="left", zorder=4
                )
                ax.text(
                    cx + 0.010, ry + row_h - off_det, detail,
                    fontproperties=fp(fonts["medium"], fs_det), color=C_DARK,
                    va="top", ha="left", linespacing=ls_det, zorder=4
                )

        curr_top = tier_bottom - tier_gap

    if footnote:
        fig.text(0.04, 0.016, footnote, fontproperties=fp(fonts["regular"], 7.9), color=C_FOOT, va="bottom")

    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)
    with Image.open(out_path) as im:
        print(f"Saved {out_path.name}: {im.size}")
        assert im.size == (3360, 1860), f"Unexpected size {im.size}"
    return out_path


def make_meta_product_slide(out_dir: Path, fonts) -> Path:
    tiers = [
        ("01\n全自动\n效果", C_GREEN, C_BG_GREEN, [
            ("Advantage+ 电商", "独立站电商全自动投放", "核心主力",
             ("独立站、品牌零售", "覆盖 FB、IG、Reels\n站外电商转化主力"),
             ("按投产比自动出价", "系统自动找高价值买家，\n减少人工搭建计划"),
             ("恢复多计划、人群加价", "早期单计划不可控；25-26 恢复\n老客预算上限、按人群加价")),
            ("Advantage+ 商品目录", "多 SKU 商品自动投广告", "动态商品主力",
             ("多 SKU 电商、酒旅、汽车", "FB、IG 信息流动态商品卡，\n适合货盘大、库存常变客户"),
             ("按商品库自动配图出价", "自动拓展新客，并召回\n浏览商品未下单用户"),
             ("白底图升为 AI 场景视频", "26 年自动换生活场景背景，\n静图转短视频、按人定制")),
            ("Advantage+ 线索", "表单、官网留资自动投放", "表单 / 官网为主",
             ("教育、金融、本地、汽车", "覆盖站内表单、官网留资，\n也可复选跳转私信"),
             ("筛高意向线索、回传成交", "对接企业 CRM 回传成交，\n避免只来低意向假线索"),
             ("打通服务端回传、表单筛题", "25-26 告别纯手动建表，\n自动压低低意向人群曝光")),
            ("Advantage+ 应用", "海外应用全自动获客", "iOS 付费恢复",
             ("出海游戏、工具、泛娱乐", "覆盖 FB、IG 及广告联盟，\n面向多国规模化获客"),
             ("按安装、付费价值出价", "支持多国宽投，自动识别\n高付费潜力新用户"),
             ("重回苹果端后置付费优化", "借苹果新版归因、本地统计，\n走出隐私政策冲击恢复稳定")),
        ]),
        ("02\n增量\n赛道", C_BLUE, C_BG_BLUE, [
            ("私信广告（配 AI 客服）", "点广告直达聊天窗口成交", "年化 $10B+ 赛道",
             ("WhatsApp / Messenger", "新兴市场电商、本地服务、\n习惯聊单询价的线索行业"),
             ("聊天窗内直接成交、留资", "内置 24 小时 AI 客服回复，\n解决商家无人应答痛点"),
             ("规则回复升级为 AI 导购", "新增网页跳私信、状态栏位，\n美国市场收入增速超 50%")),
            ("创作者合投广告", "借达人账号原样投放", "年化 $15B | +97%",
             ("FB / IG 达人账号版位", "美妆、服饰、快消大品牌，\n依赖口碑背书提升转化"),
             ("借达人内容带品牌、转化", "用达人账号原样展示，\n比普通硬广更易获点击"),
             ("告别繁琐授权，增速 97%", "25-26 并入全自动投放，支持\n双头像展示、品牌单独看数据")),
        ]),
        ("03\n品牌\n合约", C_ORANGE, C_BG_ORANGE, [
            ("合约品牌大节点独占", "大促保量、独占曝光包", "保量合约位",
             ("开屏首刷 + Reels 热点", "快消、汽车、奢侈品、影视，\n新品上市和大促集中造势"),
             ("固定单价、保量、控频次", "按人群属性和热门内容包，\n锁定大节点集中曝光"),
             ("26 年 10 月推 4 款独占位", "新增首屏独占与 Reels 热点位，\n覆盖大促与新品集中造势")),
        ]),
    ]
    return render_horizontal_matrix_slide(
        out_path=out_dir / "04_meta_product_matrix_slide.png",
        fonts=fonts,
        title="Meta 核心广告产品矩阵：Advantage+ 占比超 30%，私信、达人合投贡献高增速",
        subtitle="七条产品线，逐行对照主力场景、核心作用、四年演进",
        badge_text="Advantage+ 年化 $75B+",
        col_headers=("梯队 / 产品线", "主力场景", "核心作用", "23-26 演进"),
        tiers=tiers,
        footnote="注：产品年化规模与增速取自 Meta 2024-2026 官方业绩会及公开产品文档；除合约品牌按千次曝光保量外，其余六条主力线均按转化竞价。",
        badge_color=C_GREEN,
        badge_bg=C_BG_GREEN,
        col_widths=(0.056, 0.228, 0.214, 0.218),
    )


def main():
    ap = argparse.ArgumentParser(description="生成 Meta 核心广告产品矩阵图")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "figures")
    ap.add_argument("--font-dir", type=Path, default=None)
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    fonts = resolve_fonts(args.font_dir)
    make_meta_product_slide(args.out, fonts)


if __name__ == "__main__":
    main()
