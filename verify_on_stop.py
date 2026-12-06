# -*- coding: utf-8 -*-
"""verify_on_stop.py — 收工前一次過驗證（Desmond 2026-12-06 選「1」）

一個入口，固定跑五步，任何一步失敗就停：
  ① 編譯所有被改過嘅 *.py（py_compile）
  ② build_site.py（重生全部頁）
  ③ deploy.py（push 去 GitHub Pages）
  ④ check_widths.py（390／768／1024／1440 四寬度截圖）
  ⑤ 印出證據：每步 exit code、✓ 數量、截圖路徑

用法：
    python verify_on_stop.py                # 全部
    python verify_on_stop.py --no-deploy    # 只 build + 截圖
    python verify_on_stop.py --pages nel screener leaders screenwall

★ 唔會改任何數據：只 build／push／截圖。
★ deploy 後要等 CDN：步驟④會 sleep 150 秒先截。
"""
from __future__ import annotations

import argparse
import os
import py_compile
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
DEFAULT_PAGES = ["nel", "screener", "leaders", "screenwall"]
CDN_WAIT = 150


def run(cmd: list[str], cwd: str = HERE, timeout: int = 1800) -> tuple[int, str]:
    env = dict(os.environ)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONPATH"] = ""
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env, timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def step(name: str, cmd: list[str], timeout: int = 1800) -> str:
    t0 = time.time()
    rc, out = run(cmd, timeout=timeout)
    dt = time.time() - t0
    tail = [L for L in out.strip().split("\n") if L.strip()][-3:]
    print(f"{'✓' if rc == 0 else '✗'} {name}  rc={rc}  {dt:.0f}s")
    for L in tail:
        print("   " + L[:150])
    if rc != 0:
        raise SystemExit(f"{name} 失敗（rc={rc}）")
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-deploy", action="store_true")
    ap.add_argument("--pages", nargs="*", default=DEFAULT_PAGES)
    a = ap.parse_args(argv[1:])

    # ① 編譯所有 .py（快速語法閘）
    bad = []
    for f in sorted(os.listdir(HERE)):
        if not f.endswith(".py") or f.startswith("_"):
            continue
        try:
            py_compile.compile(os.path.join(HERE, f), doraise=True)
        except py_compile.PyCompileError as e:
            bad.append(f"{f}: {str(e).splitlines()[-1][:100]}")
    print(f"{'✓' if not bad else '✗'} py_compile  {len(bad)} 個失敗")
    if bad:
        for b in bad:
            print("   " + b)
        return 1

    # ② build
    out = step("build_site", [PY, "-X", "utf8", "build_site.py"], timeout=1800)
    print(f"   頁數 ✓ = {out.count('✓')}")

    # ③ deploy
    if not a.no_deploy:
        step("deploy", [PY, "-X", "utf8", "deploy.py"], timeout=600)
        print(f"   等 CDN {CDN_WAIT}s …")
        time.sleep(CDN_WAIT)

    # ④ 四寬度截圖
    step("check_widths", [PY, "-X", "utf8", "check_widths.py"] + a.pages, timeout=900)
    d = os.path.join(HERE, "cache", "widths")
    shots = sorted(f for f in os.listdir(d) if f.endswith(".png") and f.split("_")[0] in a.pages)
    print(f"✓ 截圖 {len(shots)} 張（cache/widths/）")
    for s in shots[-8:]:
        print("   " + s)
    print("\n完成：build → deploy → 四寬度截圖，全部有 exit code 證據。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
