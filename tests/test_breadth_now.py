# -*- coding: utf-8 -*-
"""test_breadth_now.py — Market Breadth 契約測試。

唔驗「今日幾多 %」（state），只驗：
  1. 五條比率齊全，pct 介乎 0-100 或 None
  2. up/down 係非負整數，而且 pct ≈ up/(up+down)
  3. Stage 分佈存在，四階段加起來 = covered
  4. as_of 係真實日期字串
"""
import io
import json
import os
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(HERE, "data", "breadth_now.json")
KEYS = ["nhnl", "ad", "open", "vol", "mv4"]


@unittest.skipUnless(os.path.exists(F), "未跑過 breadth_now.py")
class TestBreadthNow(unittest.TestCase):
    def setUp(self):
        with io.open(F, encoding="utf-8") as f:
            self.d = json.load(f)

    def test_keys(self):
        self.assertEqual(self.d["status"], "OK")
        self.assertEqual([i["key"] for i in self.d["items"]], KEYS)
        self.assertRegex(self.d["as_of"], r"^\d{4}-\d{2}-\d{2}$")

    def test_counts_and_pct(self):
        for it in self.d["items"]:
            self.assertGreaterEqual(it["up"], 0)
            self.assertGreaterEqual(it["down"], 0)
            p = it["pct"]
            if p is None:
                self.assertEqual(it["up"] + it["down"], 0, it["key"])
                continue
            self.assertTrue(0 <= p <= 100, it["key"])
            self.assertAlmostEqual(p, 100.0 * it["up"] / (it["up"] + it["down"]),
                                   delta=0.6, msg=it["key"])

    def test_stage_sums(self):
        st = self.d.get("stage") or {}
        if not st:
            self.skipTest("未取得階段數據")
        self.assertEqual(sum(st["counts"].values()), st["covered"])

    def test_universe(self):
        self.assertGreater(self.d["universe"], 100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
