# -*- coding: utf-8 -*-
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import formulas as F


class FormulaTest(unittest.TestCase):
    def test_ext_hand(self):
        # 價 110、SMA50 100、ATR14 5
        # %gain=0.10，ATR%=5/110，EXT=0.10/(5/110)=2.2
        ext = F.ext_value(110, 100, 5)
        self.assertAlmostEqual(ext, 2.2, places=6)
        self.assertEqual(F.ext_zone(ext), "yellow")
        self.assertEqual(F.ext_zone(4.01), "extended")
        self.assertEqual(F.ext_zone(7.01), "orange")
        self.assertEqual(F.ext_zone(-0.2), "neg")

    def test_ext_missing_not_zero(self):
        self.assertIsNone(F.ext_value(110, None, 5))
        self.assertIsNone(F.rvol50([1, 2, 3]))

    def test_ema_seed_is_sma(self):
        vals = [1, 2, 3, 4, 5]
        out = F.ema(vals, 3)
        self.assertIsNone(out[0])
        self.assertIsNone(out[1])
        self.assertAlmostEqual(out[2], 2.0)
        k = 2 / 4
        self.assertAlmostEqual(out[3], 4 * k + 2 * (1 - k))

    def test_rs_percentile_bounds(self):
        pool = [1, 2, 3, 4]
        self.assertAlmostEqual(F.percentile_0_99(1, pool), 0)
        self.assertAlmostEqual(F.percentile_0_99(4, pool), 99)

    def test_shares_cap_and_brake(self):
        # 本金 100000，風險 0.4%，每股風險 1 → 400 股；25% cap = 250 股如果價 100
        n = F.shares_for(100000, 0.4, 100, 99, brake=False)
        self.assertEqual(n, 250)
        n2 = F.shares_for(100000, 0.4, 100, 99, brake=True)
        # 風險減半後 200 股，仍低過 25% cap 250
        self.assertEqual(n2, 200)

    def test_target_ext7(self):
        ma, atr = 100.0, 4.0
        p = F.price_at_ext(ma, atr, 7)
        ext = F.ext_value(p, ma, atr)
        self.assertAlmostEqual(ext, 7.0, places=5)

    def test_quad_witching(self):
        import datetime as dt
        # 2026-12 第三個星期五係 18 號
        self.assertTrue(F.is_quad_witching(dt.date(2026, 12, 18)))
        self.assertFalse(F.is_quad_witching(dt.date(2026, 12, 31)))

    def test_tight_clamp(self):
        high = [10] * 10
        low = [10] * 10
        self.assertEqual(F.tight_score(high, low, 1), 100)


if __name__ == "__main__":
    unittest.main()
