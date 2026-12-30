"""将八个完整可比周的成交额和服务费画成图。金额单位为万元，输入只读。"""
from __future__ import annotations

import argparse
import csv
from decimal import Decimal, InvalidOperation
from fractions import Fraction as F
from pathlib import Path
import tempfile
import warnings

from decompose import load, analyze


def decimal_amount(s):
    try:
        d = Decimal(s)
    except InvalidOperation as exc:
        raise ValueError("请用十进制数字输入情景参数") from exc
    if not d.is_finite() or d < 0 or d > 10**18 or d.as_tuple().exponent < -8:
        raise ValueError("请输入非负有限金额，至多八位小数")
    return F(d)


def build(detail, totals, out, font_dir=None, example=False, swap=None):
    out = Path(out)
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"请使用尚不存在的输出目录。已有 {out}")
    data = load(detail, totals)
    if sorted(data[1]) != list(range(1,9)):
        raise ValueError("绘图要求相同的第 1 至 8 周。其他时段请使用 decompose.py")
    report = analyze(*data, 5, 8)
    last = analyze(*data, 8, 8)
    if example and swap:
        raise ValueError("案例与自定义测算分开运行")
    if example:
        if report.amounts != (10000, 800, 13000, 858) or data[2] != ("酒店", "景区门票", "车票"):
            raise ValueError("--example 仅用于随附的虚构数据，自有数据请去掉此选项")
    if swap:
        losing, gaining, loss, gross, moved = swap
        values = losing, gaining, decimal_amount(loss), decimal_amount(gross), decimal_amount(moved)/100
    try:
        import figures as chart
    except ImportError as exc:
        raise RuntimeError("缺少绘图依赖。请安装 matplotlib 后再试") from exc
    font = chart.fonts(font_dir)
    plots = [
        ("01-trend", lambda: chart.weekly(font, data[1], example)),
        ("02-mix", lambda: chart.mix(font, report, example)),
        ("03-bridge", lambda: chart.bridge(font, report, example)),
        ("04-category", lambda: chart.category(font, report, last, example)),
    ]
    if example:
        plots.append(("05-choice", lambda: chart.choice(font, report)))
    elif swap:
        plots.append(("05-choice", lambda: chart.scenario(font, report, *values)))

    # 先在同一文件系统的临时目录制图，全部通过检查再交付。
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp, warnings.catch_warnings():
        warnings.filterwarnings("error", message="Glyph .*missing from font.*")
        temp = Path(tmp) / "figures"
        temp.mkdir()
        for name, make in plots:
            make().save(temp / (name+".png"))
        if out.exists() or out.is_symlink():
            raise FileExistsError(out)
        temp.rename(out)
    return [out / (name+".png") for name, _ in plots]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("detail", type=Path)
    ap.add_argument("totals", type=Path)
    ap.add_argument("--out", type=Path, required=True, help="新目录，不覆盖已有内容")
    ap.add_argument("--font-dir", type=Path, help="自备中文字体目录")
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument("--example", action="store_true", help="复画随附的虚构案例，含首页测算")
    modes.add_argument("--swap", nargs=5, metavar=("原业务","新业务","原业务净减少","新入口增加","转移占比"),
                       help="加画一张收入测算。例如 --swap 车票 酒店 100 30 40，最后一个数代表 40%%")
    args = ap.parse_args()
    try:
        files = build(args.detail, args.totals, args.out, args.font_dir, args.example, args.swap)
    except (ValueError, OSError, ArithmeticError, csv.Error, RuntimeError, UserWarning) as exc:
        ap.error(str(exc))
    for path in files:
        print(path)


if __name__ == "__main__":
    main()
