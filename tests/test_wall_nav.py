# -*- coding: utf-8 -*-
"""test_wall_nav.py — Stock Wall 鍵盤／滑動導覽 + Scan tab 跳頁契約。

Desmond 2026-12-12：
  「如果網頁可以用透過鍵盤左右鍵，手機可以透過向左向右滑，選上一個及下一個」
  「係 setup 到向下選，如果係 RS leader 類到向下」
  「之後我禁左 scan 需要幫我跳去呢頁」
  「係 scan 到加返呢個 rs before price scan」

呢幾條都係「撳落去/按落去要真係做嘢」嘅互動契約：
  · ←/→ + 左右滑 = 上一隻／下一隻（focus 卡）
  · ↑/↓ = 上一個／下一個 preset，只喺當前組別（Setup 類 / RS Leader 類）內轉
  · 底部 nav 嘅 Scan = 真連結去 screenwall.html（唔再係 in-page panel）
  · RS Before Price 喺 wall + screener 都要有 preset
"""
import io
import os
import re
import shutil
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import wall_page                                                   # noqa: E402


def _src(name):
    with io.open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


class TestWallNav(unittest.TestCase):
    def setUp(self):
        self.js = wall_page.JS

    def test_arrow_keys(self):
        for k in ("ArrowRight", "ArrowLeft", "ArrowDown", "ArrowUp"):
            self.assertIn(k, self.js, f"{k} 未接")

    def test_swipe(self):
        self.assertIn("touchstart", self.js)
        self.assertIn("touchend", self.js)
        self.assertIn("_touching", self.js, "要有 fling 守門，唔係每個 touch 都轉")

    def test_focus_model(self):
        self.assertIn("focusCard", self.js)
        self.assertIn("wl-focus", self.js)
        self.assertIn("data-tk=", self.js, "卡要有 dataset.tk 才知focus邊隻")

    def test_preset_stepping_within_group(self):
        """↑↓ 只在當前組別內轉：要有 PR_SETUP，並且 RS 類用 RS_LEADER。"""
        self.assertIn("PR_SETUP", self.js)
        self.assertIn("stepPreset", self.js)
        self.assertRegex(self.js, r"inRS\s*\?\s*RS_LEADER\s*:\s*PR_SETUP")

    def test_arrow_ignored_in_form_controls(self):
        """喺 <select>/<input> 內要放行，否則 native 箭頭選項會被搶走。"""
        self.assertIn("'SELECT'", self.js)
        self.assertIn("'INPUT'", self.js)

    def test_js_syntax(self):
        if not shutil.which("node"):
            self.skipTest("冇 node")
        tmp = os.path.join(HERE, "cache", "_wall_page_check.js")
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        with io.open(tmp, "w", encoding="utf-8") as f:
            f.write(self.js)
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[:400])

    def test_rs_before_price_preset(self):
        self.assertIn("RS Before Price", self.js, "wall preset 缺 RS Before Price")
        sp = _src("screener_page.py")
        self.assertIn("'RS Before Price'", sp, "screener preset 缺 RS Before Price")
        se = _src("screener_extra.py")
        self.assertIn('t.append("RS Before Price")', se)
        self.assertIn("rs_before_price", se, "tag 必須用 rs_before_price.hit（唯一判定）")

    def test_scan_tab_links_to_wall(self):
        nh = _src("nel_home.py")
        self.assertIn('data-href="', nh, "Scan tab 要用真連結跳頁")
        self.assertIn("screenwall.html", nh)
        self.assertIn("data-href", nh)


if __name__ == "__main__":
    unittest.main(verbosity=2)
