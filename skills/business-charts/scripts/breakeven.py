"""固定当周收费水平，反算收入与去年相同需要多少成交额。只做条件测算。"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path

from decompose import analyze, display, load


@dataclass(frozen=True)
class Threshold:
    target_fee: F
    observed_fee: F
    observed_gmv: F
    rate: F
    actual_growth: F
    required_gmv: F | None
    required_growth: F | None
    fee_gap: F

    def extra(self, rate):
        """仅补正缺口。零费率且有缺口时，不存在有限的成交额可以补回。"""
        if self.fee_gap >= 0:
            return F(0)
        if not rate:
            return None
        if not 0 < rate <= 1:
            raise ValueError("费率应为 0 至 1 之间的小数")
        return -self.fee_gap / rate


def threshold(amounts):
    g0,f0,g1,f1 = map(F,amounts)
    if min(g0,g1)<=0 or min(f0,f1)<0 or f0>g0 or f1>g1:
        raise ValueError("先核对两期的成交额和服务费")
    r = f1/g1
    target = f0/r if r else None
    return Threshold(f0,f1,g1,r,g1/g0-1,target,
                     target/g0-1 if target is not None else None,f1-f0)


def rows(data):
    detail, overall, cats=data
    yield ["周次","成交额同比","当周费率","去年收入","今年收入","收入同比增减",
           "保持去年收入所需成交额","所需成交额同比","按本周整体费率需补成交额"]+[
           f"若只靠{c}需补成交额" for c in cats]

    def fmt(x,pct=False):
        if x is None:
            return ""
        return display(100*x if pct else x,6).replace(",","")+("%" if pct else "")
    for w in sorted(overall):
        r=threshold(overall[w])
        groups=analyze(detail,overall,cats,w,w)
        yield [str(w),fmt(r.actual_growth,True),fmt(r.rate,True),fmt(r.target_fee),
               fmt(r.observed_fee),fmt(r.fee_gap),fmt(r.required_gmv),
               fmt(r.required_growth,True),fmt(r.extra(r.rate))]+[fmt(r.extra(p.r1)) for p in groups.segments]


def chart(font, entire, example=False):
    from figures import Canvas, BLACK, INK, BLUE, GREEN, RED, RULE, PALE, MINT, pct, delta_word
    if sorted(entire)!=list(range(1,9)):
        raise ValueError("图按八个可比周设计，其他时段可输出表格")
    data = [threshold(entire[w]) for w in sorted(entire)]
    if any(not r.target_fee or not r.rate for r in data):
        raise ValueError("存在零费率或基期无收入的周次，请改用表格")
    actual = [r.actual_growth for r in data]
    bound = [r.required_growth for r in data]
    minimum=min([F(0)]+actual+bound)
    maximum=max([F(0)]+actual+bound)
    if minimum<F("-0.1") or maximum>F("0.5") or maximum-minimum<F(".05"):
        raise ValueError("增速超出此版式的可读范围。请使用 CSV 或调整刻度")
    gap = actual[-1]-bound[-1]
    how = '高于' if gap > 0 else '低于' if gap<0 else '正好达到'
    if gap==0:
        head="第 8 周按当周费率计算的收入与去年同期持平"
    elif min(actual[-1],bound[-1])>0:
        head=f"要保住去年的收入，第 8 周成交额要增长 {pct(bound[-1],2)}，实际增长 {pct(actual[-1],2)}"
    else:
        head=f"第 8 周成交额同比{delta_word(actual[-1],2)}，{how}收入持平所需的增速"
    c=Canvas(font,head,"上图为成交额同比增速　　下表金额单位为万元",
             "按各周实际费率倒算所需成交额，假定新增订单的业务构成和费率与当周相同。",example)
    c.tag(591,88,"实际成交额增速",BLUE)
    c.tag(844,88,"收入持平所需增速",GREEN)
    x=[195+119*j for j in range(8)]
    ceiling = F(".40") if maximum<=F(".40") else F(".50")
    y=lambda r:137+204*float((ceiling-r)/(ceiling+F(".10")))
    c.rect(968.5,115,119,273,"#FFF2EB" if gap<0 else MINT)
    for n in range(-10,int(ceiling*100)+1,10):
        yy=y(F(n,100))
        c.line(135.5,yy,1087.5,yy,BLACK if n==0 else RULE,.95 if n==0 else .65)
        c.text(112,yy,f"{n}%",15,INK,"right","medium")
    for values,color in [(actual,BLUE),(bound,GREEN)]:
        c.ax.plot(x,[y(t) for t in values],lw=2.4,marker="o",ms=6.7,
                  mec="white",mew=1,color=color,zorder=4)
    for i,xx in enumerate(x):
        for v,upper,color in [(actual[i],actual[i]>=bound[i],BLUE),(bound[i],actual[i]<bound[i],GREEN)]:
            c.text(xx,y(v)+(-18 if upper else 18),pct(v),17,color,
                   bbox=dict(facecolor=("#FFF2EB" if gap<0 else MINT) if i==7 else "white",edgecolor="none",pad=.45))
        c.text(xx,377,f"第 {i+1} 周",16.5)
    c.line(23,393,1097,393,BLACK,1)
    series=[
        ("当周服务费率",[pct(r.rate,2) for r in data]),
        ("去年收入",[display(r.target_fee,2) for r in data]),
        ("今年收入",[display(r.observed_fee,2) for r in data]),
        ("多收或少收",[display(r.fee_gap,2,True) for r in data])]
    for k,(label,values) in enumerate(series):
        cy=415+41*k
        c.rect(23,cy-20,1074,40,[PALE,"white",PALE,MINT][k])
        c.text(33,cy,label,17,align="left")
        for j,val in enumerate(values):
            negative=k==3 and data[j].fee_gap<0
            c.text(x[j],cy,val,17.5,RED if negative else BLACK,weight="bold" if k==3 else "medium")
    return c


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("detail",type=Path)
    ap.add_argument("totals",type=Path)
    ap.add_argument("--out",type=Path,required=True,help="新建 CSV，沿用底表的金额单位")
    ap.add_argument("--plot",type=Path,help="可选 PNG，限定八个完整同比周，固定万元")
    ap.add_argument("--example",action="store_true",help="绘图时标明虚构数据")
    ap.add_argument("--font-dir",type=Path)
    args=ap.parse_args()
    try:
        if args.out.suffix.lower()!=".csv" or (args.plot and args.plot.suffix.lower()!=".png"):
            raise ValueError("请使用 .csv 和 .png 文件扩展名")
        if args.out.exists() or args.out.is_symlink() or (args.plot and (args.plot.exists() or args.plot.is_symlink())):
            raise FileExistsError("请使用新的文件名")
        data=load(args.detail,args.totals)
        values=list(rows(data))
        if args.plot:
            from figures import fonts
            chart(fonts(args.font_dir),data[1],args.example).save(args.plot)
        with args.out.open("x",encoding="utf-8-sig",newline="") as fp:
            csv.writer(fp).writerows(values)
    except (ValueError,ArithmeticError,ImportError,OSError,RuntimeError,csv.Error) as exc:
        ap.error(str(exc))


if __name__=="__main__":
    main()
