from pathlib import Path
import csv
import struct
import sys
import tempfile
import unittest
from fractions import Fraction as F

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT/"skills/business-charts/scripts"
A,B = ROOT/"case/business.csv",ROOT/"case/totals.csv"
sys.path.insert(0,str(BIN))
import plot
from decompose import load,analyze


def pixels(path):
    with path.open("rb") as f:
        header=f.read(24)
    return struct.unpack(">II",header[16:24])


class PublishedTest(unittest.TestCase):
    def test_published_size(self):
        figures=list((ROOT/"case/figures").glob("*.png"))
        self.assertEqual(len(figures),5)
        self.assertEqual({pixels(path) for path in figures},{(2240,1240)})

    def test_existing_path(self):
        with self.assertRaises(FileExistsError):
            plot.build(A,B,ROOT/"case")

    def test_bad_parameters(self):
        for amount in ("-1","NaN","inf","0.0000000001","20%","abc"):
            with self.assertRaises(ValueError):
                plot.decimal_amount(amount)


class RenderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import figures
            cls.charts=figures
            cls.font=figures.fonts()
        except (ImportError,RuntimeError) as e:
            raise unittest.SkipTest(str(e))

    def setUp(self):
        self.path=tempfile.TemporaryDirectory()
        self.addCleanup(self.path.cleanup)
        self.tmp=Path(self.path.name)

    def test_rebuild(self):
        files=plot.build(A,B,self.tmp/"images",example=True)
        self.assertEqual(len(files),5)
        self.assertEqual({pixels(i) for i in files},{(2240,1240)})

    def test_different_business(self):
        # 第一类占比上升，最后一周所有收入同比均为正。检查不会沿用案例结论。
        da,db=self.tmp/"test.csv",self.tmp/"totals.csv"
        with da.open("w",newline="",encoding="utf-8") as a,db.open("w",newline="",encoding="utf-8") as b:
            detail,totals=csv.writer(a),csv.writer(b)
            detail.writerow(A.read_text(encoding="utf-8").splitlines()[0].split(","))
            totals.writerow(B.read_text(encoding="utf-8").splitlines()[0].split(","))
            for w in range(1,9):
                detail.writerow([w,"单次课",300,30,420+w,41+w])
                detail.writerow([w,"月卡",350,35,380,39])
                detail.writerow([w,"年卡",350,14,350,15])
                totals.writerow([w,1000,79,1150+w,95+w])
        files=plot.build(da,db,self.tmp/"fresh",swap=["年卡","单次课","60","20","25"])
        self.assertEqual(len(files),5)
        self.assertEqual({pixels(i) for i in files},{(2240,1240)})
        inputs=load(da,db)
        r=analyze(*inputs,5,8)
        weeks=analyze(*inputs,8,8)
        chart=self.charts.category(self.font,r,weeks)
        words=''.join(t.get_text() for t in chart.ax.texts)
        self.assertIn("单次课",words)
        self.assertNotIn("虚构数据",words)
        self.assertNotIn("酒店",words)
        self.assertNotIn("少收",words)
        with self.assertRaises(ValueError):
            self.charts.choice(self.font,r)

    def test_unprofitable_even_if_all_new(self):
        r=analyze(*load(A,B),5,8)
        c=self.charts.scenario(self.font,r,"酒店","车票",F(100),F(1),F(1,5))
        self.assertTrue(any("也补不回" in t.get_text() for t in c.ax.texts))
        c.save(self.tmp/"always.png")

    def test_invalid_scenario_no_partial_output(self):
        path=self.tmp/"missing"
        with self.assertRaises(ValueError):
            plot.build(A,B,path,swap=["车票","不存在","30","30","0"])
        self.assertFalse(path.exists())

    def test_collision(self):
        c=self.charts.Canvas(self.font,"示例","说明","注释")
        c.text(200,200,"一")
        c.text(200,200,"二")
        with self.assertRaisesRegex(ValueError,"重叠"):
            c.save(self.tmp/"bad.png")
        self.assertFalse((self.tmp/"bad.png").exists())
