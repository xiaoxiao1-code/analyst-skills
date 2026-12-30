import csv
from fractions import Fraction as F
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "skills" / "business-charts" / "scripts"
A, B = ROOT/"case/business.csv", ROOT/"case/totals.csv"
sys.path.insert(0, str(BIN))
from decompose import load, read, analyze, tradeoff, display, tables


class BusinessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load(A, B)
        cls.r = analyze(*cls.data,5,8)

    def test_two_periods(self):
        first = analyze(*self.data,1,4)
        self.assertEqual(first.amounts,(8000,640,8800,F("730.40")))
        self.assertEqual(self.r.amounts,(10000,800,13000,858))
        self.assertEqual(self.r.rates,(F("0.08"),F("0.066")))
        self.assertEqual(display((first.amounts[3]/640-1)*100,2),"14.13")
        self.assertEqual(self.r.money,dict(scale=240,mix=-234,rate=52,entry=0,exit=0))

    def test_aggregate_slowdown(self):
        g = [c/a-1 for a,b,c,d in self.data[1].values()]
        f = [d/b-1 for a,b,c,d in self.data[1].values()]
        self.assertEqual([w+1 for w in range(8) if g[w]>f[w]],[5,6,7,8])
        self.assertEqual([w+1 for w,r in enumerate(f) if r<0],[8])

    def test_mix(self):
        self.assertEqual([p.mix*100 for p in self.r.segments],[F("-.6"),0,F("-1.2")])
        self.assertEqual([p.rate*100 for p in self.r.segments],[F(".15"),F(".05"),F(".2")])
        self.assertEqual([p.amounts[3]-p.amounts[1] for p in self.r.segments],
                         [F("-52.5"),F("14.5"),96])
        self.assertTrue(all(p.r1>p.r0 for p in self.r.segments))
        self.assertLess(self.r.rates[1],self.r.rates[0])

    def test_replace_in_reverse_order(self):
        mid = sum(p.s0*p.r1 for p in self.r.segments)
        self.assertEqual(mid,F(".084075"))
        self.assertEqual((mid-self.r.rates[0])*100,F(".4075"))
        self.assertEqual((self.r.rates[1]-mid)*100,F("-1.8075"))
        self.assertEqual(sum(p.s1*p.r0 for p in self.r.segments)*13000,806)

    def test_worst_week(self):
        w = analyze(*self.data,8,8)
        self.assertEqual(w.amounts,(2290,F("183.50"),3030,F("181.03")))
        self.assertEqual([p.amounts[3]-p.amounts[1] for p in w.segments],
                         [F("-34.75"),F("4.08"),F("28.20")])
        self.assertEqual(w.segments[2].amounts[2]-w.segments[2].amounts[0],1030)
        self.assertEqual(sum(w.money.values()),F("-2.47"))

    def test_all_published_rows(self):
        with (ROOT/"case/calculation.csv").open(encoding="utf-8-sig",newline="") as f:
            self.assertEqual(list(tables(self.r)),list(csv.reader(f)))

    def test_break_even_and_dilution(self):
        for share,fee in [(0,13500),(".36",0),(".4",-1500),(1,-24000),(".2",6000)]:
            floor,extra,net=tradeoff(100,30,share,".024",".125")
            self.assertEqual(floor,F("19.2"))
            self.assertEqual(net*10000,fee)
            if share==".4":
                self.assertEqual(extra,18)
                self.assertEqual(display((858+net)/(13000-100+extra)*100),"6.64")
        self.assertEqual(tradeoff(100,30,0,".024",".08")[0],30)
        self.assertEqual(tradeoff(100,30,".4",".024",".125",3)[0],0)

    def test_reject_invalid_scenario(self):
        for vals in [(-1,1,0,1,1),(1,0,2,1,1),(1,0,0,1,0),(1,1,1,2,1)]:
            with self.assertRaises(ValueError):
                tradeoff(*vals)

    def test_entry_exit_and_never_active(self):
        rows={(1,"持续"):(80,8,60,3),(1,"新增"):(0,0,40,10),
              (1,"退出"):(20,2,0,0),(1,"无"):(0,0,0,0)}
        rows={k:tuple(map(F,v)) for k,v in rows.items()}
        r=analyze(rows,{1:tuple(map(F,(100,10,100,13)))},("持续","新增","退出","无"),1,1)
        self.assertEqual(r.money,dict(scale=0,mix=0,rate=-3,entry=6,exit=0))
        self.assertIsNone(r.segments[1].r0)
        self.assertIsNone(r.segments[2].r1)
        self.assertEqual(list(tables(r))[4][7:9],["",""])

    def test_many_small_ledgers(self):
        rng=random.Random(241)
        for _ in range(300):
            n=rng.randint(2,9)
            rows={}
            for k in range(n):
                a,b=[rng.randint(int(k==0),50) for i in range(2)]
                rows[1,k]=tuple(map(F,(a,rng.randint(0,a),b,rng.randint(0,b))))
            total=tuple(map(sum,zip(*rows.values())))
            report=analyze(rows,{1:total},range(n),1,1)
            self.assertEqual(sum(report.effects.values()),total[3]/total[2]-total[1]/total[0])
            self.assertEqual(sum(report.money.values()),total[3]-total[1])
            # 排列顺序不得改变合计。
            alt=analyze(rows,{1:total},list(reversed(range(n))),1,1)
            self.assertEqual(alt.effects,report.effects)

    def test_missing_period(self):
        for pair in [(1,9),(8,6),(0,8)]:
            with self.assertRaises(ValueError):
                analyze(*self.data,*pair)

    def test_rounding(self):
        self.assertEqual(display(F("-0.001"),2,True),"0.00")
        self.assertEqual(display(F("-1.555"),2),"-1.56")
        self.assertEqual(display(F(1000),0,True),"+1,000")


class QualityTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.a=Path(self.temp.name)/"detail.csv"
        self.b=Path(self.temp.name)/"overall.csv"
        self.a.write_bytes(A.read_bytes())
        self.b.write_bytes(B.read_bytes())

    def test_malformed_amounts(self):
        for n in ("","-2","1,000","?","2e3","NaN","1.000000000","  ","0","1%","10"):
            with self.subTest(value=n),self.assertRaises(ValueError):
                self.a.write_text(A.read_text().replace("810,97",n+",97"),encoding="utf-8")
                read(self.a,True)

    def test_unsafe_or_aggregate_name(self):
        for name in ("","+1","=A3","@foo","总计","合计"):
            self.a.write_text(A.read_text().replace("酒店",name),encoding="utf-8")
            with self.assertRaises(ValueError):
                read(self.a,True)

    def test_duplicate(self):
        lines=A.read_text().splitlines()
        self.a.write_text("\n".join(lines+[lines[-1]]),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"重复"):
            load(self.a,B)

    def test_missing_row(self):
        lines=A.read_text().splitlines()
        self.a.write_text("\n".join(lines[:-1]),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"缺少"):
            load(self.a,B)

    def test_total_disagrees(self):
        self.b.write_text(B.read_text().replace("181.03","181.02"),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"第 8 周的 fee_now"):
            load(A,self.b)

    def test_whole_week_missing(self):
        for s,t in [(A,self.a),(B,self.b)]:
            t.write_text("\n".join(line for line in s.read_text().splitlines() if not line.startswith("3,")),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"缺周"):
            load(self.a,self.b)

    def test_cli_and_no_overwrite(self):
        dest=self.a.with_name('split.csv')
        cmd=[sys.executable,"-B",str(BIN/"decompose.py"),str(self.a),str(self.b),"--weeks","5","8","--out",str(dest)]
        proc=subprocess.run(cmd,capture_output=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(dest.read_bytes(),(ROOT/"case/calculation.csv").read_bytes())
        dest.write_text("my original",encoding="utf8")
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
        self.assertEqual(dest.read_text(),"my original")
        self.assertEqual(A.read_bytes(),self.a.read_bytes())
        self.assertEqual(B.read_bytes(),self.b.read_bytes())
