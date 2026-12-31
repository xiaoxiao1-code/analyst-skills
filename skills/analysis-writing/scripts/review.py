"""给中文分析稿标出需要回读的句子。只读文本，不联网、不改原稿。"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
import sys

CJK = r"[\u3400-\u9fff]"
URL = re.compile(r"(?:https?://|www\.)[^\s，。、！？）》]+")
LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
CODE = re.compile(r"`[^`]*`")
NUM = re.compile(
    r"(?<![a-zA-Z0-9_])[+\-−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
    r"(?:[ \t]*(?:个?百分点|%|％|亿元|万元|千元|元|万人|万单|亿|万|人|单|天|个月|月|日|周|年|次|倍|个|小时|分钟|秒|家|台|件|套|笔|晚|bp\b))?"
)
DATE = re.compile(r"(?<!\d)(?:19|20)\d{2}([./-])\d{1,2}(?:\1\d{1,2})?(?![.%\d])")
VERSION = re.compile(
    r"(?<![a-zA-Z0-9])(?:[a-zA-Z][a-zA-Z0-9_.+]*(?:[ -][a-zA-Z][a-zA-Z0-9_+.]*){0,2})"
    r"[ -]?\d+(?:\.\d+)+(?:[-a-zA-Z0-9]+)?(?!\d)"
)
QUAL = re.compile(
    r"不一定|不能|并非|不含|不代表|不支持|没有|并未|尚未|尚无|还不|不排除|未知|不知道|不确定|"
    r"可能|预计|估计|假设|若|如果|未必|仍需|待核实|仅限|仅在|只在|只有|不少于|不超过|至少|至多|约|未|不|无"
)
QUOTED = re.compile(r"「([^」\n]+)」|“([^”\n]+)”")
TERMS = {
    "承压|走弱|向好|改善明显|有所回落": "哪项指标变了？总量减少和增速变慢要分开。",
    "结构优化|变现能力|用户质量|经营效率|增长质量": "写出具体分子、分母、方向和比较期。",
    "闭环|协同|打通|赋能|抓手|拉通|对齐|落地|抓大放小|发力|推进|持续关注": "谁在什么条件下做哪个动作？原文有实义时保留。",
    "颗粒度|下钻|穿透|维度拆解": "写清按哪一列分组、最小观察单位是什么。",
    "基于此|综上所述|值得一提的是|不可否认的是|在此基础上|整体来看": "试读删掉开头的句子，检查转折或前提有没有丢。",
    "第一性原理|底层逻辑|价值洼地|核心引擎|飞轮|增长动能|生态位": "能否直接说出哪两件事怎样互相影响？",
}
CAUSE = re.compile(r"导致|带动|拉动|归因于|得益于|来自于|证明了?|说明了?|显然|因此|挤压|抢走|必然|就能|随之|驱动")
CHANGE = re.compile(r"(?:升高|下降|降低|下滑|提高|上涨|上升|增加|减少|相差|下跌|降了|涨了|提升)[了约达为 ]*[+\-]?\d+(?:\.\d+)?[%％]")
RATE = re.compile(r"费率|占比|转化率|渗透率|毛利率|点击率|份额|回报率|\bTR\b")
SPACE = re.compile(rf"(?:{CJK}[a-zA-Z0-9]|[a-zA-Z0-9%％]{CJK})")
PUNC = re.compile(rf"(?:{CJK}[\.,:;?!()]|[\.,:;?!()]{CJK}|[，。！？；、]{{2,}})")
REPEAT = re.compile(r"([\u3400-\u9fff]{2,9})\1|([的了是我在他它们有和与就到把也])\2")
LIST_PREFIX = re.compile(r"^\s*(?:[-+*•·]|\d+[.)])\s+")
LONG_LEAD_COND = re.compile(
    r"(?:^|[。！？\n]\s*|[:：]\s*)(?:在[^，。！？；\n]{12,}(?:下|中|时)|(?:基于|结合|考虑到)[^，。！？；\n]{12,})，"
)


def _cjk_width(text: str) -> float:
    return sum(1.0 if re.match(CJK, ch) or "\u3000" <= ch <= "\u303f" or "\uff00" <= ch <= "\uffef" else 0.5 for ch in text if not ch.isspace())


@dataclass(frozen=True)
class Finding:
    kind: str
    line: int
    text: str


def _iter_lines(raw):
    """保留行号和是否为列表项。忽略 Markdown 围栏、行内代码和链接地址。"""
    fence = None
    for no, raw_line in enumerate(raw.splitlines(), 1):
        m = re.match(r"^\s*(`{3,}|~{3,})", raw_line)
        if m:
            marker = m[1]
            if not fence:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if fence:
            continue
        is_list = bool(LIST_PREFIX.match(raw_line))
        line = URL.sub(" ", CODE.sub(" ", LINK.sub(r"\1", raw_line)))
        line = re.sub(r"^\s*(?:(?:#{1,6}|[-+*•·>]|\d+[.)])\s+)+", "", line)
        line = line.replace("**", "").replace("__", "")
        if line.strip():
            yield no, line.strip(), is_list


def prose(raw):
    """保留行号。忽略 Markdown 围栏、行内代码和链接地址。保留可见的链接标题。"""
    for no, line, _ in _iter_lines(raw):
        yield no, line


def review(raw):
    for n, line, is_list in _iter_lines(raw):
        for pattern, note in TERMS.items():
            found = list(dict.fromkeys(re.findall(pattern, line)))
            if found:
                yield Finding("措辞", n, "、".join(found) + "。 " + note)
        if is_list:
            w = _cjk_width(line)
            sent_cnt = line.count("。")
            if (sent_cnt >= 2 and w >= 65) or w > 90:
                yield Finding("列表", n, f"单条列表约 {w:.0f} 字宽、含 {sent_cnt} 个句号，拆成「一行加粗结论 + 1～2 条缩进短子点」，短条目末尾可不打句号。")
            if "——" in line and w >= 45:
                yield Finding("破折号", n, "列表内用破折号把总述和多层细节粘成一句，改成「加粗结论 + 缩进子点」。")
        if m := LONG_LEAD_COND.search(line):
            yield Finding("语序", n, "前置条件过长（「" + m[0].strip()[:24] + "…」），先把结果和数字提前，再用分号后置假设。")
        for chunk in re.split(r"[。！？；]", line):
            if RATE.search(chunk) and CHANGE.search(chunk):
                yield Finding("单位", n, CHANGE.search(chunk)[0] + "。核对相对变幅与百分点。")
            if CAUSE.search(chunk):
                yield Finding("判断", n, CAUSE.search(chunk)[0] + "。核对这是算术关系、假设、同时发生还是已有因果证据。")
            if "显著" in chunk:
                yield Finding("证据", n, "显著。核对有没有统计检验，或直接给出差额。")
            if m := REPEAT.search(chunk):
                yield Finding("重复", n, "核对「" + m[0] + "」是否为手误或有意重复。")
        if m := SPACE.search(line):
            yield Finding("空格", n, "中文和英文、数字之间是否需要空格？例如「" + m[0] + "」。")
        if m := PUNC.search(line):
            yield Finding("标点", n, "检查「" + m[0] + "」附近的中文标点。")


def collect(raw):
    buckets = {k: Counter() for k in ("数值或单位", "日期", "版本", "限定词", "引语")}
    for _, line in prose(raw):
        for m in VERSION.finditer(line):
            buckets["版本"][m[0]] += 1
        line_without_versions = VERSION.sub(" ", line)
        for m in DATE.finditer(line_without_versions):
            buckets["日期"][m[0]] += 1
        for m in NUM.finditer(DATE.sub(" ", line_without_versions)):
            value = re.sub(r"[,\s]", "", m[0]).replace("％", "%").replace("−", "-")
            buckets["数值或单位"][value] += 1
        for m in QUAL.finditer(line):
            buckets["限定词"][m[0]] += 1
        for a, b in QUOTED.findall(line):
            buckets["引语"][a or b] += 1
    return buckets


def compare(old, new, keep=()):
    for phrase in keep:
        if not phrase.strip():
            raise ValueError("--keep 不能是空白")
        if phrase not in old:
            yield Finding("保留项", 0, f"原文未找到「{phrase}」，请核对所选版本。")
        elif phrase not in new:
            yield Finding("保留项", 0, f"改稿缺少原文的「{phrase}」。")
    a, b = collect(old), collect(new)
    for name, before in a.items():
        after = b[name]
        for word, count in (before - after).items():
            yield Finding(name, 0, f"少了 {count} 处「{word}」。")
        for word, count in (after - before).items():
            yield Finding(name, 0, f"多了 {count} 处「{word}」。")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("draft", type=Path)
    ap.add_argument("revised", nargs="?", type=Path)
    ap.add_argument("--keep", action="append", default=[], help="须原样保留的短句，可重复")
    args = ap.parse_args()

    def read(path):
        value = path.read_text(encoding="utf-8-sig")
        if not value.strip():
            raise ValueError(f"{path.name} 是空白文本")
        return value

    try:
        old = read(args.draft)
        new = read(args.revised) if args.revised else old
        findings = list(review(new))
        if args.revised or args.keep:
            findings.extend(compare(old, new, args.keep))
    except (OSError, ValueError) as exc:
        ap.error(str(exc))
    for item in findings:
        where = f" 第 {item.line} 行" if item.line else ""
        print(f"[{item.kind}{where}] {item.text}")
    print(f"共 {len(findings)} 条回读提示。数字和词频相同仍须核对对象、先后、引语和判断。")
    return int(any(i.kind == "保留项" for i in findings))


if __name__ == "__main__":
    sys.exit(main())
