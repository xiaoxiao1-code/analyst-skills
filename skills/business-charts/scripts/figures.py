"""经营分析示例图。需要 matplotlib 和本机中文字体。绘图只读计算结果。"""
from __future__ import annotations

import itertools
import math
from pathlib import Path
import struct

from matplotlib import font_manager as fm
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle, Ellipse, FancyArrowPatch
from matplotlib.ft2font import FT2Font

from decompose import display as num, F, tradeoff

GREEN, BLUE = "#177B57", "#0070C0"
MINT, SKY = "#DEEEE6", "#BFE4FF"
ORANGE, RED, PINK = "#FF6600", "#C00000", "#FF8E7F"
GREY, INK, BLACK = "#595959", "#1A1A1A", "#000000"
PALE, RULE = "#F2F2F2", "#DADFDA"


def fonts(directory=None):
    if directory:
        for p in Path(directory).iterdir():
            if p.is_file() and p.suffix.lower() in (".ttf", ".otf", ".ttc"):
                fm.fontManager.addfont(str(p))
    for family in ["Source Han Sans CN", "Source Han Sans SC", "Noto Sans CJK SC",
                    "Noto Sans SC", "Microsoft YaHei", "PingFang SC", "SimHei"]:
        result = {}
        for weight in ["regular", "medium", "bold"]:
            try:
                prop = fm.FontProperties(family=[family], weight=weight)
                result[weight] = fm.findfont(prop, fallback_to_default=False)
            except ValueError:
                break
        if len(result) == 3 and FT2Font(result["bold"]).get_char_index(ord("费")):
            return result
    raise RuntimeError("缺少中文字体。可安装思源黑体或用 --font-dir 传入本地字体目录")


def precise(x, places=0, sign=False):
    if 0 < abs(x) < F(1, 10**places):
        while places < 6 and 0 < abs(x) < F(1, 10**places):
            places += 1
        if abs(x) < F(1, 10**places):
            raise ValueError("变化太小，请换用更合适的金额单位或显示精度")
    return num(x, places, sign)


def compact(x, sign=False):
    return precise(x, 0 if F(x).denominator == 1 else 2, sign)


def pct(x, places=1, sign=False):
    return precise(100*x, places, sign) + "%"


def delta_word(x, places=1):
    if x == 0:
        return "持平"
    return ("增长" if x > 0 else "下降") + pct(abs(x), places)


class Canvas:
    """1120 × 620 逻辑网格，始终输出相同画幅。"""
    def __init__(self, font, title, unit, note, example=False):
        if example:
            note = "虚构数据。" + note
        self.font = font
        self.fig = Figure(figsize=(11.2, 6.2), dpi=200, facecolor="white")
        FigureCanvasAgg(self.fig)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, 1120)
        self.ax.set_ylim(620, 0)
        self.ax.set_axis_off()
        self.text(23, 33, title, 28, align="left")
        self.line(22, 63, 1098, 63, BLACK, 2.2)
        self.text(23, 87, unit, 16.5, INK, "left", "medium")
        self.text(23, 593, note, 14.4, GREY, "left", "regular")
        self.line(22, 570, 1098, 570, RULE, .75)

    def text(self, x, y, value, size=18, color=BLACK, align="center", weight="bold",
             **kwargs):
        prop = fm.FontProperties(fname=self.font[weight], size=size*.72)
        return self.ax.text(x, y, str(value), fontproperties=prop, color=color,
                            ha=align, va="center", clip_on=False, parse_math=False,
                            zorder=6, **kwargs)

    def rect(self, x, y, w, h, color, z=1, edge="none"):
        self.ax.add_patch(Rectangle((x, y), w, h, linewidth=.8, facecolor=color,
                                    edgecolor=edge, zorder=z))

    def line(self, x, y, u, v, color, lw=.8, dash="-", z=2):
        self.ax.plot([x, u], [y, v], lw=lw, color=color, ls=dash,
                     solid_capstyle="butt", zorder=z)

    def tag(self, x, y, name, color):
        self.line(x-21, y, x+11, y, color, 2.5)
        self.ax.plot(x-5, y, "o", color=color, markersize=6)
        self.text(x+20, y, name, 17, align="left", weight="medium")

    def save(self, path, writer=None):
        path = Path(path)
        if path.exists():
            raise FileExistsError(f"文件已存在，请换一个输出目录：{path}")
        self.fig.canvas.draw()
        bounds = self.fig.bbox
        labels = [(t.get_text(), t.get_window_extent()) for t in self.ax.texts]
        for msg, b in labels:
            if b.x0 < 1 or b.x1 > bounds.x1-1 or b.y0 < 1 or b.y1 > bounds.y1-1:
                raise ValueError(f"文字超出画布，请缩短或换行：{msg}")
        for (s, a), (t, b) in itertools.combinations(labels, 2):
            if a.overlaps(b):
                raise ValueError(f"文字重叠，请调整位置：{s} / {t}")
        options = dict(dpi=200, facecolor="white", format="png",
                       metadata={"Software": "Matplotlib"})
        if writer:
            writer(self.fig, path, **options)
        else:
            self.fig.savefig(path, **options)
        with path.open("rb") as f:
            head = f.read(24)
        if struct.unpack(">II", head[16:24]) != (2240, 1240):
            raise ValueError("PNG 画布尺寸有误")
        self.fig.clear()


def weekly(font, total, example=False):
    """八周同比共用一条零线。金额和费率按周排在图下，同一列同一周。"""
    if sorted(total) != list(range(1, 9)):
        raise ValueError("周趋势模板需要第 1 至 8 周")
    data = [total[w] for w in sorted(total)]
    if not all(a and b and c for a,b,c,d in data):
        raise ValueError("基期为零时改画金额变化，不画增长率")
    g = [c/a-1 for a,b,c,d in data]
    r = [d/b-1 for a,b,c,d in data]
    title = f"第 8 周成交额同比{delta_word(g[-1])}，服务费收入同比{delta_word(r[-1])}"
    c = Canvas(font, title, "上图为各周同比增速　　下表金额单位为万元",
               "两年按相同周次比较，每周 7 天。服务费率 TR 为该周服务费收入除以已结算成交额。", example)
    c.tag(704, 88, "成交额 GMV", BLUE)
    c.tag(925, 88, "服务费收入", GREEN)
    x = [195+119*i for i in range(8)]
    lo = min([0]+g+r)
    hi = max([0]+g+r)
    step = next((v for v in [.01,.025,.05,.1,.2,.5,1,2,5,10,20,50,100]
                 if (hi-lo) <= v*5), float(hi-lo)/4)
    hi = math.ceil(float(hi)/step)*step
    lo = min(float(lo)-step*.18, -step*.3)
    y = lambda v: 139 + 181*(hi-float(v))/(hi-lo)
    c.rect(611.5, 112, 476, 254, "#F1F7F3")
    for i in range(math.ceil(lo/step), round(hi/step)+1):
        k = i*step
        c.line(135.5, y(k), 1087.5, y(k), RULE if i else BLACK, .65 if i else .95)
        c.text(111, y(k), pct(F(str(k)), 1 if step==.025 else 0), 15, INK, "right", "medium")
    for values, color in [(g, BLUE), (r, GREEN)]:
        c.ax.plot(x,[y(n) for n in values],lw=2.5,marker="o",ms=6.8,
                  mec="white",mew=1.2,color=color,zorder=4)
    for j, xx in enumerate(x):
        for v,above in [(g[j],g[j]>=r[j]),(r[j],g[j]<r[j])]:
            c.text(xx, y(v)+(-19 if above else 19), pct(v), 17,
                   RED if v<0 else BLACK)
        c.text(xx, 354, f"第 {j+1} 周", 16.5)
    c.line(23, 371, 1097, 371, BLACK, 1)
    for k, (name, series) in enumerate([
        ("今年成交额", [compact(row[2]) for row in data]),
        ("今年收入", [precise(row[3],2) for row in data]),
        ("去年 TR", [pct(a[1]/a[0],2) for a in data]),
        ("今年 TR", [pct(a[3]/a[2],2) for a in data])]):
        cy = 395+44*k
        c.rect(23,cy-21,1074,42,[PALE,"white",PALE,MINT][k])
        c.text(33,cy,name,17,align="left")
        for j,val in enumerate(series):
            c.text(x[j],cy,val,17.8,weight="bold" if k==3 else "medium")
    return c

COLORS = ["#4C6C9C", SKY, "#FFC000"]


def mix(font, result, example=False):
    """两根柱子用金额决定总高，段内标占比，右表比较同一业务的两期费率。"""
    ps = result.segments
    if len(ps)!=3 or any(p.r0 is None or p.r1 is None for p in ps):
        raise ValueError("这个版式只适合三类连续经营的业务")
    r0, r1 = result.rates
    change = [p.r1-p.r0 for p in ps]
    suffix = "三类业务费率都提高了" if min(change)>0 else "三类业务的费率变化"
    direction = '降至' if r1 < r0 else '变为'
    head = f"{suffix}，平台费率从 {pct(r0)} {direction} {pct(r1)}"
    c = Canvas(font, head, "第 5 至 8 周合计　　成交额单位为万元，费率变化单位为百分点",
               "柱高表示成交额，柱内数字表示各业务的成交额占比。平台费率用各期收入合计除以成交额合计。", example)
    g0, _, g1, _ = result.amounts
    c.text(25,139,"成交额及各业务占比",20,align="left")
    c.text(560,139,"每成交 100 元，平台能收多少服务费？",20,align="left")
    c.line(510,127,510,535,RULE,1)
    for j,(x,g) in enumerate([(152,g0),(380,g1)]):
        y=505
        for i,p in enumerate(ps):
            s=[p.s0,p.s1][j]
            h=282*float(g*s/max(g0,g1))
            if h<35:
                raise ValueError("色块太窄，请改用外置标签")
            c.rect(x-74,y-h,148,h,COLORS[i])
            c.text(x,y-h/2,pct(s,0 if (100*s).denominator==1 else 1),22,"white" if i==0 else BLACK)
            y-=h
        c.text(x,y-19,compact(g),22)
        c.text(x,531,("去年","今年")[j],18.5)
    c.line(31,505,477,505,BLACK,1.2)
    cols = [591,798,925,1051]
    c.rect(551,184,544,54,PALE)
    for i,k in enumerate(["业务","去年","今年","变化"]):
        c.text(cols[i],211,k,17,align="center" if i else "left")
    for i,p in enumerate(ps):
        y=274+i*72
        c.rect(563,y-10,18,20,COLORS[i])
        c.text(592,y,p.name,18,align="left")
        c.text(cols[1],y,pct(p.r0,2),19,weight="medium")
        c.text(cols[2],y,pct(p.r1,2),19)
        c.text(cols[3],y,precise(100*change[i],2,True),18, RED if change[i]<0 else BLACK)
        c.line(551,y+36,1095,y+36,RULE)
    c.rect(551,454,544,76,MINT)
    c.text(565,491,"平台整体",18,align="left")
    c.text(cols[1],491,pct(r0,2),19)
    c.text(cols[2],491,pct(r1,2),19)
    c.text(cols[3],491,precise(100*(r1-r0),2,True),19,RED if r1<r0 else BLACK)
    return c


def bridge(font, result, example=False):
    """相同价格下先变规模，再变份额，最后替换各组费率。"""
    if any(p.r0 is None or p.r1 is None for p in result.segments):
        raise ValueError("存在新增或退出，需把新增和退出收入影响分别画出")
    a,start,b,end=result.amounts
    if not start:
        raise ValueError("去年服务费为零，不能计算同比")
    scale, mix_amount, rate=(result.money[k] for k in ("scale","mix","rate"))
    amounts=[start,scale,mix_amount,rate,end]
    totals=[start,start+scale,start+scale+mix_amount,end,end]
    signword = lambda x: "增加" if x>0 else "减少" if x<0 else "变动"
    title=(f"成交额变化让收入{signword(scale)} {compact(abs(scale))} 万元，"
           f"成交结构变化又{signword(mix_amount)}了 {compact(abs(mix_amount))} 万元")
    if scale > 0 and mix_amount<0:
        title = f"按去年费率，成交增长能多收 {compact(scale)} 万元，结构变化抵消了 {compact(-mix_amount)} 万元"
    c=Canvas(font,title,"第 5 至 8 周服务费收入　　单位为万元",
             "先按去年的平台费率计算今年的收入，再替换各业务的成交占比，最后换成各业务今年的费率。", example)
    X=[187,395,603,811,1019]
    Y=lambda v:445-222*float(v/max(totals))
    width=115
    c.line(X[0],Y(start)-35,X[0],141,BLACK,1.65)
    c.line(X[0],141,X[4],141,BLACK,1.65)
    c.ax.add_patch(FancyArrowPatch((X[4],140),(X[4],Y(end)-31),
                   arrowstyle="-|>",mutation_scale=14,color=BLACK,lw=1.65))
    c.ax.add_patch(Ellipse((603,141),width=344,height=46,facecolor="white",
                           edgecolor=BLACK,lw=1.05,zorder=4))
    c.text(603,141,f"收入{signword(end-start)} {compact(abs(end-start))} 万元，{pct((end-start)/start,2,True)}",19)
    for j,v in enumerate(amounts):
        x=X[j]
        low,high=(0,v) if j in (0,4) else sorted([totals[j-1],totals[j]])
        col=GREEN if j in (0,4) else BLUE if v>=0 else PINK
        c.rect(x-width/2,Y(high),width,Y(low)-Y(high),col)
        c.text(x,Y(high)-21,compact(v,j in (1,2,3)),23,RED if v<0 else BLACK)
        if j<4:
            c.line(x+width/2,Y(totals[j]),X[j+1]-width/2,Y(totals[j]),"#404040",
                   .8,(0,(4,3)))
        c.text(x,473,["去年收入","总成交额变化","成交占比变化","各业务费率变化","今年收入"][j],18)
    c.line(24,445,1096,445,BLACK,1.1)
    c.rect(23,494,1074,34,PALE)
    c.text(33,510,"对应收入",16,align="left",weight="medium")
    for x,t in zip(X,totals):
        c.text(x,510,compact(t),17)
    c.text(33,546,"对应费率",16,align="left",weight="medium")
    for i,(x,t) in enumerate(zip(X,totals)):
        c.text(x,546,pct(t / (a if i==0 else b),2),17)
    return c

def category(font, result, last, example=False):
    """同一批业务，左看后四周，右看最后一周。共用金额刻度。"""
    ps = result.segments
    change = lambda rec: rec.amounts[3] - rec.amounts[1]
    if [p.name for p in ps] != [p.name for p in last.segments]:
        raise ValueError("两栏业务分类顺序必须相同")
    long = [change(p) for p in ps]+[change(result)]
    short = [change(p) for p in last.segments]+[change(last)]
    if len(ps)!=3:
        raise ValueError("这个图的行高按三项业务设计")
    top = (f"第 8 周酒店少收 {num(-short[0])} 万元，车票和门票合计只多收 "
           f"{num(sum(short[1:3]))} 万元")
    if [p.name for p in ps] != ["酒店", "景区门票", "车票"] or not (
            short[0] < 0 < short[1] and short[2] > 0 and short[-1] < 0):
        top = (f"后四周收入同比变化 {compact(long[-1],True)} 万元，"
               f"其中第 8 周同比变化 {compact(short[-1],True)} 万元")
    c = Canvas(font,top,"服务费收入比去年同期增加或减少的金额　　单位为万元",
               "两栏横轴比例相同。第 8 周已包含在左侧的四周合计中，两栏不能相加。", example)
    for j,(values,heading) in enumerate([(long,"第 5 至 8 周合计"),(short,"其中，第 8 周")]):
        left=160+j*475
        zero=left+188
        c.rect(left,121,453,51,PALE)
        c.text(left+226.5,146,heading,19)
        c.line(zero,179,zero,538,INK,.9)
        plus = float(max([0]+long+short))
        minus = float(-min([0]+long+short))
        scale = min(194/plus if plus else math.inf, 112/minus if minus else math.inf)
        if not math.isfinite(scale):
            scale = 1
        for i,val in enumerate(values):
            y=216+i*88
            if i==3 and j==0:
                c.rect(24,y-42,1072,84,MINT,0)
            if j==0:
                if i<3:
                    c.rect(32,y-9,18,18,COLORS[i])
                c.text(63,y,([p.name for p in ps]+["合计"])[i],19,align="left")
            length=scale*float(val)
            c.rect(zero+min(0,length),y-18,abs(length),36,
                   (GREEN if val>0 else PINK) if i<3 else (GREEN if val>=0 else RED))
            c.text(zero+length+(10 if val>=0 else -10),y,
                   (precise(val,1,True).rstrip("0").rstrip(".") if (val*10).denominator==1 else compact(val,True)) if not j else precise(val,2,True),
                   19.5, BLACK if val>=0 else RED,"left" if val>=0 else "right")
    c.line(624,120,624,530,RULE,.8)
    return c



def choice(font, r):
    """示例测算。固定车票损失和入口成交，改变原本会在平台成交的份额。"""
    rates = {p.name: p.r1 for p in r.segments}
    if rates.get("酒店") != F(1, 8) or rates.get("车票") != F(3, 125):
        raise ValueError("请按实际费率使用 scenario 函数")
    hotel, train = rates["酒店"], rates["车票"]
    minimum = 100*train/hotel
    limit = 1-minimum/30
    c = Canvas(font, f"车票少卖 100 万元，酒店至少要多卖 {num(minimum,1)} 万元才能补回服务费",
               "假设首页酒店成交额增加 30 万元，部分订单原本来自其他入口",
               "情景测算。沿用今年后四周的平均费率，车票为 2.40%，酒店为 12.50%。假定其他收入不变，未扣除成本。")
    left,right = 112,1034
    x = lambda v: left+(right-left)*float(v)
    diff = lambda s: (30*(1-s)*hotel-100*train)*10000
    y = lambda amount: 156+(15000-float(amount))*(282/40000)
    c.rect(x(limit),127,right-x(limit),340,"#FFF3F0")
    c.text(25,122,"平台服务费变化，元",15,align="left",weight="medium")
    for k in [10000,0,-10000,-20000]:
        c.line(left,y(k),right,y(k), BLACK if k==0 else RULE,1 if k==0 else .8)
        c.text(92,y(k),num(k,0),15,INK,"right","medium")
    c.line(left,y(diff(0)),x(limit),y(0),GREEN,2.7)
    c.line(x(limit),y(0),right,y(diff(1)),RED,2.7)
    c.line(x(limit),y(0),x(limit),467,BLACK,.9,(0,(4,3)))
    for s in [F(0),limit,F(2,5),F(1)]:
        c.ax.plot(x(s),y(diff(s)),marker="o",ms=7.5,mec="white",mew=1,
                  color=GREEN if s<limit else RED if s>limit else INK,zorder=5)
    c.text(left+10,y(diff(0))-12,"+13,500",19,align="left")
    c.text(right-12,y(diff(1))+11,"-24,000",19,RED,"right")
    c.text(x(limit)-14,y(0)+47,f"{pct(limit,0)} 时收入持平",19,align="right")
    c.line(x(.4)+5,y(-1500)-9,575,180,RED,.8)
    c.line(575,180,608,180,RED,.8)
    c.text(623,163,"若有 40% 原本就会成交",19,align="left")
    c.text(623,198,"全平台服务费反而少了 1,500 元",20,RED,"left")
    c.line(left,467,right,467,INK,.8)
    for s in range(0,101,20):
        c.text(x(s/100),490,str(s)+"%",17)
    c.text(570,535,"首页新增酒店成交中，原本就会在其他入口成交的比例",18,weight="medium")
    return c


def scenario(font, result, losing, gaining, loss, gross, moved):
    """换入口的通用测算。loss 和 gross 用万元，moved 用 0 到 1 之间的小数。"""
    rates = {p.name: p.r1 for p in result.segments}
    old, new = rates.get(losing), rates.get(gaining)
    if not (old and new and losing != gaining and loss > 0 and gross > 0):
        raise ValueError("需给出两个不同的在售业务、正费率和两个正金额")
    minimum, extra, delta = tradeoff(loss, gross, moved, old, new)
    limit = 1-minimum/gross

    def diff(s):
        return tradeoff(loss, gross, s, old, new)[2]*10000

    title = f"{losing}少卖 {compact(loss)} 万元，{gaining}至少要净增 {compact(minimum)} 万元成交才能补回服务费"
    c = Canvas(font, title, f"假设首页{gaining}成交增加 {compact(gross)} 万元　　纵轴为全平台服务费变化，单位为元",
               f"情景测算。采用第 5 至 8 周的平均费率，{losing}为 {pct(old,2)}，{gaining}为 {pct(new,2)}。其他业务不变，未扣成本。")
    hi, lo = max(F(0), diff(0)), diff(1)
    x = lambda t: 53+623*float(t)
    y = lambda t: 169 + 270*float((hi-t)/(hi-lo))
    c.line(53,y(0),676,y(0),BLACK,1)
    c.line(53,476,676,476,BLACK,1)
    if 0 < limit < 1:
        c.line(x(0),y(hi),x(limit),y(0),GREEN,2.4)
        c.line(x(limit),y(0),x(1),y(lo),RED,2.4)
        c.line(x(limit),y(0),x(limit),476,GREY,.8,(0,(4,3)))
    else:
        c.line(x(0),y(diff(0)),x(1),y(lo),RED,2.4)
    for t in (0, moved, 1):
        c.ax.plot(x(t),y(diff(t)),marker="o",ms=8.7 if t==moved else 6,
                  color=BLACK if t==moved else GREEN if diff(t)>0 else RED,mec="white",zorder=5)
    c.text(x(0),y(diff(0))-22,compact(diff(0),True),19,align="left")
    c.text(x(1),y(lo)+20,compact(lo,True),19,RED,"right")
    for n in range(0,101,20):
        c.text(x(n/100),502,str(n)+"%",16)
    c.text(364,543,"首页新增成交中原本就会在其他入口成交的比例",17,weight="medium")
    c.rect(720,125,376,405,PALE)
    c.text(745,162,"服务费能否持平",18,align="left")
    threshold = ("最多 " + pct(limit,2) + " 来自其他入口") if limit>=0 else "全部是新增成交也补不回"
    c.text(745,205,threshold,19,RED if limit<0 else GREEN,align="left")
    c.line(745,241,1071,241,RULE)
    c.text(745,277,f"若有 {pct(moved,2)} 原本就会成交",18,align="left")
    c.text(745,326,f"{gaining}净增 {compact(extra)} 万元",20,align="left")
    c.text(745,386,"全平台服务费变化",18,align="left")
    c.text(745,442,f"{compact(delta*10000,True)} 元",29, RED if delta<0 else GREEN,"left")
    return c
