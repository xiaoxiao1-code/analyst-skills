import csv
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"skills/business-charts/scripts"))
from decompose import load,display
from breakeven import threshold,rows


class ThresholdTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=load(ROOT/"case/business.csv",ROOT/"case/totals.csv")

    def test_final_week(self):
        t=threshold(self.data[1][8])
        self.assertEqual(display(t.required_growth*100),"34.12")
        self.assertEqual(display(t.actual_growth*100),"32.31")
        self.assertEqual(display(t.extra(t.rate)),"41.34")
        self.assertEqual(display(t.extra(F("0.125"))),"19.76")
        self.assertEqual(display(t.extra(F("41.7")/1720)),"101.88")
        self.assertEqual(display(F("1.22")/(F("41.7")/1720)),"50.32")
        self.assertEqual(t.required_gmv-t.observed_gmv,t.extra(t.rate))

    def test_current_fee_is_zero(self):
        t=threshold((100,4,110,0))
        self.assertIsNone(t.required_gmv)
        self.assertIsNone(t.required_growth)
        self.assertIsNone(t.extra(0))
        self.assertEqual(t.extra(F(1,10)),40)

    def test_exact_target(self):
        t=threshold((100,5,200,5))
        self.assertEqual(t.required_growth,1)
        self.assertEqual(t.extra(0),0)

    def test_reject_bad_inputs(self):
        with self.assertRaises(ValueError):
            threshold((100,4,0,0))

    def test_weekly_table(self):
        with (ROOT/"case/threshold.csv").open(encoding="utf-8-sig",newline="") as f:
            self.assertEqual(list(csv.reader(f)),list(rows(self.data)))
        weeks=[threshold(t) for t in self.data[1].values()]
        self.assertEqual([i+1 for i,t in enumerate(weeks) if t.required_growth>t.actual_growth],[8])
        self.assertEqual([i+1 for i,t in enumerate(weeks) if t.fee_gap<0],[8])
