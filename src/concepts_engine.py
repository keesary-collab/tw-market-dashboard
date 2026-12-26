# -*- coding: utf-8 -*-
"""
近半年美股有基本面新概念股 × 台灣關聯供應鏈即時行情與基本面追蹤模組
資料來源：TradingView America / Taiwan Scanner 即時多週期漲跌幅與財報基本面 (TTM / FQ)
"""

# No external dependency required; session is passed in from market_engine

TV_CONCEPT_COLS = [
    "name",
    "description",
    "close",
    "change",
    "Perf.W",
    "Perf.1M",
    "Perf.3M",
    "Perf.6M",
    "Perf.YTD",
    "SMA60",
    "total_revenue_yoy_growth_ttm",
    "total_revenue_yoy_growth_fq",
    "gross_margin_ttm",
    "earnings_per_share_diluted_ttm",
    "price_earnings_ttm",
    "market_cap_basic",
    "return_on_equity_fq",
    "earnings_per_share_basic_fq",
    "earnings_per_share_diluted_fq",
    "book_value_per_share_fq",
    "net_income_fq",
    "total_equity_fq",
    "dividends_yield_current",
]

# 6 大 2026 下半年有實質基本面支撐（正獲利 / 高營收成長）美股新概念主題與台股供應鏈
CONCEPT_THEMES = [
    {
        "id": "ai_power",
        "icon": "⚡",
        "title": "AI 資料中心電力／HVDC 與 BBU 備援",
        "thesis": "AI 機櫃功耗破百 kW，推動 800V 高壓直流 (HVDC)、核能／燃氣發電與 BBU 電池備援成資料中心剛性標配，訂單能見度直達 2027 年。",
        "us_stocks": [
            {"tv": "NYSE:GEV", "symbol": "GEV", "zh": "奇異維諾瓦", "role": "燃氣渦輪與高壓電網龍頭"},
            {"tv": "NYSE:VRT", "symbol": "VRT", "zh": "維諦技術", "role": "資料中心電力與熱管理龍頭"},
            {"tv": "NASDAQ:CEG", "symbol": "CEG", "zh": "星座能源", "role": "AI 雲端核電長約供電龍頭"},
            {"tv": "NYSE:ETN", "symbol": "ETN", "zh": "伊頓", "role": "HVDC 與高壓配電設備大廠"},
        ],
        "tw_stocks": [
            {"tv": "TWSE:2308", "code": "2308", "name": "台達電", "role": "AI 伺服器電源／HVDC 全球龍頭"},
            {"tv": "TWSE:2301", "code": "2301", "name": "光寶科", "role": "AI 伺服器電源與 BBU 模組"},
            {"tv": "TWSE:6781", "code": "6781", "name": "AES-KY", "role": "資料中心 BBU 電池備援主力"},
            {"tv": "TPEX:3211", "code": "3211", "name": "順達", "role": "美系 CSP BBU 電池模組廠"},
            {"tv": "TWSE:1519", "code": "1519", "name": "華城", "role": "外銷北美高壓變壓器重電龍頭"},
            {"tv": "TWSE:1513", "code": "1513", "name": "中興電", "role": "高壓 GIS 配電與電網強韌受惠"},
        ],
    },
    {
        "id": "cpo_optical",
        "icon": "🔆",
        "title": "CPO 矽光子／800G・1.6T 高速光互連",
        "thesis": "AI 叢集高速傳輸突破銅纜極限，800G／1.6T 光收發模組、AEC 與 CPO 共同封裝光學進入量產放量與獲利兌現期。",
        "us_stocks": [
            {"tv": "NYSE:COHR", "symbol": "COHR", "zh": "Coherent", "role": "800G/1.6T 光模組與雷射龍頭"},
            {"tv": "NYSE:FN", "symbol": "FN", "zh": "Fabrinet", "role": "輝達／CSP 高階光模組代工龍頭"},
            {"tv": "NASDAQ:CRDO", "symbol": "CRDO", "zh": "Credo", "role": "AI 資料中心 AEC 高速互連晶片"},
            {"tv": "NASDAQ:MRVL", "symbol": "MRVL", "zh": "邁威爾", "role": "光通訊 DSP 與客製化光電晶片"},
        ],
        "tw_stocks": [
            {"tv": "TWSE:6442", "code": "6442", "name": "光聖", "role": "美系 CSP 資料中心光被動主力"},
            {"tv": "TPEX:3081", "code": "3081", "name": "聯亞", "role": "矽光子連續波雷射磊晶片大廠"},
            {"tv": "TWSE:3450", "code": "3450", "name": "聯鈞", "role": "高速雷射封測與光收發代工"},
            {"tv": "TPEX:4979", "code": "4979", "name": "華星光", "role": "800G 光收發與美系大廠代工"},
            {"tv": "TPEX:3163", "code": "3163", "name": "波若威", "role": "高速光纖被動與 CPO 光路套件"},
            {"tv": "TWSE:3711", "code": "3711", "name": "日月光投控", "role": "CPO 矽光子先進封裝主力"},
        ],
    },
    {
        "id": "ai_cooling_asic",
        "icon": "🧊",
        "title": "AI 液冷散熱／客製化 ASIC 與高階 CCL",
        "thesis": "次世代 GPU 與雲端巨頭自研 ASIC（TPU／Trainium）全面升級液冷散熱、800G 交換器與 M8／M9 高階銅箔基板，高毛利業績爆發。",
        "us_stocks": [
            {"tv": "NASDAQ:AVGO", "symbol": "AVGO", "zh": "博通", "role": "CSP 客製化 AI ASIC 與網通霸主"},
            {"tv": "NASDAQ:ALAB", "symbol": "ALAB", "zh": "Astera Labs", "role": "AI 伺服器 PCIe/CXL 連接晶片"},
            {"tv": "NYSE:ANET", "symbol": "ANET", "zh": "Arista", "role": "雲端資料中心高速乙太交換器"},
            {"tv": "NYSE:MOD", "symbol": "MOD", "zh": "Modine", "role": "資料中心液冷與熱管理系統"},
        ],
        "tw_stocks": [
            {"tv": "TWSE:3017", "code": "3017", "name": "奇鋐", "role": "AI 伺服器液冷散熱模組龍頭"},
            {"tv": "TPEX:3324", "code": "3324", "name": "雙鴻", "role": "液冷板與分歧管主力供應商"},
            {"tv": "TWSE:3653", "code": "3653", "name": "健策", "role": "AI 晶片高階均熱片與散熱元件"},
            {"tv": "TWSE:2383", "code": "2383", "name": "台光電", "role": "M8/M9 AI 伺服器銅箔基板龍頭"},
            {"tv": "TWSE:2345", "code": "2345", "name": "智邦", "role": "美系 CSP 800G 交換器與 AI 加速卡"},
            {"tv": "TWSE:3661", "code": "3661", "name": "世芯-KY", "role": "北美雲端巨頭客製化 ASIC 設計"},
        ],
    },
    {
        "id": "ai_memory",
        "icon": "💾",
        "title": "HBM 高頻寬記憶體／企業級儲存超級循環",
        "thesis": "AI 訓練與推論大幅推升 HBM 與企業級大容量 SSD 需求，產能排擠效應帶動 DRAM／NAND 報價與模組毛利率大幅跳升。",
        "us_stocks": [
            {"tv": "NASDAQ:MU", "symbol": "MU", "zh": "美光", "role": "HBM3E/HBM4 與高階 DRAM 龍頭"},
            {"tv": "NASDAQ:SNDK", "symbol": "SNDK", "zh": "SanDisk", "role": "企業級 NAND Flash 與 SSD 大廠"},
            {"tv": "NASDAQ:WDC", "symbol": "WDC", "zh": "威騰電子", "role": "雲端資料中心大容量儲存硬碟"},
            {"tv": "NASDAQ:STX", "symbol": "STX", "zh": "希捷", "role": "AI 資料湖近線高容量儲存"},
        ],
        "tw_stocks": [
            {"tv": "TPEX:8299", "code": "8299", "name": "群聯", "role": "企業級 SSD 控制晶片與 aiDAPTIV+"},
            {"tv": "TWSE:2408", "code": "2408", "name": "南亞科", "role": "高階 DDR5 與利基型 DRAM 廠"},
            {"tv": "TWSE:2344", "code": "2344", "name": "華邦電", "role": "客製化 3D 記憶體 CUBE 與 NOR"},
            {"tv": "TPEX:3260", "code": "3260", "name": "威剛", "role": "全球記憶體與 SSD 模組大廠"},
            {"tv": "TPEX:5289", "code": "5289", "name": "宜鼎", "role": "工控與 Edge AI 記憶體模組龍頭"},
            {"tv": "TWSE:6531", "code": "6531", "name": "愛普*", "role": "AI 3D 堆疊客製化記憶體 VHM"},
        ],
    },
    {
        "id": "leo_space",
        "icon": "🛰️",
        "title": "低軌衛星 (LEO)／太空通訊與航太國防",
        "thesis": "Starlink 與手機直連衛星 (Direct-to-Cell) 進入常態商轉、太空網路與國防航太預算雙引擎驅動，具高毛利實質出貨。",
        "us_stocks": [
            {"tv": "NYSE:HWM", "symbol": "HWM", "zh": "Howmet", "role": "航太與太空發射精密零組件"},
            {"tv": "NYSE:LHX", "symbol": "LHX", "zh": "L3Harris", "role": "低軌衛星通訊酬載與太空感測"},
            {"tv": "NASDAQ:IRDM", "symbol": "IRDM", "zh": "銥衛星", "role": "低軌衛星通訊商轉獲利營運商"},
            {"tv": "NASDAQ:KTOS", "symbol": "KTOS", "zh": "Kratos", "role": "衛星地面站軟體與無人系統"},
        ],
        "tw_stocks": [
            {"tv": "TPEX:3491", "code": "3491", "name": "昇達科", "role": "低軌衛星高頻微波元件純度最高"},
            {"tv": "TWSE:2313", "code": "2313", "name": "華通", "role": "Starlink 低軌衛星 HDI 主力板廠"},
            {"tv": "TWSE:6285", "code": "6285", "name": "啟碁", "role": "低軌衛星地面接收終端與網通"},
            {"tv": "TPEX:3105", "code": "3105", "name": "穩懋", "role": "低軌衛星與航太高頻 PA 晶圓代工"},
        ],
    },
    {
        "id": "physical_ai",
        "icon": "🤖",
        "title": "實體 AI／人形與工業機器人＋自駕視覺",
        "thesis": "AI 從螢幕走進實體工廠與人形機器人 (Optimus／Isaac)，帶動精密減速機、視覺鏡頭與邊緣工業電腦商業化放量。",
        "us_stocks": [
            {"tv": "NASDAQ:TER", "symbol": "TER", "zh": "泰瑞達", "role": "協作機器人 UR/MiR 與 AI 測試"},
            {"tv": "NASDAQ:ISRG", "symbol": "ISRG", "zh": "直覺外科", "role": "醫療手術機器人獲利霸主"},
            {"tv": "NASDAQ:SYM", "symbol": "SYM", "zh": "Symbotic", "role": "AI 倉儲自動化機器人系統"},
            {"tv": "NASDAQ:TSLA", "symbol": "TSLA", "zh": "特斯拉", "role": "Optimus 人形機器人與 FSD 自駕"},
        ],
        "tw_stocks": [
            {"tv": "TWSE:2395", "code": "2395", "name": "研華", "role": "邊緣 AI 工業電腦與機器人控制"},
            {"tv": "TWSE:2049", "code": "2049", "name": "上銀", "role": "機器人精密滾珠螺桿與諧波傳動"},
            {"tv": "TWSE:4583", "code": "4583", "name": "台灣精銳", "role": "高階行星減速機全球龍頭"},
            {"tv": "TWSE:3019", "code": "3019", "name": "亞光", "role": "機器人與自駕車高階光學鏡頭"},
            {"tv": "TWSE:6215", "code": "6215", "name": "和椿", "role": "自動化模組與協作機器人整合"},
            {"tv": "TWSE:2359", "code": "2359", "name": "所羅門", "role": "輝達合作 AI 3D 機器人視覺"},
        ],
    },
]


def _r(val, digits=2):
    if val is None:
        return None
    try:
        return round(float(val), digits)
    except Exception:
        return None


def _avg(vals):
    clean = [v for v in vals if v is not None]
    return round(sum(clean) / len(clean), 2) if clean else None


def _scan_tv(session, market: str, tickers: list) -> dict:
    url = f"https://scanner.tradingview.com/{market}/scan"
    payload = {"symbols": {"tickers": tickers}, "columns": TV_CONCEPT_COLS}
    r = session.post(url, json=payload, timeout=20)
    r.raise_for_status()
    out = {}
    for row in r.json().get("data", []):
        out[row["s"]] = dict(zip(TV_CONCEPT_COLS, row["d"]))
    return out


def _calc_roe_q(raw: dict):
    """Compute latest single-quarter ROE % (unannualized: Q EPS / BVPS * 100, fallback NetIncome / Equity)."""
    eps_q = raw.get("earnings_per_share_basic_fq")
    if eps_q is None:
        eps_q = raw.get("earnings_per_share_diluted_fq")
    bvps = raw.get("book_value_per_share_fq")
    try:
        if eps_q is not None and bvps is not None and float(bvps) > 0:
            return round(float(eps_q) / float(bvps) * 100.0, 1)
    except Exception:
        pass
    ni = raw.get("net_income_fq")
    eq = raw.get("total_equity_fq")
    try:
        if ni is not None and eq is not None and float(eq) > 0:
            return round(float(ni) / float(eq) * 100.0, 1)
    except Exception:
        pass
    return None


def _enrich_stock(meta: dict, raw: dict, is_us: bool) -> dict:
    close = _r(raw.get("close"), 2)
    sma60 = _r(raw.get("SMA60"), 2)
    above_ma60 = (close >= sma60) if (close is not None and sma60 is not None and sma60 > 0) else None
    dist_ma60 = round((close - sma60) / sma60 * 100.0, 2) if (close and sma60 and sma60 > 0) else None
    rev_yoy_ttm = _r(raw.get("total_revenue_yoy_growth_ttm"), 1)
    rev_yoy_fq = _r(raw.get("total_revenue_yoy_growth_fq"), 1)
    gm = _r(raw.get("gross_margin_ttm"), 1)
    eps = _r(raw.get("earnings_per_share_diluted_ttm"), 2)
    pe = _r(raw.get("price_earnings_ttm"), 1)
    roe = _r(raw.get("return_on_equity_fq"), 1)
    roe_q = _calc_roe_q(raw)
    dy = _r(raw.get("dividends_yield_current"), 2)

    return {
        "tv": meta["tv"],
        "symbol": meta["symbol"] if is_us else meta["code"],
        "name": meta["zh"] if is_us else meta["name"],
        "role": meta["role"],
        "currency": "USD" if is_us else "TWD",
        "close": close,
        "chg_1d": _r(raw.get("change"), 2),
        "chg_1w": _r(raw.get("Perf.W"), 2),
        "chg_1m": _r(raw.get("Perf.1M"), 2),
        "chg_3m": _r(raw.get("Perf.3M"), 2),
        "chg_6m": _r(raw.get("Perf.6M"), 2),
        "chg_ytd": _r(raw.get("Perf.YTD"), 2),
        "above_ma60": above_ma60,
        "dist_ma60": dist_ma60,
        "rev_yoy_ttm": rev_yoy_ttm,
        "rev_yoy_fq": rev_yoy_fq,
        "gross_margin": gm,
        "eps_ttm": eps,
        "pe_ttm": pe,
        "roe_ttm": roe,
        "roe_q": roe_q,
        "div_yield": dy,
    }


def fetch_us_tw_concepts(session) -> dict:
    """Fetch live multi-period returns & fundamentals for all 6 H2-2026 US-TW concept themes."""
    us_tickers = [s["tv"] for t in CONCEPT_THEMES for s in t["us_stocks"]]
    tw_tickers = [s["tv"] for t in CONCEPT_THEMES for s in t["tw_stocks"]]

    us_map = _scan_tv(session, "america", us_tickers)
    tw_map = _scan_tv(session, "taiwan", tw_tickers)

    themes_out = []
    all_tw_flat = []
    all_us_flat = []

    for theme in CONCEPT_THEMES:
        us_list = []
        for s in theme["us_stocks"]:
            item = _enrich_stock(s, us_map.get(s["tv"], {}), is_us=True)
            item["theme_id"] = theme["id"]
            item["theme_title"] = theme["title"]
            us_list.append(item)
            all_us_flat.append(item)

        tw_list = []
        for s in theme["tw_stocks"]:
            item = _enrich_stock(s, tw_map.get(s["tv"], {}), is_us=False)
            item["theme_id"] = theme["id"]
            item["theme_title"] = theme["title"]
            tw_list.append(item)
            all_tw_flat.append(item)

        us_avg_1d = _avg([x["chg_1d"] for x in us_list])
        us_avg_1w = _avg([x["chg_1w"] for x in us_list])
        us_avg_1m = _avg([x["chg_1m"] for x in us_list])
        us_avg_3m = _avg([x["chg_3m"] for x in us_list])
        us_avg_6m = _avg([x["chg_6m"] for x in us_list])

        tw_avg_1d = _avg([x["chg_1d"] for x in tw_list])
        tw_avg_1w = _avg([x["chg_1w"] for x in tw_list])
        tw_avg_1m = _avg([x["chg_1m"] for x in tw_list])
        tw_avg_3m = _avg([x["chg_3m"] for x in tw_list])
        tw_avg_6m = _avg([x["chg_6m"] for x in tw_list])
        tw_above_60 = sum(1 for x in tw_list if x["above_ma60"] is True)

        # Linkage diagnosis between US leaders and Taiwan supply chain (1W & 1M momentum)
        u1w, t1w = us_avg_1w or 0.0, tw_avg_1w or 0.0
        u1m, t1m = us_avg_1m or 0.0, tw_avg_1m or 0.0
        if u1w > 2.0 and t1w > 1.0:
            linkage = "美台同步轉強"
            linkage_tone = "bull"
        elif u1w > 2.0 and t1w < -2.0:
            linkage = "美股反彈・台股落後補漲觀察"
            linkage_tone = "bull_warn"
        elif u1w < -2.0 and t1w > 0.0:
            linkage = "台股相對抗跌"
            linkage_tone = "bull_warn"
        elif u1m < -10.0 and t1m < -15.0:
            linkage = "美台同步深幅修正"
            linkage_tone = "bear"
        elif u1w < -1.0 and t1w < -1.0:
            linkage = "美台同步偏弱整理"
            linkage_tone = "bear"
        else:
            linkage = "區間震盪分化"
            linkage_tone = "neutral"

        themes_out.append({
            "id": theme["id"],
            "icon": theme["icon"],
            "title": theme["title"],
            "thesis": theme["thesis"],
            "linkage": linkage,
            "linkage_tone": linkage_tone,
            "us_avg": {
                "1d": us_avg_1d, "1w": us_avg_1w, "1m": us_avg_1m, "3m": us_avg_3m, "6m": us_avg_6m
            },
            "tw_avg": {
                "1d": tw_avg_1d, "1w": tw_avg_1w, "1m": tw_avg_1m, "3m": tw_avg_3m, "6m": tw_avg_6m,
                "above_ma60_count": tw_above_60,
                "total_count": len(tw_list),
            },
            "us_stocks": us_list,
            "tw_stocks": tw_list,
        })

    # Rank Taiwan stocks by recent 1-month & 1-week resilience + fundamentals
    tw_with_1m = [x for x in all_tw_flat if x["chg_1m"] is not None]
    tw_strongest_1m = sorted(tw_with_1m, key=lambda x: x["chg_1m"], reverse=True)[:5]
    tw_weakest_1m = sorted(tw_with_1m, key=lambda x: x["chg_1m"])[:5]

    # Pick strongest theme by TW 1-month average performance
    best_theme = max(themes_out, key=lambda t: t["tw_avg"]["1m"] if t["tw_avg"]["1m"] is not None else -999)
    worst_theme = min(themes_out, key=lambda t: t["tw_avg"]["1m"] if t["tw_avg"]["1m"] is not None else 999)

    return {
        "theme_count": len(themes_out),
        "us_count": len(all_us_flat),
        "tw_count": len(all_tw_flat),
        "themes": themes_out,
        "tw_strongest_1m": tw_strongest_1m,
        "tw_weakest_1m": tw_weakest_1m,
        "best_theme": {
            "title": best_theme["title"],
            "tw_1w": best_theme["tw_avg"]["1w"],
            "tw_1m": best_theme["tw_avg"]["1m"],
            "us_1w": best_theme["us_avg"]["1w"],
            "us_1m": best_theme["us_avg"]["1m"],
        },
        "worst_theme": {
            "title": worst_theme["title"],
            "tw_1w": worst_theme["tw_avg"]["1w"],
            "tw_1m": worst_theme["tw_avg"]["1m"],
            "us_1w": worst_theme["us_avg"]["1w"],
            "us_1m": worst_theme["us_avg"]["1m"],
        },
        "source": "TradingView 美股／台股即時行情與財報基本面 (TTM/FQ)",
    }
