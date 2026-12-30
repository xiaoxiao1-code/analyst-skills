"""分开计算成交额、成交结构和各业务费率对收入的影响。只读输入，使用精确分数。"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from decimal import Decimal, localcontext, ROUND_HALF_UP
from fractions import Fraction as F
from pathlib import Path
import re

AMOUNTS = ("gmv_base", "fee_base", "gmv_now", "fee_now")
ZERO = (F(0),) * 4


def display(n, places=2, sign=False):
    """输入是数值本身。百分比或百分点先乘 100，最后一步才舍入。"""
    v = F(n)
    with localcontext() as ctx:
        ctx.prec = 55
        d = (Decimal(v.numerator) / Decimal(v.denominator)).quantize(
            Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    if d == 0:
        d = abs(d)
    return ("+" if sign and d > 0 else "") + f"{d:,.{places}f}"


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def amounts(row, where):
    vals = []
    for key in AMOUNTS:
        s = (row.get(key) or "").strip()
        if not re.fullmatch(r"[0-9]{1,18}(?:\.[0-9]{1,8})?", s):
            raise ValueError(f"{where} 的 {key} 不是非负十进制金额，缺失不能当成零")
        vals.append(F(s))
    for g, r in (vals[:2], vals[2:]):
        if g == 0 and r:
            raise ValueError(f"{where} 成交额为零仍有收入，请先查收入归属期")
        if r > g:
            raise ValueError(f"{where} 服务费超过成交额，请核对单位和口径")
    return tuple(vals)


def read(path, detail):
    path = Path(path)
    out = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = ["week"] + (["category"] if detail else []) + list(AMOUNTS)
        if reader.fieldnames != required:
            raise ValueError(f"列名和顺序应为 {','.join(required)}")
        for row in reader:
            where = f"{path.name} 第 {reader.line_num} 行"
            if None in row or not re.fullmatch(r"[1-9][0-9]{0,3}", row["week"] or ""):
                raise ValueError(f"{where} 周次或列数有误")
            w = int(row["week"])
            name = (row.get("category") or "").strip()
            if detail and (not name or name in {"合计", "总计", "全部"} or
                           any(c in name for c in "\r\n\t") or name[0] in "@=+-"):
                raise ValueError(f"{where} 类别为空、包含合计行或格式有误")
            key = (w, name) if detail else w
            if key in out:
                raise ValueError(f"{where} 重复，请按周次和业务去重")
            out[key] = amounts(row, where)
    if not out:
        raise ValueError("未读到数据")
    return out


def load(detail, totals):
    rows, entire = read(detail, True), read(totals, False)
    weeks = sorted(entire)
    if weeks != list(range(weeks[0], weeks[-1] + 1)) or set(weeks) != {w for w, _ in rows}:
        raise ValueError("缺周，或明细与总表的周次不同")
    cats = tuple(dict.fromkeys(c for _, c in rows))
    for w in weeks:
        subtotal = ZERO
        for c in cats:
            if (w, c) not in rows:
                raise ValueError(f"第 {w} 周缺少 {c}，请先确认有无成交")
            subtotal = add(subtotal, rows[w, c])
        for key, x, y in zip(AMOUNTS, subtotal, entire[w]):
            if x != y:
                raise ValueError(f"第 {w} 周的 {key} 与总表不符")
        if not entire[w][0] or not entire[w][2]:
            raise ValueError(f"第 {w} 周无成交，无法算整体费率")
    return rows, entire, cats


@dataclass(frozen=True)
class Segment:
    name: str
    amounts: tuple
    s0: F
    s1: F
    r0: F | None
    r1: F | None
    mix: F
    rate: F
    entry: F
    exit: F


@dataclass(frozen=True)
class Result:
    amounts: tuple
    segments: tuple
    rates: tuple
    effects: dict
    money: dict


def analyze(rows, entire, cats, start, end):
    if start > end or start not in entire or end not in entire:
        raise ValueError("请选择表中连续、完整的比较周")
    whole, by_cat = ZERO, {c: ZERO for c in cats}
    for w in range(start, end + 1):
        whole = add(whole, entire[w])
        for c in cats:
            by_cat[c] = add(by_cat[c], rows[w, c])
    g0, f0, g1, f1 = whole
    R0, R1 = f0 / g0, f1 / g1
    parts = []
    for name, vals in by_cat.items():
        a, b, c, d = vals
        s0, s1 = a / g0, c / g1
        r0 = b / a if a else None
        r1 = d / c if c else None
        mix = rate = entry = lost = F(0)
        if a and c:
            mix = (s1 - s0) * (r0 - R0)
            rate = s1 * (r1 - r0)
        elif c:
            entry = s1 * (r1 - R0)
        elif a:
            lost = -s0 * (r0 - R0)
        parts.append(Segment(name, vals, s0, s1, r0, r1, mix, rate, entry, lost))
    effects = {k: sum(getattr(p, k) for p in parts)
               for k in ("mix", "rate", "entry", "exit")}
    money = {"scale": (g1 - g0) * R0, **{k: g1 * v for k, v in effects.items()}}
    if sum(effects.values()) != R1 - R0 or sum(money.values()) != f1 - f0:
        raise ArithmeticError("分解没有还原实际变化")
    if sum(p.amounts[3] - p.amounts[1] for p in parts) != f1 - f0:
        raise ArithmeticError("各业务收入增减之和与总表不一致")
    return Result(whole, tuple(parts), (R0, R1), effects, money)


def tradeoff(loss, gain, displaced, old_rate, new_rate, other=F(0)):
    """仅比较收入。displaced 是新增入口成交中原本就会在平台完成的比例。"""
    loss, gain, displaced, old_rate, new_rate, other = map(
        F, (loss, gain, displaced, old_rate, new_rate, other))
    if min(loss, gain) < 0 or not 0 <= displaced <= 1 or not 0 <= old_rate <= 1 or not 0 < new_rate <= 1:
        raise ValueError("请核对金额和比率。比率用 0 到 1 之间的小数")
    floor = max(F(0), (loss * old_rate - other) / new_rate)
    extra = gain * (1 - displaced)
    return floor, extra, extra * new_rate - loss * old_rate + other


def tables(report):
    def ratio(x):
        return "" if x is None else display(100 * x, 6) + "%"
    def amt(x):
        return display(x, 8).replace(",", "")
    yield ["业务", "去年成交额", "去年收入", "今年成交额", "今年收入", "去年成交占比",
           "今年成交占比", "去年费率", "今年费率", "成交占比变化_百分点",
           "费率变化_百分点", "结构_百分点", "组内_百分点", "新增_百分点", "退出_百分点",
           "收入增减"]
    for p in report.segments:
        both = p.r0 is not None and p.r1 is not None
        yield [p.name, *map(amt, p.amounts), ratio(p.s0), ratio(p.s1),
               ratio(p.r0), ratio(p.r1), amt(100 * (p.s1 - p.s0)),
               amt(100 * (p.r1 - p.r0)) if both else "",
               *[amt(100 * v) for v in (p.mix, p.rate, p.entry, p.exit)],
               amt(p.amounts[3] - p.amounts[1])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("detail", type=Path)
    parser.add_argument("totals", type=Path)
    parser.add_argument("--weeks", nargs=2, type=int, required=True, metavar=("FROM", "TO"))
    parser.add_argument("--out", type=Path, help="保存逐组复算表，不覆盖已有文件")
    args = parser.parse_args()
    try:
        r = analyze(*load(args.detail, args.totals), *args.weeks)
        a, b, c, d = r.amounts
        print("基期、本期成交额", display(a), display(c))
        print("基期、本期收入", display(b), display(d), "差额", display(d-b, 2, True))
        print("基期、本期费率", *(display(v*100, 4)+"%" for v in r.rates))
        print("以下金额沿用输入单位，费率变化用百分点")
        for key, label in zip(("scale","mix","rate","entry","exit"),
                              ("成交规模","成交结构","组内费率","新增类别","退出类别")):
            print(label, display(r.money[key], 4, True),
                  display(100*r.effects[key], 6, True) if key in r.effects else "")
        if args.out:
            with args.out.open("x", encoding="utf-8-sig", newline="") as file:
                csv.writer(file).writerows(tables(r))
    except (ValueError, OSError, ArithmeticError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
