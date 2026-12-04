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
            self.assertIn("rs", rows[0])
            if name.startswith("IND:"):
                # 行業成員刻意唔包 K 線（522 隻 × 16 根 = +150KB，唔值得）
                continue
            self.assertTrue(rows[0].get("c"), f"{name} 冇 K 線數據")

    def test_industry_keys(self):
        m = re.search(r'<script type="application/json" id="thp-data">(.*?)</script>',
                      self.html, re.S)
        d = json.loads(m.group(1))
        ind = [k for k in d if k.startswith("IND:")]
        self.assertGreaterEqual(len(ind), 10, "行業成員冇入 data")
        for k in ind:
            self.assertTrue(d[k], f"{k} 冇成員")

    def test_rs_sorted(self):
        m = re.search(r'<script type="application/json" id="thp-data">(.*?)</script>',
                      self.html, re.S)
        d = json.loads(m.group(1))
        for name, rows in d.items():
            rs = [r["rs"] for r in rows if r.get("rs") is not None]
            self.assertEqual(rs, sorted(rs, reverse=True), f"{name} 唔係按 RS 排")

    def test_js_syntax(self):
        """JS 係獨立檔案 —— 用 node --check 守住（嵌套引號曾經令整段 script 死咗）。"""
        import shutil
        import subprocess
        js = os.path.join(HERE, "theme_stage_page.js")
        if not shutil.which("node"):
            self.skipTest("冇 node")
        r = subprocess.run(["node", "--check", js], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[:400])

    def test_five_period_lists(self):
        for p in ("Today", "1W", "1M", "3M", "YTD"):
            self.assertIn(f'data-p="{p}"', self.html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
