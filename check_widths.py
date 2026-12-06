# -*- coding: utf-8 -*-
"""check_widths.py — 每次改 UI 之後，一次過出三個寬度截圖

Desmond 2026-12-06：「以後你要針對 iPhone iPad 電腦做調整，
唔可以再有咁既情況。」

所以唔可以再只用一個寬度睇。用法：
    python check_widths.py nel screener leaders
輸出：cache/widths/<page>_<width>.png

原理：iframe 係獨立 viewport，所以 390 就真係 390 CSS px，
唔會好似 --window-size 咁被最小窗寬托住。
"""
from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "cache", "widths")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "https://desmondddkey.github.io/trading-desk"
WIDTHS = [(390, 844, "iphone"), (768, 1024, "ipad"), (1024, 768, "ipad-l"), (1440, 900, "desktop")]


def shoot(page: str, w: int, h: int, tag: str) -> str:
    os.makedirs(OUT, exist_ok=True)
    frame = os.path.join(OUT, f"_f_{page}_{tag}.html")
    with open(frame, "w", encoding="utf-8") as f:
        f.write('<!doctype html><html><body style="margin:0;background:#000">'
                f'<iframe src="{BASE}/{page}.html" width="{w}" height="{h}" '
                'style="border:0;display:block"></iframe></body></html>')
    png = os.path.join(OUT, f"{page}_{tag}_{w}.png")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    f"--window-size={w + 10},{h + 20}", "--virtual-time-budget=9000",
                    f"--screenshot={png}", f"file:///{frame.replace(os.sep, '/')}"],
                   capture_output=True, timeout=180)
    return png


def main(argv: list[str]) -> int:
    pages = argv[1:] or ["nel", "screener"]
    for page in pages:
        for w, h, tag in WIDTHS:
            p = shoot(page, w, h, tag)
            print(f"{page:10} {tag:9} {w:5} -> {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
