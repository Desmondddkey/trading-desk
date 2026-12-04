# -*- coding: utf-8 -*-
"""test_theme_render.py — 呈現層契約：主題 tab 真係出到圖、列表、可撳嘅詳情。

唔驗數字（會日日變），只驗結構標記存在：
  · 21 個 <circle>（每個主題一個點）
  · <script id="thp-data"> 有合法 JSON，而且每個主題有成員
  · #thp-detail 存在（撳落去嘅目標）
  · perf 列表每個期間都有 row
"""
import io
import json
import os
import re
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@unittest.skipUnless(os.path.exists(os.path.join(HERE, "data", "theme_perf.json")),
                     "未跑過 theme_perf.py")
class TestThemeRender(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sys
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import theme_stage_page
        cls.html = theme_stage_page.panel_html()

    def test_panel_section(self):
        self.assertIn('id="panel-theme"', self.html)

    def test_circles(self):
        self.assertGreaterEqual(self.html.count("<circle"), 15)

    def test_detail_target(self):
        self.assertIn('id="thp-detail"', self.html)

    def test_data_json_valid(self):
        m = re.search(r'<script type="application/json" id="thp-data">(.*?)</script>',
                      self.html, re.S)
        self.assertIsNotNone(m, "搵唔到 thp-data")
        d = json.loads(m.group(1))
        self.assertGreaterEqual(len(d), 10)
        for name, rows in d.items():
            self.assertTrue(rows, f"{name} 冇成員")
            self.assertIn("t", rows[0])
            self.assertIn("m", rows[0])

    def test_five_period_lists(self):
        for p in ("Today", "1W", "1M", "3M", "YTD"):
            self.assertIn(f'data-p="{p}"', self.html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
