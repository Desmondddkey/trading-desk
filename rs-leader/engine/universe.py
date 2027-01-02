# -*- coding: utf-8 -*-
"""掃描池 = NEL scan file ∪ 種子名單。種子只保證睇得見，唔係推介。"""
from __future__ import annotations

WATCHLIST = [
    "SAIL", "PANW", "NTSK", "FTNT", "BB", "SHOP", "ANT", "CHWY", "IBM", "RBLX",
    "CSCO", "CELH", "SPCX", "APP", "META", "LSCC", "ABNB", "ZS", "CRWD",
]

GURU = [
    "SHOP", "CVNA", "NAVN", "FIGS", "META", "CSCO", "PLTR", "APP", "PDD", "MPWR",
    "COHR", "UI", "RKT", "GFI", "ATI", "U", "LSCC", "FTAI", "SAIL", "CHWY",
    "QLYS", "KOD", "ANF", "AAON", "SPHR", "RELY", "AXGN", "LIFE", "SG", "SPCX",
    "FTNT", "ABNB", "CPNG", "WWD", "PTGX", "CELH", "EAT", "ALKS", "RAL", "PI",
    "KLAR", "DNTH", "TREX", "TPC", "LFTO", "RLAY", "IRTC", "GRDN", "ATEN", "BKD",
]

FIFTY = [
    "PANW", "NTSK", "LSCC", "NAVN", "BB", "ANF", "S", "FTNT", "FFIV", "RAL",
    "CSCO", "TENB", "OKTA", "SN", "FROG", "SHOP", "CDW", "ANET", "ZS", "ABNB",
    "NET", "DBX", "CHYM", "MBGL", "RBLX", "SPOT", "SAIL", "ZETA", "BOX", "GEN",
    "DOCU", "RBRK", "CRWD", "PLTR", "GTLB", "VVV", "U", "QNT", "IOT", "MTCH",
    "PCOR", "VRSK", "PAYC", "ENTG", "CHKP", "P", "META", "VIK", "BBY", "CROX",
]

FOCUS = {
    "後量子密碼學 PQC": ["CSCO", "LSCC", "QNT", "FFIV", "IBM", "AKAM"],
    "網絡安全": ["S", "SAIL", "TENB", "BB", "ATEN", "NTSK", "PANW", "FTNT", "RBRK", "CRWD", "OKTA", "NET"],
    "遊戲與廣告科技": ["RBLX", "LFTO", "U", "APP", "TTWO", "MGNI"],
    "AI 變現與代理式商務": ["META", "SHOP", "GOOGL", "AMZN", "DASH", "ABNB"],
    "企業數據基礎設施與儲存": ["P", "NTAP"],
    "半導體與 AI 網絡": ["AVGO", "COHR", "ENTG", "AMD", "ANET"],
    "生技": ["XBI", "GH", "ABCL", "MRNA", "TVTX", "TGTX", "ONC"],
    "精選軟件與網際網絡": ["NAVN", "DOCU", "PCOR", "SPOT"],
    "近期 IPO": ["SPCX", "ANT", "CHYM", "AMTM", "FRVO"],
}

SUNDAY = ["IONQ", "CEG", "LITE"]
LEVERED = ["SPCH", "TQQQ", "SOXL", "UPRO", "TECL", "NVDL", "TSLL", "LABU", "MSTU"]
GATE = ["QQQ", "SPY", "IWM", "RSP", "HYG", "^VIX"]
MACRO = ["ORCL", "NVDA", "CRWV", "MSFT", "META", "AVGO", "HYG", "JNK", "LQD", "TLT", "^TNX"]

# 行業 → 主題。FOCUS 鎖定主題優先。
INDUSTRY_THEME = {
    "Packaged Software": "精選軟件與網際網絡",
    "Internet Software/Services": "精選軟件與網際網絡",
    "Information Technology Services": "精選軟件與網際網絡",
    "Data Processing Services": "企業數據基礎設施與儲存",
    "Computer Processing Hardware": "企業數據基礎設施與儲存",
    "Computer Peripherals": "企業數據基礎設施與儲存",
    "Semiconductors": "半導體與 AI 網絡",
    "Electronic Production Equipment": "半導體與 AI 網絡",
    "Electronic Components": "半導體與 AI 網絡",
    "Pharmaceuticals: Major": "生技",
    "Pharmaceuticals: Other": "生技",
    "Biotechnology": "生技",
    "Medical Specialties": "生技",
    "Movies/Entertainment": "遊戲與廣告科技",
    "Broadcasting": "遊戲與廣告科技",
    "Cable/Satellite TV": "遊戲與廣告科技",
    "Internet Retail": "AI 變現與代理式商務",
    "Specialty Stores": "零售與消費",
    "Apparel/Footwear": "零售與消費",
    "Restaurants": "零售與消費",
    " Aerospace & Defense": "航天與國防",
    "Aerospace & Defense": "航天與國防",
}


def focus_names():
    out = []
    for names in FOCUS.values():
        out.extend(names)
    return out


def focus_theme_of(ticker: str):
    for theme, names in FOCUS.items():
        if ticker in names:
            return theme
    return None


def seed_names():
    names = []
    for group in (WATCHLIST, GURU, FIFTY, focus_names(), SUNDAY):
        for t in group:
            if t not in names:
                names.append(t)
    return names


def list_counts():
    return {
        "watchlist": len(WATCHLIST),
        "guru": len(GURU),
        "fifty": len(FIFTY),
        "focusThemes": len(FOCUS),
        "focus": len(focus_names()),
        "sunday": len(SUNDAY),
        "levered": len(LEVERED),
    }


def theme_of(ticker: str, industry: str | None) -> str:
    locked = focus_theme_of(ticker)
    if locked:
        return locked
    if industry and industry in INDUSTRY_THEME:
        return INDUSTRY_THEME[industry]
    if industry:
        return industry
    return "未分類"
