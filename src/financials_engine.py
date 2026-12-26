# -*- coding: utf-8 -*-
"""
台灣核心金融股（2881 富邦金、2882 國泰金、2891 中信金）雙重估價引擎
1. 殖利率估價法（便宜價／合理價／昂貴價，支援最新現金股利、近5年均現金股利、近5年合計股利）
2. 股價淨值比 (PBR) 估價法（採用 TWSE 官方普通股淨值口徑＋近 5 年官方 PBR 百分位 15%/50%/85%）
"""

import datetime
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

FINANCIAL_TARGETS = [
    {
        "code": "2881",
        "tv": "TWSE:2881",
        "name": "富邦金",
        "tag": "壽險＋銀行雙引擎・金控獲利王",
        "note": "含富邦人壽、台北富邦銀行；歷年常搭配股票股利配發，普通股淨值已扣除特別股。",
    },
    {
        "code": "2882",
        "tv": "TWSE:2882",
        "name": "國泰金",
        "tag": "全台最大壽險金控・資產龍頭",
        "note": "含國泰人壽、國泰世華銀行；淨值與股價對美債殖利率與資本市場高度敏感。",
    },
    {
        "code": "2891",
        "tv": "TWSE:2891",
        "name": "中信金",
        "tag": "民營銀行龍頭・高現金配息代表",
        "note": "以中信銀行為核心獲利引擎，配息穩定、現金股利殖利率具防禦性。",
    },
]

TV_FIN_COLS = [
    "name",
    "close",
    "change",
    "Perf.W",
    "Perf.1M",
    "Perf.3M",
    "SMA60",
    "price_book_fq",
    "book_value_per_share_fq",
    "price_earnings_ttm",
    "earnings_per_share_diluted_ttm",
    "dps_common_stock_prim_issue_fy",
    "return_on_equity_fq",
    "market_cap_basic",
]


def _percentile(sorted_vals, pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    idx = (len(sorted_vals) - 1) * pct
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def _eval_zone(price: float, cheap: float, fair: float, exp: float):
    if not price or not cheap or not fair or not exp:
        return {"label": "資料不足", "code": "neutral", "signal": "neutral"}
    if price <= cheap:
        return {"label": "便宜價以下（超值區）", "code": "cheap", "signal": "bull"}
    if price <= fair:
        return {"label": "便宜～合理區（偏低分批）", "code": "fair_low", "signal": "bull_warn"}
    if price <= exp:
        return {"label": "合理～昂貴區（偏高觀望）", "code": "fair_high", "signal": "neutral"}
    return {"label": "昂貴價以上（過熱警訊）", "code": "expensive", "signal": "bear"}


def _fetch_dividends(session, code: str, start_year: int):
    """Fetch official MOPS cash & stock dividends grouped by payout year via FinMind."""
    url = (
        f"https://api.finmindtrade.com/api/v4/data"
        f"?dataset=TaiwanStockDividend&data_id={code}&start_date={start_year}-01-01"
    )
    r = session.get(url, timeout=20)
    r.raise_for_status()
    rows = r.json().get("data", [])

    by_year = defaultdict(lambda: {"cash": 0.0, "stock": 0.0})
    for row in rows:
        dt = str(row.get("date", ""))
        if len(dt) < 4 or not dt[:4].isdigit():
            continue
        yr = int(dt[:4])
        cash = float(row.get("CashEarningsDistribution") or 0.0) + float(row.get("CashStatutorySurplus") or 0.0)
        stock = float(row.get("StockEarningsDistribution") or 0.0) + float(row.get("StockStatutorySurplus") or 0.0)
        by_year[yr]["cash"] += cash
        by_year[yr]["stock"] += stock

    annual = []
    for yr in sorted(by_year.keys()):
        c = round(by_year[yr]["cash"], 3)
        s = round(by_year[yr]["stock"], 3)
        if c > 0 or s > 0:
            annual.append({
                "year": yr,
                "cash": round(c, 2),
                "stock": round(s, 2),
                "total": round(c + s, 2),
            })
    return annual


def _fetch_pbr_history(session, code: str, start_date: str):
    """Fetch 5-year official daily TWSE PBR & PER history via FinMind TaiwanStockPER."""
    url = (
        f"https://api.finmindtrade.com/api/v4/data"
        f"?dataset=TaiwanStockPER&data_id={code}&start_date={start_date}"
    )
    r = session.get(url, timeout=20)
    r.raise_for_status()
    rows = r.json().get("data", [])
    daily_pbr = []
    monthly_map = {}
    for row in rows:
        pbr = row.get("PBR")
        dt = str(row.get("date", ""))
        if pbr is not None and float(pbr) > 0 and len(dt) >= 7:
            val = float(pbr)
            daily_pbr.append((dt, val))
            monthly_map[dt[:7]] = {
                "ym": dt[:7],
                "date": dt,
                "pbr": round(val, 2),
                "per": round(float(row["PER"]), 2) if row.get("PER") else None,
                "dy": round(float(row["dividend_yield"]), 2) if row.get("dividend_yield") else None,
            }
    monthly = [monthly_map[k] for k in sorted(monthly_map.keys())]
    return daily_pbr, monthly


def fetch_financials_valuation(session, twse_day_prices: dict = None, fetch_monthly_fn=None, calc_bb_fn=None) -> dict:
    """Compute live Dividend Yield, PBR, and Monthly Bollinger Lower-Band valuations for 2881, 2882, 2891."""
    today = datetime.date.today()
    start_5y = (today - datetime.timedelta(days=365 * 5 + 30)).isoformat()
    div_start_year = today.year - 6
    codes = [t["code"] for t in FINANCIAL_TARGETS]

    def _get_tv():
        r = session.post(
            "https://scanner.tradingview.com/taiwan/scan",
            json={"symbols": {"tickers": [t["tv"] for t in FINANCIAL_TARGETS]}, "columns": TV_FIN_COLS},
            timeout=20,
        )
        r.raise_for_status()
        out = {}
        for row in r.json().get("data", []):
            d = dict(zip(TV_FIN_COLS, row["d"]))
            out[str(d["name"]).strip()] = d
        return out

    def _get_bwibbu():
        r = session.get("https://openapi.twse.com.tw/v1/exchangeReport/BWIBBU_ALL", timeout=20)
        r.raise_for_status()
        out = {}
        for x in r.json():
            c = str(x.get("Code", "")).strip()
            if c in codes:
                out[c] = x
        return out

    def _get_day_prices():
        if twse_day_prices:
            return twse_day_prices
        r = session.get("https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL", timeout=20)
        r.raise_for_status()
        out = {}
        for x in r.json():
            c = str(x.get("Code", "")).strip()
            if c in codes:
                try:
                    out[c] = float(str(x.get("ClosingPrice", "")).replace(",", ""))
                except Exception:
                    pass
        return out

    with ThreadPoolExecutor(max_workers=12) as ex:
        f_tv = ex.submit(_get_tv)
        f_bwi = ex.submit(_get_bwibbu)
        f_day = ex.submit(_get_day_prices)
        f_divs = {c: ex.submit(_fetch_dividends, session, c, div_start_year) for c in codes}
        f_pbrs = {c: ex.submit(_fetch_pbr_history, session, c, start_5y) for c in codes}
        f_bbs = {}
        if fetch_monthly_fn and calc_bb_fn:
            f_bbs = {c: ex.submit(fetch_monthly_fn, session, f"{c}.TW") for c in codes}

        tv_map = f_tv.result()
        bwi_map = {}
        try:
            bwi_map = f_bwi.result()
        except Exception:
            pass
        day_prices = {}
        try:
            day_prices = f_day.result()
        except Exception:
            pass

        div_map = {c: f_divs[c].result() for c in codes}
        pbr_map = {c: f_pbrs[c].result() for c in codes}
        bb_bars_map = {}
        for c, fut in f_bbs.items():
            try:
                bb_bars_map[c] = fut.result()
            except Exception:
                bb_bars_map[c] = None

    stocks_out = []
    for spec in FINANCIAL_TARGETS:
        code = spec["code"]
        tv = tv_map.get(code, {})
        bwi = bwi_map.get(code, {})
        annual_divs = div_map.get(code, [])
        daily_pbr, monthly_pbr = pbr_map.get(code, ([], []))

        price = round(float(tv["close"]), 2) if tv.get("close") else (day_prices.get(code) or 0.0)
        chg_1d = round(float(tv["change"]), 2) if tv.get("change") is not None else None
        chg_1w = round(float(tv["Perf.W"]), 2) if tv.get("Perf.W") is not None else None
        chg_1m = round(float(tv["Perf.1M"]), 2) if tv.get("Perf.1M") is not None else None
        chg_3m = round(float(tv["Perf.3M"]), 2) if tv.get("Perf.3M") is not None else None
        sma60 = round(float(tv["SMA60"]), 2) if tv.get("SMA60") else None
        eps_ttm = round(float(tv["earnings_per_share_diluted_ttm"]), 2) if tv.get("earnings_per_share_diluted_ttm") is not None else None
        roe_fq = round(float(tv["return_on_equity_fq"]), 2) if tv.get("return_on_equity_fq") is not None else None
        mc_yi = round(float(tv["market_cap_basic"]) / 1e8, 0) if tv.get("market_cap_basic") else None

        # --- Official Common-Stock BVPS (excluding preferred shares, matching TWSE BWIBBU PBR basis) ---
        bwi_pbr = None
        try:
            bwi_pbr = float(str(bwi.get("PBratio", "")).replace(",", ""))
        except Exception:
            pass
        bwi_close = day_prices.get(code)

        if bwi_close and bwi_pbr and bwi_pbr > 0:
            bvps = round(bwi_close / bwi_pbr, 2)
            bvps_basis = "TWSE 官方普通股淨值（已扣特別股）"
        elif tv.get("book_value_per_share_fq"):
            bvps = round(float(tv["book_value_per_share_fq"]), 2)
            bvps_basis = "季報每股淨值 (TV)"
        else:
            bvps = 0.0
            bvps_basis = "—"

        live_pbr = round(price / bvps, 2) if (price > 0 and bvps > 0) else (bwi_pbr or 0.0)
        pe_ttm = round(price / eps_ttm, 1) if (price > 0 and eps_ttm and eps_ttm > 0) else None

        # --- 1. Dividend Yield Valuation ---
        recent_5 = annual_divs[-5:] if len(annual_divs) >= 5 else annual_divs
        latest_div = annual_divs[-1] if annual_divs else {"year": today.year, "cash": 0.0, "stock": 0.0, "total": 0.0}
        avg5_cash = round(sum(x["cash"] for x in recent_5) / len(recent_5), 2) if recent_5 else 0.0
        avg5_total = round(sum(x["total"] for x in recent_5) / len(recent_5), 2) if recent_5 else 0.0
        latest_cash = latest_div["cash"]

        # Default basis: 5-year average cash dividend & 6% / 5% / 4% financial stock tiers
        def _calc_yield_prices(div_val, y_cheap=0.06, y_fair=0.05, y_exp=0.04):
            if div_val <= 0:
                return {"cheap": 0.0, "fair": 0.0, "expensive": 0.0, "zone": _eval_zone(0, 0, 0, 0)}
            ch = round(div_val / y_cheap, 2)
            fa = round(div_val / y_fair, 2)
            ex = round(div_val / y_exp, 2)
            return {
                "cheap": ch,
                "fair": fa,
                "expensive": ex,
                "vs_fair_pct": round((price - fa) / fa * 100.0, 1) if (price > 0 and fa > 0) else None,
                "zone": _eval_zone(price, ch, fa, ex),
            }

        dy_latest = round(latest_cash / price * 100.0, 2) if (price > 0 and latest_cash > 0) else 0.0
        dy_avg5 = round(avg5_cash / price * 100.0, 2) if (price > 0 and avg5_cash > 0) else 0.0

        yield_val_avg5 = _calc_yield_prices(avg5_cash, 0.06, 0.05, 0.04)
        yield_val_latest = _calc_yield_prices(latest_cash, 0.06, 0.05, 0.04)
        yield_val_total5 = _calc_yield_prices(avg5_total, 0.06, 0.05, 0.04)

        # --- 2. PBR Valuation (5-year official TWSE PBR percentiles: 15% / 50% / 85%) ---
        pbr_vals = sorted([v for _, v in daily_pbr])
        if len(pbr_vals) >= 30:
            pbr_min = round(pbr_vals[0], 2)
            pbr_max = round(pbr_vals[-1], 2)
            pbr_mean = round(sum(pbr_vals) / len(pbr_vals), 2)
            pbr_cheap_x = round(_percentile(pbr_vals, 0.15), 2)
            pbr_fair_x = round(_percentile(pbr_vals, 0.50), 2)
            pbr_exp_x = round(_percentile(pbr_vals, 0.85), 2)
            # Current percentile rank
            below_cnt = sum(1 for v in pbr_vals if v <= live_pbr)
            pbr_pct_rank = round(below_cnt / len(pbr_vals) * 100.0, 1)
        else:
            pbr_min, pbr_max, pbr_mean = 0.8, 1.6, 1.2
            pbr_cheap_x, pbr_fair_x, pbr_exp_x = 0.95, 1.20, 1.45
            pbr_pct_rank = 50.0

        pbr_cheap_p = round(bvps * pbr_cheap_x, 2)
        pbr_fair_p = round(bvps * pbr_fair_x, 2)
        pbr_exp_p = round(bvps * pbr_exp_x, 2)
        pbr_zone = _eval_zone(price, pbr_cheap_p, pbr_fair_p, pbr_exp_p)

        # --- 3. Monthly K Bollinger Bands (Lower Band = Best Buy Price) ---
        mbb_out = None
        bars = bb_bars_map.get(code)
        if bars and calc_bb_fn:
            bb_series = calc_bb_fn(bars, n=20, num_std=2.0)
            if bb_series:
                cur_bb = bb_series[-1]
                # Use freshest live price for distance/signal comparisons
                ref_p = price if price > 0 else cur_bb["close"]
                upper = cur_bb["upper"]
                mid = cur_bb["mid"]
                lower = cur_bb["lower"]
                std = cur_bb["std"]
                minus1 = round(mid - std, 2)
                near_lower_hi = round(lower * 1.05, 2)
                band_w = upper - lower
                live_pct_b = round((ref_p - lower) / band_w * 100.0, 1) if band_w > 0 else 50.0
                dist_lower_pct = round((ref_p - lower) / lower * 100.0, 1) if lower > 0 else None
                dist_mid_pct = round((ref_p - mid) / mid * 100.0, 1) if mid > 0 else None

                if ref_p <= lower:
                    bb_verdict = "已觸及／跌破月布林下緣・終極最佳買點"
                    bb_sig = "bull"
                elif ref_p <= near_lower_hi or live_pct_b <= 15.0:
                    bb_verdict = "逼近月布林下緣・最佳買進區"
                    bb_sig = "bull"
                elif ref_p <= minus1 or live_pct_b <= 25.0:
                    bb_verdict = "落入中下軌偏低區 (-1σ)・分批佈局觀察"
                    bb_sig = "bull_warn"
                elif ref_p <= mid:
                    bb_verdict = "月布林中軌之下・距下緣尚有空間"
                    bb_sig = "neutral"
                elif live_pct_b >= 90.0:
                    bb_verdict = "逼近月布林上緣・高檔警戒"
                    bb_sig = "bear"
                else:
                    bb_verdict = "月布林中軌之上・尚未接近下緣"
                    bb_sig = "neutral"

                mbb_out = {
                    "ym": cur_bb["ym"],
                    "last_date": cur_bb["last_date"],
                    "upper": upper,
                    "mid": mid,
                    "minus1": minus1,
                    "lower": lower,
                    "near_lower_hi": near_lower_hi,
                    "pct_b": live_pct_b,
                    "dist_lower_pct": dist_lower_pct,
                    "dist_mid_pct": dist_mid_pct,
                    "verdict": bb_verdict,
                    "signal": bb_sig,
                    "history_24m": bb_series[-24:],
                }

        # Combined synthesis text
        y_code = yield_val_latest["zone"]["code"]
        p_code = pbr_zone["code"]
        if y_code in ("cheap", "fair_low") and p_code in ("cheap", "fair_low"):
            combined = "雙估價同步偏低・中長線具存股價值"
            combined_sig = "bull"
        elif y_code == "expensive" and p_code == "expensive":
            combined = "雙估價皆偏貴・不宜追高"
            combined_sig = "bear"
        elif p_code in ("cheap", "fair_low") and y_code in ("fair_high", "expensive"):
            combined = "淨值比偏低但殖利率偏高價（留意今年配息）"
            combined_sig = "bull_warn"
        elif y_code in ("cheap", "fair_low") and p_code in ("fair_high", "expensive"):
            combined = "殖利率具吸引力但淨值比偏高（中性分批）"
            combined_sig = "bull_warn"
        else:
            combined = "位於合理偏高區・等待回測合理價分批"
            combined_sig = "neutral"

        stocks_out.append({
            "code": code,
            "name": spec["name"],
            "tag": spec["tag"],
            "note": spec["note"],
            "price": price,
            "chg_1d": chg_1d,
            "chg_1w": chg_1w,
            "chg_1m": chg_1m,
            "chg_3m": chg_3m,
            "sma60": sma60,
            "above_ma60": (price >= sma60) if (price and sma60) else None,
            "mc_yi": mc_yi,
            "eps_ttm": eps_ttm,
            "pe_ttm": pe_ttm,
            "roe_fq": roe_fq,
            "bvps": bvps,
            "bvps_basis": bvps_basis,
            "live_pbr": live_pbr,
            "dividends": {
                "annual": recent_5,
                "latest_year": latest_div["year"],
                "latest_cash": latest_cash,
                "latest_stock": latest_div["stock"],
                "avg5_cash": avg5_cash,
                "avg5_total": avg5_total,
                "dy_latest": dy_latest,
                "dy_avg5": dy_avg5,
            },
            "yield_valuation": {
                "latest_cash": yield_val_latest,
                "avg5_cash": yield_val_avg5,
                "avg5_total": yield_val_total5,
            },
            "pbr_valuation": {
                "cheap_x": pbr_cheap_x,
                "fair_x": pbr_fair_x,
                "expensive_x": pbr_exp_x,
                "min_5y": pbr_min,
                "max_5y": pbr_max,
                "mean_5y": pbr_mean,
                "pct_rank": pbr_pct_rank,
                "cheap": pbr_cheap_p,
                "fair": pbr_fair_p,
                "expensive": pbr_exp_p,
                "vs_fair_pct": round((price - pbr_fair_p) / pbr_fair_p * 100.0, 1) if (price > 0 and pbr_fair_p > 0) else None,
                "zone": pbr_zone,
                "history_monthly": monthly_pbr[-60:],
            },
            "monthly_bollinger": mbb_out,
            "combined": combined,
            "combined_signal": combined_sig,
        })

    return {
        "stocks": stocks_out,
        "default_yield_tiers": {"cheap": 6.0, "fair": 5.0, "expensive": 4.0},
        "source": "TWSE 證交所官方 BWIBBU 淨值比 + FinMind MOPS 歷年股利與5年PBR + TradingView 即時報價",
    }
