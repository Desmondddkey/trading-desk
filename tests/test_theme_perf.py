# -*- coding: utf-8 -*-
"""test_theme_perf.py — 契約測試：主題表現榜嘅結構一致性。

唔驗「今日邊個主題第一」（state，日日變），只驗：
  1. 五個期間齊全，每個主題都有 key（值可以係 None = 歷史不足）
  2. 顯示嘅主題成員數 ≥ MIN_N，唔夠數嘅入 dropped 而唔係靜靜消失
  3. 數值係有限數字，冇 NaN／inf（NaN 會令排序同 bar 寬度靜靜壞掉）
  4. as_of 係真實交易日字串
"""
import io
import json
import math
import os
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(HERE, "data", "theme_perf.json")


@unittest.skipUnless(os.path.exists(F), "未跑過 theme_perf.py")
class TestThemePerf(unittest.TestCase):
    def setUp(self):
        with io.open(F, encoding="utf-8") as f:
            self.d = json.load(f)

    def test_shape(self):
        d = self.d
        self.assertEqual(d["status"], "OK")
        self.assertEqual(d["periods"], ["Today", "1W", "1M", "3M", "YTD"])
        self.assertGreaterEqual(len(d["themes"]), 10)
        self.assertRegex(d["as_of"], r"^\d{4}-\d{2}-\d{2}$")

    def test_every_theme_has_all_periods(self):
        for t in self.d["themes"]:
            for p in self.d["periods"]:
                self.assertIn(p, t["r"], f'{t["name"]} 缺 {p}')

    def test_min_members(self):
        mn = self.d["min_n"]
        for t in self.d["themes"]:
            self.assertGreaterEqual(t["n"], mn, t["name"])
        for t in self.d.get("dropped") or []:
            self.assertLess(t["n"], mn, t["name"])

    def test_numbers_finite(self):
        for t in self.d["themes"]:
            for p, v in t["r"].items():
                if v is None:
                    continue
                self.assertTrue(math.isfinite(v), f'{t["name"]} {p} 唔係有限數')
                self.assertLess(abs(v), 1000, f'{t["name"]} {p} 明顯爆數')

    def test_at_least_one_sorted_period(self):
        vals = [t["r"]["1M"] for t in self.d["themes"] if t["r"]["1M"] is not None]
        self.assertGreaterEqual(len(vals), 5, "1M 可比較主題太少")


if __name__ == "__main__":
    unittest.main(verbosity=2)
