# -*- coding: utf-8 -*-
"""每個指標嘅定義、公式、來源。撳入去要見到。"""

DEFS = {
    "EXT": {
        "name": "EXT",
        "formula": "EXT = ((價 − SMA50) ÷ SMA50) ÷ (ATR14 ÷ 價) = %Gain From MA ÷ ATR%",
        "source": "Yahoo Finance 日線，自計 SMA50 同 ATR14（True Range 14 日簡單平均）",
        "delay": "可能延遲",
        "note": "0–2 綠區；2–4 黃區；>4 延伸唔追；>7 橙區分批賣。負 EXT 係跌穿 50MA，唔係入場區。EXT 係位置尺，唔係突破預測器。舊站 ATRX=(價−SMA50)÷ATR14，同呢條尺唔同，全站唔用 ATRX。",
    },
    "RS": {
        "name": "RS Score",
        "formula": "RS(n)=個股 ret(n)−SPY ret(n)，百分點。複合=RS1M×0.5+RS3M×0.3+RS6M×0.2，再取全池百分位 0–99。",
        "source": "Yahoo 日線，基準 SPY，按交易日對齊",
        "delay": "可能延遲",
        "note": "≥80 leader；≥90 強；≥95 頂尖；≥97 入 97 Club。RS1M≤0 且 RS3M≤0 為 RS 弱。",
    },
    "RVOL": {
        "name": "RVOL",
        "formula": "日線 RVOL50=今日量÷前 50 日平均量（唔計今日）。盤中 projected=今日累計量÷歷史同時段佔比÷50 日均量。EDGE 專用 RVOL20 含今日，Phase 1 唔顯示。",
        "source": "Yahoo 日線＋5 分鐘（5 日，歷史有限）",
        "delay": "可能延遲",
        "note": "三個口徑唔准撈亂。事件量日唔可以單獨過 RVOL。指數調整生效日未接駁。",
    },
    "TIGHT": {
        "name": "TIGHT",
        "formula": "clamp(100×(1−(10 日高低盒÷ATR50)÷6), 0, 100)。≥45 Alert 硬條件。Loose：10 日 range>3.2×ADR%。",
        "source": "Yahoo 日線。ATR50=True Range 50 日簡單平均。",
        "delay": "可能延遲",
        "note": "ADR%=近 20 日 (高−低)÷收市 平均×100，至少 10 日。",
    },
    "GATE": {
        "name": "Market Gate",
        "formula": "QQQ25 SPY25 HYG20 IWM10 RSP10；企上 200MA 30%、50MA 40%、20MA 30%。VIX10＝水平分 60%＋趨勢分 40%。≥65 GREEN 0.4%；40–64 YELLOW 0.2%；<40 RED 0.1% probe。",
        "source": "Yahoo：QQQ SPY IWM RSP HYG ^VIX",
        "delay": "可能延遲",
        "note": "Breadth 只顯示，掃描池 proxy，唔入分。已知缺陷：50MA 懸崖、200MA 權重、breadth universe、HYG 絕對位。RED 回測有效；其餘門檻未驗證。",
    },
    "STAGE": {
        "name": "Stage",
        "formula": "價>150MA 且 20 日斜率>0.3 ATR＝S2；價>150MA＝S3；價≤150MA 且（斜率<−0.3 或低過 150MA 2 ATR）＝S4；其餘 S1；不足 S0。",
        "source": "自建尺，日線",
        "delay": "可能延遲",
        "note": "自建尺。Nasdaq-100 週線 Stage 板屬 Phase 3。",
    },
    "GROUP": {
        "name": "Group Move",
        "formula": "象限分＋rankScore 百分位×8＋企上 9 週 EMA 比例×8＋RS≥70 比例×7，滿分 35。",
        "source": "掃描池成員，主題至少 3 隻先出統計",
        "delay": "可能延遲",
        "note": "孤立無援唔可以入 Alert。主題＝FOCUS 鎖定名單優先，其餘用 NEL 行業映射。",
    },
}
