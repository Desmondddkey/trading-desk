# -*- coding: utf-8 -*-
"""test_screener_columns.py — 守護：Screener 表頭數量 = 每行儲存格數量

為咩要有呢個測試（SOUL §8.5）
────────────────────────────
2026-12-05 事故：加「板塊RS」時只改咗表頭，<td> 冇加到（replace 因為
尾隨空格唔 match，靜靜失敗）。結果整張表每個欄位向左移一格 ——
RS 上面顯示代號、代號上面顯示行業，睇落好似「RS 變咗名」。
同一次亦發現 RS 儲存格重複加咗兩次。

呢個測試把「欄數一致」變成機械斷言：任何一邊加欄而另一邊漏咗 = 紅。
"""
import os
import re
import sys

WEB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if WEB not in sys.path:
    sys.path.insert(0, WEB)


def _page():
    import screener_page
    return screener_page.build()[1]


def test_header_cell_count_matches():
    b = _page()
    tbl = re.search(r"<table class=\"scr-tbl\".*?</table>", b, re.S).group(0)
    ths = re.findall(r"</th>", tbl)
    first = re.search(r"<tbody>(.*?)</tr>", tbl, re.S).group(1)
    tds = re.findall(r"</td>", first)
    assert len(ths) == len(tds), f"表頭 {len(ths)} 欄 vs 資料列 {len(tds)} 格 —— 欄位會向左移"


def test_rs_is_first_column():
    b = _page()
    heads = re.findall(r'<th title="[^"]*">([^<]+)</th>', b)
    assert heads[:3] == ["RS", "代號", "行業"], f"欄序唔對：{heads[:4]}"


def test_atrx_renamed_ext():
    b = _page()
    heads = re.findall(r'<th title="[^"]*">([^<]+)</th>', b)
    assert "EXT" in heads and "ATRX" not in heads, "ATRX 未改名做 EXT"


def test_account_default_20000():
    b = _page()
    assert 'id="fAcct"' in b
    m = re.search(r'id="fAcct"[^>]*value="(\d+)"', b)
    assert m and m.group(1) == "20000", f"帳戶淨值預設應為 20000，實為 {m.group(1) if m else '—'}"


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"  ok   {name}")
            except AssertionError as e:
                print(f"  FAIL {name}: {e}")
                fails += 1
    print("ALL OK" if not fails else "FAILED")
    sys.exit(1 if fails else 0)
