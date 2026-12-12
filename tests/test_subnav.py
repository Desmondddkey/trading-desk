# -*- coding: utf-8 -*-
"""test_subnav.py — 子分頁 pill bar 契約（subnav.py 係唯一實作）。

三個實際踩過嘅坑，每個一條測試：
 1. bar() 只可以有一個 on；pane 嘅 on 由參數決定 —— 唔准靠 JS 猜第幾個（舊實作係
    ids=["thPanel",...] 位置對應，加一個 pane 就會靜靜錯位）。
 2. inline <script> 喺 bar 之前執行 → 直接 querySelectorAll('.nx-sub') 綁唔到後面嘅 bar。
    實測：Market 分頁撳得動、Theme 分頁全部撳唔動。SCRIPT 必須等 DOMContentLoaded，
    而且同一個 bar 只綁一次（nxBound）。
 3. JS 語法用 node --check 守住（呢個 repo 冇 bundler，語法錯只會靜靜死）。
"""
import os
import re
import shutil
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import subnav                                                     # noqa: E402


class TestSubnav(unittest.TestCase):
    def test_bar_only_one_on(self):
        h = subnav.bar([("a", "A"), ("b", "B")], on="b")
        self.assertEqual(h.count('class="on"'), 1)
        self.assertIn('data-sub="b" class="on">B<', h)

    def test_bar_default_first(self):
        h = subnav.bar([("x", "X"), ("y", "Y")])
        self.assertIn('data-sub="x" class="on"', h)

    def test_pane_flag(self):
        self.assertTrue(subnav.pane("k", "body", on=True).startswith(
            '<div class="nx-pane on" data-sub="k">'))
        self.assertTrue(subnav.pane("k", "body").startswith(
            '<div class="nx-pane" data-sub="k">'))
        self.assertEqual(subnav.pane_open("k"), '<div class="nx-pane" data-sub="k">')

    def test_script_waits_for_dom(self):
        self.assertIn("DOMContentLoaded", subnav.SCRIPT,
                      "inline script 喺 bar 之前執行，唔等 DOM 就綁唔到 bar")
        self.assertIn("nxBound", subnav.SCRIPT, "兩段 script 會重複綁同一個 bar")

    def test_js_syntax(self):
        if not shutil.which("node"):
            self.skipTest("冇 node")
        m = re.search(r"<script>(.*)</script>", subnav.SCRIPT, re.S)
        self.assertIsNotNone(m)
        js = m.group(1)
        tmp = os.path.join(HERE, "cache", "_subnav_check.js")
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(js)
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[:400])

    # ── 兩個 panel 真係用同一個實作（唔准有人手寫第二條 bar）──
    def _src(self, name):
        with open(os.path.join(HERE, name), encoding="utf-8") as f:
            return f.read()

    def test_market_uses_subnav(self):
        s = self._src("nel_home.py")
        self.assertEqual(s.count("_sn.pane_open("), 5, "Market 應該 5 個子分頁")
        self.assertIn("_sn.bar(", s)
        for k in ("m1", "m2", "m3", "m4", "m5"):
            self.assertIn(f'_sn.pane_open("{k}"', s)

    def test_theme_uses_subnav_and_label(self):
        s = self._src("theme_stage_page.py")
        self.assertIn("_sn.bar(", s)
        self.assertIn('("th", "Theme")', s, "第一粒 pill 要叫 Theme，跟返底部 nav")
        self.assertNotIn('data-ml="0"', s, "舊嘅位置對應機制應該已經移除")

    def test_link_pill(self):
        """三格 tuple = 跳頁連結（唔會 toggle），唔可以當 pane key。"""
        h = subnav.bar([("a", "A"), ("x", "輪動", "sectorrot.html")])
        self.assertIn('<a href="sectorrot.html">輪動</a>', h)
        self.assertIn('data-sub="a" class="on"', h)
        self.assertEqual(h.count("data-sub="), 1, "連結 pill 唔應該有 data-sub")

    def test_theme_has_four_page_links(self):
        """2026-12-12：行業輪動／行業輪動 v2／RS THEME／Sectors 搬入 Theme 子分頁 bar。"""
        s = self._src("theme_stage_page.py")
        for href in ("sectorrot.html", "sectorrot2.html", "rsboard.html", "sectors.html"):
            self.assertIn(f'"{href}"', s, f"Theme bar 缺 {href}")
        self.assertNotIn('("sectorrot", "行業輪動")', s)

    def test_sidebar_theme_group_removed(self):
        """同一件事只出現一次：側欄唔可以再重複嗰 4 個入口。"""
        bs = self._src("build_site.py")
        self.assertNotIn('("_link", None, "RS THEME", "rsboard.html")', bs)
        self.assertNotIn('("_grp", "主題"),', bs)

    def test_no_second_toggle_implementation(self):
        """唔准喺個別頁面再寫第二個 toggle（同 sortable.js 同一原則）。"""
        for name in ("nel_home.py", "theme_stage_page.py"):
            s = self._src(name)
            self.assertNotIn("ml-tabs", s)


if __name__ == "__main__":
    unittest.main(verbosity=2)
