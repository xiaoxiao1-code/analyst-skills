from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"skills/analysis-writing/scripts"
sys.path.insert(0,str(BIN))
from review import collect, compare, review


class WritingTest(unittest.TestCase):
    def test_intentional_errors(self):
        items=list(review((ROOT/"case/draft.md").read_text(encoding="utf-8")))
        self.assertTrue(any(i.kind=="单位" and i.line==5 for i in items))
        self.assertTrue(any(i.kind=="判断" and i.line==9 for i in items))

    def test_version_and_time(self):
        a="3 月用 A 1.2，6 月换成 A 1.5，7 月又换回 A 1.2。"
        b="3 月用 A 1.2，6 月换成 A 1.5。"
        result=list(compare(a,b))
        self.assertTrue(any(i.kind=="版本" and "1.2" in i.text for i in result))
        self.assertTrue(any(i.kind=="数值或单位" and "7月" in i.text for i in result))
        self.assertEqual(collect("Model-3.1 / 2026.12.28")["日期"],{"2026.12.28":1})

    def test_qualifier_and_quote(self):
        a="她说「可能只在新用户里有效」。"
        b="她说「已经有效」。"
        result=list(compare(a,b))
        self.assertTrue(any(i.kind=="限定词" and "可能" in i.text for i in result))
        self.assertTrue(any(i.kind=="引语" and "新用户" in i.text for i in result))

    def test_units_sign_and_normalization(self):
        self.assertEqual(list(compare("减少 1,500 元，-12.8%。","减少 1500元，−12.8％。")),[])
        diff=list(compare("降低 1.4%。","降低 1.4 个百分点。"))
        self.assertEqual(len(diff),2)
        self.assertTrue(any("个百分点" in i.text for i in diff))
        diff=list(compare("同比 +0.6%。","同比 -0.6%。"))
        self.assertEqual(len(diff),2)

    def test_protected_substrings(self):
        a="每周都写，暂时只需要提意见。"
        self.assertFalse(list(compare(a,a,["每周","暂时只需要提意见"])))
        self.assertTrue(any(i.kind=="保留项" for i in compare(a,"每周都写。",["暂时只需要"])))
        self.assertTrue(any(i.kind=="保留项" for i in compare(a,a,["每天"])))
        with self.assertRaises(ValueError):
            list(compare(a,a,[" "]))

    def test_skip_code_block_and_target(self):
        s="`降了 8.6%` [一份说明](a/2.5)\n```sh\n权限 7\n```\n~~~\nDay 4\n~~~"
        self.assertEqual(collect(s)["数值或单位"],{})
        self.assertFalse(list(review(s.replace("说明","材料"))))

    def test_spacing_repetition_and_punctuation(self):
        hints={i.kind for i in review("我我觉得AI很有趣,同事也是。")}
        self.assertTrue({"重复","空格","标点"}.issubset(hints))

    def test_fake_list_dash_and_lead_condition(self):
        bad=(
            "- **收入走势**：2 月启动测试后 9 个月内收入快速增至年底超 30 亿美元，月活广告主突破 10 万。"
            "在广告展示占比升至 15%、平均出广条数 1.5 的乐观假设下，次年底有望接近 100 亿美元。\n"
            "- **产品迭代**：全年优先补齐基础商业化架构——后台支持 60 秒建计划、基础定向、自动出价，以及第三方归因数据回传。\n"
        )
        hints={i.kind for i in review(bad)}
        self.assertTrue({"列表","语序","破折号"}.issubset(hints))
        good=(
            "**收入快速增长，年底年化经常性收入（ARR）超 30 亿美元**\n"
            "- 次年底 ARR 有望接近 100 亿美元，约占全球市场（不含中国和印度）的 1.0%\n"
        )
        self.assertFalse({i.kind for i in review(good)}&{"列表","语序","破折号","标点"})

    def test_cli_retains_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/"a.md",Path(tmp)/"b.md"
            a.write_text("可能会用 A 1.6。",encoding="utf-8")
            b.write_text("会用 A 1.6。",encoding="utf-8")
            p=[sys.executable,"-B",str(BIN/"review.py"),str(a),str(b)]
            for args,code in [([],0),(["--keep","可能"],1),(["--keep","A 1.6"],0)]:
                self.assertEqual(subprocess.run(p+args,capture_output=True).returncode,code)
            self.assertEqual(a.read_text(encoding="utf-8"),"可能会用 A 1.6。")
            self.assertEqual(b.read_text(encoding="utf-8"),"会用 A 1.6。")
            b.write_text("",encoding="utf-8")
            self.assertEqual(subprocess.run(p,capture_output=True).returncode,2)
