# RS Leader Tracker — Phase 1 MVP

Paper trading only。唔接券商、唔落單。

## 行

```bash
cd rs-leader
python3 server.py
```

開 http://127.0.0.1:8787

前端只讀後端 cache。行情來自 Yahoo Finance chart／spark（可能延遲），掃描池來自 NEL `filtered_universe` 公開 CSV。

## 公式

全站只用 `engine/formulas.py`。EXT 係：

`((價 − SMA50) ÷ SMA50) ÷ (ATR14 ÷ 價)`

舊交易台 ATRX `(價 − SMA50) ÷ ATR14` 只留作對賬，唔入判斷。

## Phase

而家係 Phase 1：數據管道、全池指標、Market Gate、主題／Group Move、四 playbook、四問首屏、Alert、持倉 outcome、FOCUS EXT。

Phase 2／3 分頁可以撳入，但會標未開工，唔出半套掃描。
