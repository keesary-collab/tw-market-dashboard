# -*- coding: utf-8 -*-
"""
台股 30 大官方類股即時漲跌幅排行 × 細分最新概念股與龍頭股追蹤引擎
資料來源：TWSE / TPEx 官方產業分類 OpenAPI + TradingView Taiwan 全市場即時掃描
"""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

IND_CODE_MAP = {
    "01": "水泥工業", "02": "食品工業", "03": "塑膠工業", "04": "紡織纖維",
    "05": "電機機械", "06": "電器電纜", "07": "化學生技醫療", "08": "玻璃陶瓷",
    "09": "造紙工業", "10": "鋼鐵工業", "11": "橡膠工業", "12": "汽車工業",
    "13": "電子工業", "14": "建材營造", "15": "航運業", "16": "觀光餐旅",
    "17": "金融保險", "18": "貿易百貨", "19": "綜合", "20": "其他",
    "21": "化學工業", "22": "生技醫療業", "23": "油電燃氣業", "24": "半導體業",
    "25": "電腦及週邊設備業", "26": "光電業", "27": "通信網路業", "28": "電子零組件業",
    "29": "電子通路業", "30": "資訊服務業", "31": "其他電子業", "32": "文化創意業",
    "33": "農業科技業", "34": "電子商務", "35": "綠能環保", "36": "數位雲端",
    "37": "運動休閒", "38": "居家生活",
}

TV_SECTOR_COLS = [
    "name",
    "close",
    "change",
    "Perf.W",
    "Perf.1M",
    "Perf.3M",
    "Perf.6M",
    "SMA60",
    "market_cap_basic",
    "total_revenue_yoy_growth_ttm",
    "earnings_per_share_diluted_ttm",
    "price_earnings_ttm",
    "gross_margin_ttm",
    "return_on_equity_fq",
    "earnings_per_share_basic_fq",
    "earnings_per_share_diluted_fq",
    "book_value_per_share_fq",
    "net_income_fq",
    "total_equity_fq",
    "dividends_yield_current",
]

# 細分 2026 最新概念股與龍頭清單（區分「產業／市值龍頭」與「近期人氣領漲指標」）
NEW_CONCEPT_LEADERS = [
    {
        "id": "pqc_cyber",
        "icon": "🔐",
        "title": "後量子密碼 (PQC) ＋ AI 資安防禦",
        "sectors": "資訊服務業、數位雲端、半導體 IP",
        "thesis": "AI 自動化攻擊激增＋NIST 推動 2027 年前升級後量子加密 (PQC) 與晶片硬體信任根 (PUF)，從底層晶片 IP 到企業 SOC/MDR 監控全面爆發。",
        "leaders": [
            {"code": "3529", "badge": "👑 晶片級 PQC/PUF 龍頭", "role": "PUF 硬體信任根與後量子安全 IP 霸主"},
            {"code": "7765", "badge": "🚀 資安服務領漲王", "role": "中華電信旗下 SOC/MDR 資安純度最高旗艦"},
            {"code": "6690", "badge": "🚀 SOC 資安雙雄", "role": "國內大型企業資安監控中心龍頭"},
        ],
    },
    {
        "id": "ai_agent_cloud",
        "icon": "🧠",
        "title": "AI Agent（代理式軟體）＋ 地端／雲端整合",
        "sectors": "資訊服務業、數位雲端",
        "thesis": "企業資本支出由硬體轉向能自主執行任務的 AI Agent 與企業私有雲導入，軟體代理與雲端系統整合廠獲利穩健爆發。",
        "leaders": [
            {"code": "6214", "badge": "👑 資訊服務市值龍頭", "role": "台灣最大系統整合與生成式 AI 平台商"},
            {"code": "3029", "badge": "👑 AI／資安代理龍頭", "role": "輝達／資安與網路軟體代理龍頭"},
            {"code": "6811", "badge": "🚀 雲端生成式 AI 強勢股", "role": "微軟雲端 Copilot 與企業 AI 導入主力"},
            {"code": "6870", "badge": "🚀 AI 零售／Agent 軟體", "role": "客製化 AI 代理與智慧商務雲端平台"},
            {"code": "6752", "badge": "🚀 企業 AI 軟體黑馬", "role": "公部門與金融 AI 知識管理軟體龍頭"},
        ],
    },
    {
        "id": "space_lct_leo",
        "icon": "🛰️",
        "title": "太空雷射光通訊 (LCT) ＋ 太空 AI 資料中心／低軌衛星",
        "sectors": "通信網路業",
        "thesis": "低軌衛星升級星間雷射鏈路 (LCT) 與太空 AI 資料中心 (AIDC)，單星光學用量倍增，加上手機直連衛星常態商轉。",
        "leaders": [
            {"code": "3491", "badge": "👑 低軌衛星微波龍頭", "role": "衛星高頻微波元件純度與毛利率最高"},
            {"code": "6285", "badge": "👑 地面終端大型龍頭", "role": "低軌衛星地面接收終端＋Wi-Fi 7 大廠"},
            {"code": "7717", "badge": "🚀 太空雷射 LCT 新星", "role": "星間雷射光放大器被動元件關鍵供應商"},
            {"code": "2412", "badge": "👑 多軌衛星／AI 機房防禦龍頭", "role": "低軌衛星代理＋國內最大 IDC 算力機房"},
        ],
    },
    {
        "id": "edge_ai_ipc",
        "icon": "🖥️",
        "title": "邊緣 AI 工業電腦 (Edge AI IPC) ＋ AI 網安伺服器",
        "sectors": "電腦及週邊設備業、通信網路業",
        "thesis": "AI 推論下沉至工廠、醫療、零售與網路閘道端，無需依賴昂貴雲端回傳，成為電腦硬體族群逆勢突圍主線。",
        "leaders": [
            {"code": "2395", "badge": "👑 邊緣 AI IPC 全球龍頭", "role": "全球工業電腦龍頭、Edge AI 平台全面放量"},
            {"code": "6245", "badge": "🚀 網安邊緣伺服器飆股", "role": "電信級網路資安設備與邊緣 AI 伺服器主力"},
            {"code": "6166", "badge": "🚀 邊緣 AI 平台強勢股", "role": "攜手輝達／高通佈局工業與機器人邊緣運算"},
            {"code": "6579", "badge": "🚀 工業 AI 模組強勢股", "role": "AI 視覺與智慧製造邊緣系統主力"},
        ],
    },
    {
        "id": "physical_robotics",
        "icon": "🤖",
        "title": "實體 AI 機器人（控制器／視覺／傳動）＋ 國防無人機",
        "sectors": "電機機械、光電業、航運航太業",
        "thesis": "資金聚焦具備高毛利與實質出貨的機器人 CNC 控制器、3D 視覺鏡頭、高階減速機與國防航太無人機次系統。",
        "leaders": [
            {"code": "7750", "badge": "👑 機器人控制器新股王", "role": "工具機與協作機器人智慧 CNC 控制器龍頭"},
            {"code": "4583", "badge": "👑 行星減速機龍頭", "role": "高精度機器人行星減速機全球領導廠"},
            {"code": "4576", "badge": "🚀 精密定位傳動強勢股", "role": "半導體與機器人線性馬達／伺服驅動主力"},
            {"code": "2374", "badge": "🚀 機器人視覺急拉王", "role": "切入美系人形機器人與自駕光學視覺鏡頭"},
            {"code": "2634", "badge": "👑 航太／無人機國家隊龍頭", "role": "國防航太與軍用商規無人機系統整合龍頭"},
        ],
    },
    {
        "id": "biotech_newgen",
        "icon": "💊",
        "title": "新世代減重／特色藥 ＋ CDMO ＋ 矽水膠醫材",
        "sectors": "生技醫療業",
        "thesis": "資金避開硬體殺估值，回流具國際 CDMO 規模優勢、美國學名藥／減重溶脂新藥題材與高毛利矽水膠隱形眼鏡。",
        "leaders": [
            {"code": "6919", "badge": "👑 減重醫美新藥指標", "role": "局部減脂新藥高市值指標股（研發階段）"},
            {"code": "6472", "badge": "👑 國際 CDMO 龍頭", "role": "台灣最大藥品委託開發暨製造服務龍頭"},
            {"code": "1795", "badge": "🚀 特色藥急漲指標", "role": "高門檻學名藥與癌症／戒癮藥全球布局"},
            {"code": "6782", "badge": "👑 矽水膠隱眼龍頭", "role": "高毛利矽水膠彩拋隱形眼鏡代工龍頭"},
        ],
    },
    {
        "id": "ai_hw_rebound",
        "icon": "🧊",
        "title": "重災區率先止穩龍頭：AI 均熱片／800G 交換器／客製化 ASIC",
        "sectors": "電子零組件業、通信網路業、半導體業",
        "thesis": "在半導體與電子零組件深幅修正之際，具備獨佔規格紅利與高毛利護城河的次世代散熱、800G 網通與 ASIC 龍頭率先止跌回溫。",
        "leaders": [
            {"code": "2345", "badge": "👑 800G AI 交換器龍頭", "role": "美系 CSP 高階 AI 交換器與加速卡龍頭"},
            {"code": "3653", "badge": "👑 AI 均熱片散熱龍頭", "role": "高階 AI 晶片均熱片獨佔優勢、率先強彈"},
            {"code": "3661", "badge": "👑 客製化 ASIC 龍頭", "role": "北美雲端巨頭自研 AI 晶片設計龍頭"},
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


def _calc_roe_q(d: dict):
    """Compute latest single-quarter ROE % (unannualized: Q EPS / BVPS * 100, fallback NetIncome / Equity)."""
    eps_q = d.get("earnings_per_share_basic_fq")
    if eps_q is None:
        eps_q = d.get("earnings_per_share_diluted_fq")
    bvps = d.get("book_value_per_share_fq")
    try:
        if eps_q is not None and bvps is not None and float(bvps) > 0:
            return round(float(eps_q) / float(bvps) * 100.0, 1)
    except Exception:
        pass
    ni = d.get("net_income_fq")
    eq = d.get("total_equity_fq")
    try:
        if ni is not None and eq is not None and float(eq) > 0:
            return round(float(ni) / float(eq) * 100.0, 1)
    except Exception:
        pass
    return None


def fetch_sectors_and_leaders(session) -> dict:
    """
    Fetch official TWSE/TPEx industry classifications + full Taiwan stock scan,
    rank all ~30 sectors by 1W/1M/3M performance, enrich 7 new-concept leader groups,
    and dynamically detect top mid/large-cap breakout stocks.
    """
    def _get_twse_ind():
        r = session.get("https://openapi.twse.com.tw/v1/opendata/t187ap03_L", timeout=20)
        r.raise_for_status()
        out = {}
        for row in r.json():
            c = str(row.get("公司代號", "")).strip()
            nm = str(row.get("公司簡稱", "")).strip()
            ic = str(row.get("產業別", "")).strip().zfill(2)
            if c:
                out[c] = (nm, IND_CODE_MAP.get(ic, f"其他({ic})"), "上市")
        return out

    def _get_tpex_ind():
        r = session.get("https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O", timeout=20)
        r.raise_for_status()
        out = {}
        for row in r.json():
            c = str(row.get("SecuritiesCompanyCode", "")).strip()
            nm = str(row.get("CompanyAbbreviation", "")).strip()
            ic = str(row.get("SecuritiesIndustryCode", "")).strip().zfill(2)
            if c:
                out[c] = (nm, IND_CODE_MAP.get(ic, f"其他({ic})"), "上櫃")
        return out

    def _get_tv_all():
        r = session.post(
            "https://scanner.tradingview.com/taiwan/scan",
            json={
                "filter": [{"left": "type", "operation": "equal", "right": "stock"}],
                "columns": TV_SECTOR_COLS,
                "range": [0, 5000],
            },
            timeout=25,
        )
        r.raise_for_status()
        return r.json().get("data", [])

    with ThreadPoolExecutor(max_workers=3) as ex:
        f1 = ex.submit(_get_twse_ind)
        f2 = ex.submit(_get_tpex_ind)
        f3 = ex.submit(_get_tv_all)
        ind_map = {}
        try:
            ind_map.update(f1.result())
        except Exception:
            pass
        try:
            for k, v in f2.result().items():
                if k not in ind_map:
                    ind_map[k] = v
        except Exception:
            pass
        tv_rows = f3.result()

    stock_by_code = {}
    by_ind = defaultdict(list)

    for row in tv_rows:
        d = dict(zip(TV_SECTOR_COLS, row["d"]))
        code = str(d.get("name", "")).strip()
        if code not in ind_map:
            continue
        if d.get("close") is None:
            continue
        zh_name, ind_name, mkt = ind_map[code]
        close = _r(d["close"], 2)
        sma60 = _r(d.get("SMA60"), 2)
        above60 = (close >= sma60) if (close and sma60 and sma60 > 0) else None
        mc_yi = round(float(d["market_cap_basic"]) / 1e8, 1) if d.get("market_cap_basic") else None
        item = {
            "code": code,
            "name": zh_name,
            "industry": ind_name,
            "market": mkt,
            "close": close,
            "chg_1d": _r(d.get("change"), 2),
            "chg_1w": _r(d.get("Perf.W"), 2),
            "chg_1m": _r(d.get("Perf.1M"), 2),
            "chg_3m": _r(d.get("Perf.3M"), 2),
            "chg_6m": _r(d.get("Perf.6M"), 2),
            "above_ma60": above60,
            "mc_yi": mc_yi,
            "mc_raw": d.get("market_cap_basic") or 0.0,
            "rev_yoy": _r(d.get("total_revenue_yoy_growth_ttm"), 1),
            "eps": _r(d.get("earnings_per_share_diluted_ttm"), 2),
            "pe": _r(d.get("price_earnings_ttm"), 1),
            "gm": _r(d.get("gross_margin_ttm"), 1),
            "roe": _r(d.get("return_on_equity_fq"), 1),
            "roe_q": _calc_roe_q(d),
            "div_yield": _r(d.get("dividends_yield_current"), 2),
        }
        stock_by_code[code] = item
        if item["chg_1m"] is not None:
            by_ind[ind_name].append(item)

    # 1. Rank all official sectors (>= 8 stocks)
    sectors_rank = []
    for ind_name, items in by_ind.items():
        if len(items) < 8:
            continue

        def wavg(key):
            num, den = 0.0, 0.0
            for x in items:
                v = x.get(key)
                mc = x["mc_raw"]
                if v is not None and mc > 0:
                    num += v * mc
                    den += mc
            return round(num / den, 2) if den > 0 else None

        def avg(key):
            vs = [x.get(key) for x in items if x.get(key) is not None]
            return round(sum(vs) / len(vs), 2) if vs else None

        valid60 = [x for x in items if x["above_ma60"] is not None]
        above60_pct = (
            round(sum(1 for x in valid60 if x["above_ma60"]) / len(valid60) * 100.0, 1)
            if valid60 else 0.0
        )

        # Pick top 3 notable movers (prefer market cap >= 50億) in this sector by 1M performance
        notable = [x for x in items if (x["mc_yi"] or 0) >= 50] or items
        top_movers = sorted(
            notable,
            key=lambda x: x["chg_1m"] if x["chg_1m"] is not None else -999,
            reverse=True,
        )[:3]

        sectors_rank.append({
            "industry": ind_name,
            "count": len(items),
            "w_1d": wavg("chg_1d"),
            "w_1w": wavg("chg_1w"),
            "w_1m": wavg("chg_1m"),
            "w_3m": wavg("chg_3m"),
            "avg_1w": avg("chg_1w"),
            "avg_1m": avg("chg_1m"),
            "above60_pct": above60_pct,
            "top_movers": [
                {
                    "code": m["code"],
                    "name": m["name"],
                    "chg_1w": m["chg_1w"],
                    "chg_1m": m["chg_1m"],
                }
                for m in top_movers
            ],
        })

    sectors_rank.sort(key=lambda x: x["w_1m"] if x["w_1m"] is not None else -999, reverse=True)
    for i, s in enumerate(sectors_rank, 1):
        s["rank"] = i

    # 2. Enrich 7 New Concept Leader Groups
    concept_groups = []
    for grp in NEW_CONCEPT_LEADERS:
        enriched = []
        for l_spec in grp["leaders"]:
            st = stock_by_code.get(l_spec["code"])
            if not st:
                continue
            row = dict(st)
            row["badge"] = l_spec["badge"]
            row["role"] = l_spec["role"]
            row["is_king"] = "👑" in l_spec["badge"]
            enriched.append(row)

        def _gavg(key):
            vs = [x[key] for x in enriched if x.get(key) is not None]
            return round(sum(vs) / len(vs), 2) if vs else None

        avg_1w = _gavg("chg_1w")
        avg_1m = _gavg("chg_1m")
        avg_3m = _gavg("chg_3m")
        above_cnt = sum(1 for x in enriched if x["above_ma60"] is True)

        if (avg_1m or 0) >= 10 and (avg_1w or 0) >= 0:
            tone = "bull"
            status = "主流領漲多頭"
        elif (avg_1w or 0) >= 5:
            tone = "bull_warn"
            status = "近週強彈轉強"
        elif (avg_1m or 0) >= 0:
            tone = "bull_warn"
            status = "逆勢抗跌"
        else:
            tone = "neutral"
            status = "震盪築底觀察"

        concept_groups.append({
            "id": grp["id"],
            "icon": grp["icon"],
            "title": grp["title"],
            "sectors": grp["sectors"],
            "thesis": grp["thesis"],
            "status": status,
            "tone": tone,
            "avg_1w": avg_1w,
            "avg_1m": avg_1m,
            "avg_3m": avg_3m,
            "above60_count": above_cnt,
            "total_count": len(enriched),
            "leaders": enriched,
        })

    # 3. Dynamic Market Breakout Radar (Mid/Large-cap >= 150億 TWD, Top 12 by 1M & Top 12 by 1W)
    mid_large = [
        x for x in stock_by_code.values()
        if (x["mc_yi"] or 0) >= 150 and x["chg_1m"] is not None and x["chg_1w"] is not None
    ]
    top_breakout_1m = sorted(mid_large, key=lambda x: x["chg_1m"], reverse=True)[:12]
    top_breakout_1w = sorted(mid_large, key=lambda x: x["chg_1w"], reverse=True)[:12]

    return {
        "sector_count": len(sectors_rank),
        "stock_count": len(stock_by_code),
        "sectors_rank": sectors_rank,
        "concept_groups": concept_groups,
        "top_breakout_1m": top_breakout_1m,
        "top_breakout_1w": top_breakout_1w,
        "source": "TWSE/TPEx 官方產業分類 OpenAPI + TradingView 全市場即時掃描",
    }
