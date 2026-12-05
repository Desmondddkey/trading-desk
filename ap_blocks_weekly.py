# -*- coding: utf-8 -*-
"""ap_blocks_weekly.py — 每週六 A+ 區塊報告（Telegram + Notion）

Desmond 2026-12-05：「我想將呢個爆發既區做成我既 EDGE 並每週六話返比我知」

輸出順序：
  ① 本週報告（Telegram 訊息本體）
  ② Notion status（成功／失敗都要講）
判準喺 ap_blocks.py 寫死：日數 ≥3 = 持續流入；只有 1 日 = 單日事件。
"""
from __future__ import annotations

import sys

import ap_blocks as A


def main() -> int:
    rows, new_blocks, span = A.weekly_rows(7)
    print(A.weekly_report(7))
    if not rows:
        return 0
    try:
        import ap_blocks_notion as N
        msg = N.push(rows, span)
        print("")
        print(f"📓 {msg}")
    except Exception as e:                                   # noqa: BLE001
        # 失敗要出聲：Notion 寫唔到 ≠ 冇數據
        print("")
        print(f"⚠️ Notion 未寫入：{type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
