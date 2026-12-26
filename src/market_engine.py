# -*- coding: utf-8 -*-
"""
台股與國際股市多空自動分析核心引擎
涵蓋 12 項核心指標：
1-7. 費半、納斯達克、S&P500、道瓊、韓國KOSPI、台股大盤、台股OTC 月KD (9,3,3) 金叉/死叉
8-9. 台股上市 / 上櫃(OTC) 股票跌破季線 (60MA) 比例
10.  台股大盤融資維持率
11-12. 台股大盤月K布林通道 (20MA ± 2σ) 中軌位置與上下軌觸及狀態
"""

import csv
import datetime
import http.cookiejar
import io
import json
import math
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import certifi
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    _HAS_REQUESTS = True
except ImportError:
    _HAS_REQUESTS = False

from business_cycle_engine import fetch_business_cycle
from concepts_engine import fetch_us_tw_concepts
from financials_engine import fetch_financials_valuation
from sectors_engine import fetch_sectors_and_leaders

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
}


class _UrllibResponse:
    def __init__(self, status_code: int, body: bytes):
        self.status_code = status_code
        self.content = body
        self.text = body.decode("utf-8", errors="replace")

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return json.loads(self.text)


class _UrllibSession:
    """Zero-dependency stdlib fallback matching requests.Session .get/.post with cookies."""
    def __init__(self, headers: dict):
        self.headers = dict(headers)
        self._ctx = ssl.create_default_context()
        self._cj = http.cookiejar.CookieJar()
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self._cj),
            urllib.request.HTTPSHandler(context=self._ctx),
        )

    def _req(self, method: str, url: str, json_body=None, data_body=None, headers=None, timeout: int = 20):
        data = None
        hdrs = dict(self.headers)
        if headers:
            hdrs.update(headers)
        if json_body is not None:
            data = json.dumps(json_body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
        elif data_body is not None:
            if isinstance(data_body, dict):
                data = urllib.parse.urlencode(data_body).encode("utf-8")
            elif isinstance(data_body, str):
                data = data_body.encode("utf-8")
            else:
                data = data_body
            hdrs.setdefault("Content-Type", "application/x-www-form-urlencoded")
        last_err = None
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
                with self._opener.open(req, timeout=timeout) as resp:
                    return _UrllibResponse(resp.status, resp.read())
            except urllib.error.HTTPError as e:
                body = e.read() if hasattr(e, "read") else b""
                if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(0.6 * (attempt + 1))
                    continue
                return _UrllibResponse(e.code, body)
            except Exception as e:
                last_err = e
                if attempt < 2:
                    time.sleep(0.6 * (attempt + 1))
                    continue
                raise last_err

    def get(self, url: str, headers=None, timeout: int = 20):
        return self._req("GET", url, headers=headers, timeout=timeout)

    def post(self, url: str, json=None, data=None, headers=None, timeout: int = 20):
        return self._req("POST", url, json_body=json, data_body=data, headers=headers, timeout=timeout)


def _create_session():
    if not _HAS_REQUESTS:
        return _UrllibSession(HEADERS)
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=0.6,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"],
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=16, pool_maxsize=16)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(HEADERS)
    ca_path = certifi.where()
    if ca_path and os.path.exists(ca_path):
        session.verify = ca_path
    return session


def _ny_offset_hours(utc_dt: datetime.datetime) -> int:
    """Compute US Eastern timezone offset (-4 EDT or -5 EST) without external tzdata."""
    y = utc_dt.year
    mar1 = datetime.datetime(y, 3, 1, tzinfo=datetime.timezone.utc)
    dst_start = mar1 + datetime.timedelta(days=(6 - mar1.weekday()) % 7 + 7, hours=7)
    nov1 = datetime.datetime(y, 11, 1, tzinfo=datetime.timezone.utc)
    dst_end = nov1 + datetime.timedelta(days=(6 - nov1.weekday()) % 7, hours=6)
    return -4 if dst_start <= utc_dt < dst_end else -5


def _to_local_ym(ts: int, tz_name: str, default_offset_sec: int):
    utc_dt = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc)
    if tz_name == "America/New_York":
        off = _ny_offset_hours(utc_dt) * 3600
    elif tz_name == "Asia/Taipei":
        off = 8 * 3600
    elif tz_name == "Asia/Seoul":
        off = 9 * 3600
    else:
        off = default_offset_sec or 0
    local_dt = utc_dt + datetime.timedelta(seconds=off)
    return (local_dt.year, local_dt.month), local_dt.strftime("%Y-%m-%d")


def fetch_yahoo_monthly(session, symbol: str):
    """Fetch 10-year monthly OHLC from Yahoo Finance and deduplicate current-month intraday bar."""
    urls = [
        f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=10y&interval=1mo",
        f"https://query2.finance.yahoo.com/v8/finance/chart/{symbol}?range=10y&interval=1mo",
    ]
    last_err = None
    data = None
    for url in urls:
        try:
            r = session.get(url, timeout=20)
            r.raise_for_status()
            data = r.json()
            if data.get("chart", {}).get("result"):
                break
        except Exception as e:
            last_err = e
    if not data or not data.get("chart", {}).get("result"):
        raise RuntimeError(f"無法取得 {symbol} 月K資料: {last_err}")

    res = data["chart"]["result"][0]
    meta = res.get("meta", {})
    tz_name = meta.get("exchangeTimezoneName", "")
    gmtoffset = meta.get("gmtoffset", 0)
    ts_list = res.get("timestamp") or []
    q = res["indicators"]["quote"][0]

    months = {}
    order = []
    for i, ts in enumerate(ts_list):
        o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
        if c is None or h is None or l is None:
            continue
        if o is None:
            o = c
        ym, date_str = _to_local_ym(ts, tz_name, gmtoffset)
        if ym not in months:
            months[ym] = {
                "ym": f"{ym[0]}-{ym[1]:02d}",
                "last_date": date_str,
                "open": float(o),
                "high": float(h),
                "low": float(l),
                "close": float(c),
            }
            order.append(ym)
        else:
            b = months[ym]
            b["high"] = max(b["high"], float(h))
            b["low"] = min(b["low"], float(l))
            b["close"] = float(c)
            b["last_date"] = date_str

    bars = [months[ym] for ym in order]
    if len(bars) < 20:
        raise RuntimeError(f"{symbol} 月K筆數不足 ({len(bars)})")

    # Sync latest regularMarketPrice if newer than last bar close
    rmp = meta.get("regularMarketPrice")
    rmt = meta.get("regularMarketTime")
    if rmp is not None and rmt is not None:
        ym_now, date_now = _to_local_ym(rmt, tz_name, gmtoffset)
        ym_str = f"{ym_now[0]}-{ym_now[1]:02d}"
        if bars[-1]["ym"] == ym_str:
            bars[-1]["close"] = float(rmp)
            bars[-1]["high"] = max(bars[-1]["high"], float(rmp))
            bars[-1]["low"] = min(bars[-1]["low"], float(rmp))
            if date_now > bars[-1]["last_date"]:
                bars[-1]["last_date"] = date_now
    return bars


def fetch_otc_monthly(session):
    """Fetch 10-year daily TPEx (OTC) index from FinMind + latest month from official TPEx OpenAPI."""
    start_year = datetime.date.today().year - 10
    url_fm = (
        f"https://api.finmindtrade.com/api/v4/data"
        f"?dataset=TaiwanStockPrice&data_id=TPEx&start_date={start_year}-01-01"
    )
    r1 = session.get(url_fm, timeout=25)
    r1.raise_for_status()
    j1 = r1.json()
    daily = j1.get("data", [])
    if not daily:
        raise RuntimeError(f"FinMind 櫃買指數資料為空: {j1.get('msg')}")

    daily_map = {}
    for d in daily:
        try:
            daily_map[d["date"]] = (
                float(d["open"]),
                float(d["max"]),
                float(d["min"]),
                float(d["close"]),
            )
        except Exception:
            continue

    # Merge official TPEx OpenAPI current-month quotes for freshest close
    try:
        r2 = session.get("https://www.tpex.org.tw/openapi/v1/tpex_index", timeout=15)
        if r2.status_code == 200:
            for row in r2.json():
                ds = str(row.get("Date", "")).strip()
                if len(ds) == 8 and ds.isdigit():
                    dt = f"{ds[:4]}-{ds[4:6]}-{ds[6:8]}"
                    daily_map[dt] = (
                        float(str(row["Open"]).replace(",", "")),
                        float(str(row["High"]).replace(",", "")),
                        float(str(row["Low"]).replace(",", "")),
                        float(str(row["Close"]).replace(",", "")),
                    )
    except Exception:
        pass

    months = {}
    order = []
    for dt in sorted(daily_map.keys()):
        o, h, l, c = daily_map[dt]
        ym = dt[:7]
        if ym not in months:
            months[ym] = {
                "ym": ym,
                "last_date": dt,
                "open": o,
                "high": h,
                "low": l,
                "close": c,
            }
            order.append(ym)
        else:
            b = months[ym]
            b["high"] = max(b["high"], h)
            b["low"] = min(b["low"], l)
            b["close"] = c
            b["last_date"] = dt

    bars = [months[ym] for ym in order]
    if len(bars) < 20:
        raise RuntimeError(f"台股OTC月K筆數不足 ({len(bars)})")
    return bars


def calc_kd(bars, n: int = 9):
    """Taiwan standard Stochastic KD (9, 3, 3) with initial K=50, D=50."""
    k, d = 50.0, 50.0
    series = []
    for i, b in enumerate(bars):
        window = bars[max(0, i - n + 1): i + 1]
        ll = min(x["low"] for x in window)
        hh = max(x["high"] for x in window)
        rsv = 50.0 if hh == ll else (b["close"] - ll) / (hh - ll) * 100.0
        k = (2.0 / 3.0) * k + (1.0 / 3.0) * rsv
        d = (2.0 / 3.0) * d + (1.0 / 3.0) * k
        series.append({
            "ym": b["ym"],
            "last_date": b["last_date"],
            "open": round(b["open"], 2),
            "high": round(b["high"], 2),
            "low": round(b["low"], 2),
            "close": round(b["close"], 2),
            "rsv": round(rsv, 2),
            "K": round(k, 2),
            "D": round(d, 2),
            "diff": round(k - d, 2),
        })
    return series


def calc_bollinger(bars, n: int = 20, num_std: float = 2.0):
    """Standard Bollinger Bands (20-period SMA ± 2 population std, matching XQ/三竹/TradingView)."""
    series = []
    for i, b in enumerate(bars):
        if i + 1 < n:
            continue
        closes = [x["close"] for x in bars[i - n + 1: i + 1]]
        mid = sum(closes) / n
        var = sum((x - mid) ** 2 for x in closes) / n
        std = math.sqrt(var)
        upper = mid + num_std * std
        lower = mid - num_std * std
        band_w = upper - lower
        pct_b = ((b["close"] - lower) / band_w * 100.0) if band_w > 0 else 50.0
        series.append({
            "ym": b["ym"],
            "last_date": b["last_date"],
            "open": round(b["open"], 2),
            "high": round(b["high"], 2),
            "low": round(b["low"], 2),
            "close": round(b["close"], 2),
            "upper": round(upper, 2),
            "mid": round(mid, 2),
            "lower": round(lower, 2),
            "std": round(std, 2),
            "pct_b": round(pct_b, 2),
        })
    return series


def analyze_kd_item(item_no: int, question: str, name: str, symbol: str, bars, source_label: str):
    series = calc_kd(bars, n=9)
    cur = series[-1]
    prev = series[-2]
    prev_close = series[-2]["close"]
    mom_pct = ((cur["close"] - prev_close) / prev_close * 100.0) if prev_close else 0.0

    is_golden = cur["K"] > cur["D"]
    was_golden = prev["K"] > prev["D"]
    k_rising = cur["K"] >= prev["K"]
    gap_widening = abs(cur["diff"]) >= abs(prev["diff"])

    if is_golden:
        if not was_golden:
            state = "剛轉金叉"
            detail = f"本月 K({cur['K']:.2f}) 向上突破 D({cur['D']:.2f})，由死叉翻多"
            signal = "bull"
            score_ratio = 1.0
        elif cur["K"] >= 80 and k_rising:
            state = "高檔鈍化金叉"
            detail = f"K({cur['K']:.2f}) > D({cur['D']:.2f}) 且位於 80 以上強勢鈍化"
            signal = "bull"
            score_ratio = 0.95
        elif k_rising:
            state = "金叉延續"
            detail = f"K({cur['K']:.2f}) > D({cur['D']:.2f}) 且 K 值持續上揚，多頭動能穩健"
            signal = "bull"
            score_ratio = 1.0
        else:
            state = "金叉收斂"
            detail = f"雖維持金叉 K({cur['K']:.2f}) > D({cur['D']:.2f})，但 K 值自上月({prev['K']:.2f})回落"
            signal = "bull_warn"
            score_ratio = 0.72
    else:
        if was_golden:
            state = "剛轉死叉"
            detail = f"本月 K({cur['K']:.2f}) 跌破 D({cur['D']:.2f})，中長線動能轉弱"
            signal = "bear"
            score_ratio = 0.0
        elif cur["K"] <= 20 and not k_rising:
            state = "低檔鈍化死叉"
            detail = f"K({cur['K']:.2f}) < D({cur['D']:.2f}) 且落於 20 以下超賣區"
            signal = "bear"
            score_ratio = 0.1
        elif not gap_widening and k_rising:
            state = "死叉收斂"
            detail = f"仍為死叉 K({cur['K']:.2f}) < D({cur['D']:.2f})，但開口收斂、築底觀察"
            signal = "bear_warn"
            score_ratio = 0.30
        else:
            state = "死叉延續"
            detail = f"K({cur['K']:.2f}) < D({cur['D']:.2f})，空頭動能持續（上月 K={prev['K']:.2f}, D={prev['D']:.2f}）"
            signal = "bear"
            score_ratio = 0.0

    return {
        "no": item_no,
        "question": question,
        "name": name,
        "symbol": symbol,
        "is_golden": is_golden,
        "verdict": "金叉" if is_golden else "死叉",
        "state": state,
        "signal": signal,
        "score_ratio": score_ratio,
        "close": cur["close"],
        "mom_pct": round(mom_pct, 2),
        "K": cur["K"],
        "D": cur["D"],
        "diff": cur["diff"],
        "prev_K": prev["K"],
        "prev_D": prev["D"],
        "ym": cur["ym"],
        "last_date": cur["last_date"],
        "detail": detail,
        "source": source_label,
        "history": series[-15:],  # last 15 months for charting
    }


def fetch_market_breadth(session):
    """
    Fetch TWSE & TPEx stocks below 60-day MA (季線) by intersecting official TWSE/TPEx
    4-digit common stock lists with TradingView Taiwan Scanner real-time close & SMA60.
    Also returns TradingView close-price map for margin-ratio fallback.
    """
    twse_official = set()
    tpex_official = set()
    twse_day_prices = {}
    twse_day_date = ""

    def _get_twse_list():
        r = session.get("https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL", timeout=20)
        r.raise_for_status()
        rows = r.json()
        codes = set()
        prices = {}
        dt = ""
        for x in rows:
            c = str(x.get("Code", "")).strip()
            if not dt and x.get("Date"):
                dt = str(x["Date"]).strip()
            if re.fullmatch(r"[1-9]\d{3}", c):
                codes.add(c)
            try:
                p = float(str(x.get("ClosingPrice", "")).replace(",", ""))
                if p > 0:
                    prices[c] = p
            except Exception:
                pass
        return codes, prices, dt

    def _get_tpex_list():
        r = session.get("https://www.tpex.org.tw/openapi/v1/tpex_mainboard_quotes", timeout=20)
        r.raise_for_status()
        rows = r.json()
        codes = set()
        for x in rows:
            c = str(x.get("SecuritiesCompanyCode", "")).strip()
            if re.fullmatch(r"[1-9]\d{3}", c):
                codes.add(c)
        return codes

    def _get_tv(exchange: str):
        url = "https://scanner.tradingview.com/taiwan/scan"
        payload = {
            "filter": [{"left": "exchange", "operation": "equal", "right": exchange}],
            "columns": ["name", "close", "SMA60", "SMA20", "SMA200", "type", "subtype"],
            "range": [0, 5000],
        }
        r = session.post(url, json=payload, timeout=20)
        r.raise_for_status()
        rows = r.json().get("data", [])
        return {row["d"][0]: row["d"] for row in rows}

    with ThreadPoolExecutor(max_workers=4) as ex:
        f_twse = ex.submit(_get_twse_list)
        f_tpex = ex.submit(_get_tpex_list)
        f_tv_twse = ex.submit(_get_tv, "TWSE")
        f_tv_tpex = ex.submit(_get_tv, "TPEX")

        try:
            twse_official, twse_day_prices, twse_day_date = f_twse.result()
        except Exception:
            twse_official = set()
        try:
            tpex_official = f_tpex.result()
        except Exception:
            tpex_official = set()

        tv_twse = f_tv_twse.result()
        tv_tpex = f_tv_tpex.result()

    def _compute_breadth(tv_map, official_codes, market_label):
        valid = []
        if official_codes:
            for code in official_codes:
                row = tv_map.get(code)
                if row and row[1] is not None and row[2] is not None and row[2] > 0:
                    valid.append(row)
        else:
            # Fallback if official OpenAPI list temporarily unavailable
            for code, row in tv_map.items():
                if (
                    re.fullmatch(r"[1-9]\d{3}", code)
                    and row[5] == "stock"
                    and row[1] is not None
                    and row[2] is not None
                    and row[2] > 0
                ):
                    valid.append(row)

        total = len(valid)
        if total == 0:
            raise RuntimeError(f"無法計算 {market_label} 季線比例（有效檔數為 0）")
        below = sum(1 for r in valid if r[1] < r[2])
        above = total - below
        below_pct = below / total * 100.0
        above_pct = 100.0 - below_pct

        # Also track 20MA (月線) and 200MA (年線) for richer context
        valid_20 = [r for r in valid if r[3] is not None and r[3] > 0]
        below_20_pct = (
            sum(1 for r in valid_20 if r[1] < r[3]) / len(valid_20) * 100.0
            if valid_20 else None
        )
        valid_200 = [r for r in valid if r[4] is not None and r[4] > 0]
        below_200_pct = (
            sum(1 for r in valid_200 if r[1] < r[4]) / len(valid_200) * 100.0
            if valid_200 else None
        )

        if below_pct >= 80:
            state = "極度弱勢／超跌警戒"
            signal = "bear"
        elif below_pct >= 65:
            state = "明顯偏空"
            signal = "bear"
        elif below_pct >= 50:
            state = "略微偏空"
            signal = "bear_warn"
        elif below_pct >= 35:
            state = "溫和偏多"
            signal = "bull_warn"
        elif below_pct >= 20:
            state = "多頭強勢"
            signal = "bull"
        else:
            state = "全面多頭／留意過熱"
            signal = "bull"

        return {
            "market": market_label,
            "total": total,
            "below_count": below,
            "above_count": above,
            "below_pct": round(below_pct, 2),
            "above_pct": round(above_pct, 2),
            "below_ma20_pct": round(below_20_pct, 2) if below_20_pct is not None else None,
            "below_ma200_pct": round(below_200_pct, 2) if below_200_pct is not None else None,
            "state": state,
            "signal": signal,
            "source": "TWSE/TPEx 官方清單 + TradingView 即時季線(60MA)",
        }

    twse_breadth = _compute_breadth(tv_twse, twse_official, "台股上市(TWSE)")
    tpex_breadth = _compute_breadth(tv_tpex, tpex_official, "台股上櫃(OTC)")
    tv_twse_prices = {
        code: float(row[1]) for code, row in tv_twse.items() if row[1] is not None and row[1] > 0
    }
    return twse_breadth, tpex_breadth, twse_day_prices, twse_day_date, tv_twse_prices


def fetch_margin_maintenance(session, fallback_prices: dict, tv_prices: dict):
    """
    Calculate official TWSE Market Margin Maintenance Ratio (大盤融資維持率):
      大盤融資維持率 = Σ(各檔融資今日餘額張數 × 1000 × 同日收盤價) ÷ 大盤融資總餘額金額 × 100%
    Uses official TWSE MI_MARGN + same-date MI_INDEX closing prices (fallback to STOCK_DAY_ALL / TradingView
    for the tiny ~0.01% of zero-volume securities).
    """
    r = session.get(
        "https://www.twse.com.tw/rwd/zh/marginTrading/MI_MARGN?selectType=ALL&response=json",
        timeout=20,
    )
    r.raise_for_status()
    j = r.json()
    if j.get("stat") != "OK" or len(j.get("tables", [])) < 2:
        raise RuntimeError(f"TWSE 融資資料異常: {j.get('stat')}")

    raw_date = str(j.get("date", ""))
    date_fmt = f"{raw_date[:4]}-{raw_date[4:6]}-{raw_date[6:8]}" if len(raw_date) == 8 else raw_date

    # Extract summary row from Table 0
    total_margin_k = None
    prev_margin_k = None
    for row in j["tables"][0]["data"]:
        if "融資金額" in str(row[0]):
            prev_margin_k = float(str(row[4]).replace(",", ""))
            total_margin_k = float(str(row[5]).replace(",", ""))
            break
    if not total_margin_k or total_margin_k <= 0:
        raise RuntimeError("無法讀取大盤融資總餘額")

    # Fetch same-date official closing prices via MI_INDEX so numerator & denominator match date exactly
    same_date_prices = {}
    try:
        r_mi = session.get(
            f"https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date={raw_date}&type=ALLBUT0999&response=json",
            timeout=20,
        )
        j_mi = r_mi.json()
        for tbl in j_mi.get("tables", []):
            fields = tbl.get("fields", [])
            if "證券代號" in fields and "收盤價" in fields:
                ci = fields.index("證券代號")
                pi = fields.index("收盤價")
                for row in tbl.get("data", []):
                    try:
                        p = float(str(row[pi]).replace(",", ""))
                        if p > 0:
                            same_date_prices[str(row[ci]).strip()] = p
                    except Exception:
                        pass
    except Exception:
        pass

    tot_mv = 0.0
    matched = 0
    total_pos = 0
    for row in j["tables"][1]["data"]:
        code = str(row[0]).strip()
        try:
            bal_lots = float(str(row[6]).replace(",", ""))
        except Exception:
            continue
        if bal_lots <= 0:
            continue
        total_pos += 1
        price = same_date_prices.get(code) or fallback_prices.get(code) or tv_prices.get(code)
        if price and price > 0:
            tot_mv += bal_lots * 1000.0 * price
            matched += 1

    total_loan_ntd = total_margin_k * 1000.0
    ratio = (tot_mv / total_loan_ntd) * 100.0
    loan_change_yi = ((total_margin_k - prev_margin_k) / 1e5) if prev_margin_k else 0.0

    if ratio >= 175:
        state = "高檔過熱區／槓桿偏高"
        signal = "bull_warn"
        note = "維持率高於 175%，多頭獲利豐厚，但須留意籌碼過熱與獲利了結賣壓。"
    elif ratio >= 160:
        state = "健康偏多區"
        signal = "bull"
        note = "維持率介於 160%~175%，屬正常多頭安全水位，無融資追繳壓力。"
    elif ratio >= 150:
        state = "中性穩定區"
        signal = "neutral"
        note = "維持率介於 150%~160%，籌碼尚穩、距 130% 追繳線仍有緩衝，但多頭動能收斂。"
    elif ratio >= 140:
        state = "壓力警戒區"
        signal = "bear_warn"
        note = "維持率跌落 150% 以下，部分高融資個股開始承受套牢與減碼壓力。"
    elif ratio >= 130:
        state = "追繳警戒區／風險升高"
        signal = "bear"
        note = "逼近 130% 法定追繳門檻，若大盤續跌極易引爆多殺多與斷頭賣壓。"
    else:
        state = "斷頭恐慌區／超跌落底觀察"
        signal = "bear"
        note = "跌破 130% 追繳斷頭線！市場進入恐慌清洗階段，歷史經驗顯示籌碼洗淨後常近波段低點。"

    return {
        "ratio": round(ratio, 2),
        "date": date_fmt,
        "total_mv_yi": round(tot_mv / 1e8, 2),
        "total_loan_yi": round(total_loan_ntd / 1e8, 2),
        "loan_change_yi": round(loan_change_yi, 2),
        "matched_count": matched,
        "total_pos_count": total_pos,
        "state": state,
        "signal": signal,
        "note": note,
        "source": f"TWSE 證交所官方信用交易統計 ({date_fmt})",
    }


def analyze_bollinger_twii(twii_bars):
    bb_series = calc_bollinger(twii_bars, n=20, num_std=2.0)
    cur = bb_series[-1]
    close = cur["close"]
    high = cur["high"]
    low = cur["low"]
    upper = cur["upper"]
    mid = cur["mid"]
    lower = cur["lower"]
    pct_b = cur["pct_b"]

    above_mid = close >= mid
    dist_mid_pct = (close - mid) / mid * 100.0
    dist_upper_pct = (upper - close) / close * 100.0
    dist_lower_pct = (close - lower) / close * 100.0

    # Item 11: Mid-band position
    if above_mid:
        mid_verdict = "月K布林中軌之上"
        mid_signal = "bull"
        mid_detail = f"現價 {close:,.2f} 高於 20月均線(中軌) {mid:,.2f}，正乖離 +{dist_mid_pct:.2f}%，長線中軌支撐有效"
    else:
        mid_verdict = "月K布林中軌之下"
        mid_signal = "bear"
        mid_detail = f"現價 {close:,.2f} 低於 20月均線(中軌) {mid:,.2f}，負乖離 {dist_mid_pct:.2f}%，長線結構轉空"

    # Item 12: Touching Upper / Lower Band
    touch_upper_close = close >= upper * 0.99
    touch_upper_high = high >= upper * 0.99
    near_upper = (not touch_upper_high) and (close >= upper * 0.96 or pct_b >= 90.0)

    touch_lower_close = close <= lower * 1.01
    touch_lower_low = low <= lower * 1.01
    near_lower = (not touch_lower_low) and (close <= lower * 1.04 or pct_b <= 10.0)

    if touch_upper_close:
        band_verdict = "已觸及／突破月布林上軌"
        band_signal = "bull_warn"
        band_zone = "upper_touch"
        band_detail = f"收盤 {close:,.2f} 觸及上軌 {upper:,.2f}（%B={pct_b:.1f}%），長線極強勢但須防高檔乖離拉回"
    elif touch_upper_high:
        band_verdict = "本月高點曾觸及月布林上軌"
        band_signal = "bull_warn"
        band_zone = "upper_touch"
        band_detail = f"本月高點 {high:,.2f} 觸及上軌 {upper:,.2f} 後回落至 {close:,.2f}（%B={pct_b:.1f}%）"
    elif near_upper:
        band_verdict = "逼近月布林上軌（未觸及）"
        band_signal = "bull"
        band_zone = "upper_near"
        band_detail = f"距上軌 {upper:,.2f} 僅 +{dist_upper_pct:.2f}%（%B={pct_b:.1f}%），位於強勢區"
    elif touch_lower_close:
        band_verdict = "已觸及／跌破月布林下軌"
        band_signal = "bear"
        band_zone = "lower_touch"
        band_detail = f"收盤 {close:,.2f} 觸及下軌 {lower:,.2f}（%B={pct_b:.1f}%），極端超賣區，留意長線支撐"
    elif touch_lower_low:
        band_verdict = "本月低點曾觸及月布林下軌"
        band_signal = "bear_warn"
        band_zone = "lower_touch"
        band_detail = f"本月低點 {low:,.2f} 觸及下軌 {lower:,.2f} 後反彈至 {close:,.2f}（%B={pct_b:.1f}%）"
    elif near_lower:
        band_verdict = "逼近月布林下軌（未觸及）"
        band_signal = "bear"
        band_zone = "lower_near"
        band_detail = f"距下軌 {lower:,.2f} 僅 {dist_lower_pct:.2f}%（%B={pct_b:.1f}%），位於弱勢低檔區"
    else:
        region_txt = "中上軌區間" if above_mid else "中下軌區間"
        band_verdict = f"未觸及上下軌（位於{region_txt}）"
        band_signal = "neutral"
        band_zone = "middle"
        band_detail = (
            f"未觸及上軌({upper:,.2f}，距+{dist_upper_pct:.1f}%) 亦未觸及下軌({lower:,.2f}，距-{dist_lower_pct:.1f}%)，"
            f"目前 %B={pct_b:.1f}%"
        )

    return {
        "ym": cur["ym"],
        "last_date": cur["last_date"],
        "close": close,
        "high": high,
        "low": low,
        "upper": upper,
        "mid": mid,
        "lower": lower,
        "pct_b": pct_b,
        "above_mid": above_mid,
        "dist_mid_pct": round(dist_mid_pct, 2),
        "dist_upper_pct": round(dist_upper_pct, 2),
        "dist_lower_pct": round(dist_lower_pct, 2),
        "mid_verdict": mid_verdict,
        "mid_signal": mid_signal,
        "mid_detail": mid_detail,
        "band_verdict": band_verdict,
        "band_signal": band_signal,
        "band_zone": band_zone,
        "band_detail": band_detail,
        "history": bb_series[-24:],  # last 24 months for charting
        "source": "Yahoo Finance (^TWII) 20月布林通道 (20MA ± 2σ)",
    }


def compute_overall_analysis(kd_list, twse_b, tpex_b, margin, bb):
    """Compute weighted 0-100 Bull/Bear score and generate concrete actionable Chinese commentary."""
    # Pillar 1: Global Monthly KD (items 1-5, 25 pts -> 5 pts each)
    intl_items = kd_list[:5]
    p_intl = sum(x["score_ratio"] * 5.0 for x in intl_items)
    intl_golden = sum(1 for x in intl_items if x["is_golden"])

    # Pillar 2: Taiwan Monthly KD (items 6-7, 25 pts -> TWII 15 + OTC 10)
    twii_kd = kd_list[5]
    otc_kd = kd_list[6]
    p_tw_kd = twii_kd["score_ratio"] * 15.0 + otc_kd["score_ratio"] * 10.0

    # Pillar 3: Market Breadth 60MA (items 8-9, 20 pts -> TWSE 10 + TPEx 10)
    p_breadth = (twse_b["above_pct"] / 100.0) * 10.0 + (tpex_b["above_pct"] / 100.0) * 10.0

    # Pillar 4: Margin Maintenance Ratio (item 10, 15 pts)
    r = margin["ratio"]
    if r >= 175:
        p_margin = 13.0
    elif r >= 160:
        p_margin = 12.0 + min(3.0, (r - 160.0) / 15.0 * 3.0)
    elif r >= 150:
        p_margin = 8.5 + (r - 150.0) / 10.0 * 3.5
    elif r >= 140:
        p_margin = 4.0 + (r - 140.0) / 10.0 * 4.5
    elif r >= 130:
        p_margin = 1.0 + (r - 130.0) / 10.0 * 3.0
    else:
        p_margin = 0.0

    # Pillar 5: Monthly Bollinger Position (items 11-12, 15 pts)
    if bb["above_mid"]:
        # 11 base + up to 4 depending on healthy upper channel position
        if bb["pct_b"] >= 98:
            p_bb = 13.0  # strong but stretched
        else:
            p_bb = 11.0 + min(4.0, max(0.0, (bb["pct_b"] - 50.0) / 48.0 * 4.0))
    else:
        p_bb = max(0.0, min(5.0, bb["pct_b"] / 50.0 * 5.0))

    total_score = round(p_intl + p_tw_kd + p_breadth + p_margin + p_bb, 1)

    if total_score >= 80:
        regime = "強勢多頭格局"
        regime_level = "strong_bull"
        action_title = "順勢偏多操作，留意高檔過熱與停利節奏"
    elif total_score >= 62:
        regime = "溫和偏多格局"
        regime_level = "bull"
        action_title = "多頭主軸明確，可維持較高持股、逢回支撐分批布局"
    elif total_score >= 45:
        regime = "多空震盪整理"
        regime_level = "neutral"
        action_title = "趨勢分歧或轉折期，建議區間操作、嚴守紀律不追高"
    elif total_score >= 25:
        regime = "偏空防守格局"
        regime_level = "bear"
        action_title = "中線動能轉弱、個股結構偏空，宜降低持股與槓桿、以防守為主"
    else:
        regime = "空頭警戒格局"
        regime_level = "strong_bear"
        action_title = "全面空頭主導，首重保留現金與風險控管，靜待落底轉折訊號"

    # Dynamic multi-angle narrative commentary
    insights = []

    # 1. Global & Taiwan Monthly KD
    total_golden = sum(1 for x in kd_list if x["is_golden"])
    if total_golden == 7:
        insights.append({
            "tag": "國際與台股月KD",
            "tone": "bull",
            "text": "美股四大指數、韓國 KOSPI、台股大盤與 OTC 共 7 大指數月 KD 全數呈現「金叉」，中長線全球資金與趨勢全面站在多方。",
        })
    elif total_golden == 0:
        insights.append({
            "tag": "國際與台股月KD",
            "tone": "bear",
            "text": (
                f"費半(K={kd_list[0]['K']:.1f})、納指(K={kd_list[1]['K']:.1f})、S&P500、道瓊、韓股與台股上市櫃"
                f"共 7 大指數月 KD 全面呈現「死叉」，代表中長線動能同步處於修正期，反彈前須提防月線級別壓力。"
            ),
        })
    else:
        tw_desc = (
            f"台股大盤月KD「{twii_kd['verdict']}」、OTC月KD「{otc_kd['verdict']}」"
        )
        insights.append({
            "tag": "國際與台股月KD",
            "tone": "bull" if total_golden >= 4 else "bear",
            "text": f"7 大指數中有 {total_golden} 檔月KD為金叉、{7 - total_golden} 檔為死叉（國際5指數 {intl_golden}/5 金叉；{tw_desc}），市場處於跨區分化格局。",
        })

    # 2. Breadth (60MA)
    avg_below = (twse_b["below_pct"] + tpex_b["below_pct"]) / 2.0
    if avg_below >= 75:
        insights.append({
            "tag": "市場廣度（季線結構）",
            "tone": "bear_extreme",
            "text": (
                f"上市 {twse_b['below_pct']:.1f}%（{twse_b['below_count']}/{twse_b['total']}檔）、"
                f"上櫃 {tpex_b['below_pct']:.1f}%（{tpex_b['below_count']}/{tpex_b['total']}檔）股票跌破季線，"
                f"多數個股處於空頭排列；但當跌破比例突破 80% 極端值時，往往也意味市場情緒高度悲觀，短線易出現跌深技術反彈。"
            ),
        })
    elif avg_below >= 55:
        insights.append({
            "tag": "市場廣度（季線結構）",
            "tone": "bear",
            "text": (
                f"上市 {twse_b['below_pct']:.1f}%、上櫃 {tpex_b['below_pct']:.1f}% 股票低於季線，"
                f"超過半數個股弱於中期均線，選股難度偏高，操作應避開跌破季線之弱勢股。"
            ),
        })
    elif avg_below <= 25:
        insights.append({
            "tag": "市場廣度（季線結構）",
            "tone": "bull",
            "text": (
                f"上市僅 {twse_b['below_pct']:.1f}%、上櫃僅 {tpex_b['below_pct']:.1f}% 跌破季線（逾七成五站穩季線），"
                f"類股齊揚、多頭廣度極為健康，唯短線乖離偏大時不宜過度追價。"
            ),
        })
    else:
        insights.append({
            "tag": "市場廣度（季線結構）",
            "tone": "neutral",
            "text": (
                f"上市 {twse_b['below_pct']:.1f}%、上櫃 {tpex_b['below_pct']:.1f}% 股票跌破季線，"
                f"多空家數大致拉鋸，盤面以個股與族群輪動表現為主。"
            ),
        })

    # 3. Margin Maintenance Ratio
    if r < 135:
        m_tone = "bear_extreme"
        m_txt = f"大盤融資維持率降至 {r:.2f}%（逼近或跌破 130% 追繳線），斷頭風險極高；但歷史上融資大幅清洗後常伴隨重要波段底部，宜觀察量縮止穩訊號。"
    elif r < 150:
        m_tone = "bear"
        m_txt = f"大盤融資維持率 {r:.2f}%（融資餘額 {margin['total_loan_yi']:,.1f} 億），已進入套牢警戒區，若指數再探低點須慎防多殺多賣壓。"
    elif r <= 170:
        m_tone = "neutral" if total_score < 45 else "bull"
        extra = "（尚未出現恐慌性斷頭，亦代表籌碼尚未清洗至極致低點）" if total_score < 45 else "（籌碼水位穩健，無追繳風險）"
        m_txt = f"大盤融資維持率 {r:.2f}%（融資股票市值 {margin['total_mv_yi']:,.1f} 億 ÷ 餘額 {margin['total_loan_yi']:,.1f} 億），距 130% 追繳線尚有緩衝{extra}。"
    else:
        m_tone = "bull_warn"
        m_txt = f"大盤融資維持率高達 {r:.2f}%，散戶多頭帳面獲利豐厚，籌碼面偏熱，留意高檔獲利了結震盪。"
    insights.append({"tag": "大盤融資維持率", "tone": m_tone, "text": m_txt})

    # 4. Monthly Bollinger Band Position
    if bb["above_mid"]:
        b_tone = "bull_warn" if bb["band_zone"] == "upper_touch" else "bull"
        b_txt = (
            f"台股大盤 ({bb['close']:,.2f}) 仍站穩月K布林中軌 ({bb['mid']:,.2f}) 之上 +{bb['dist_mid_pct']:.2f}%，"
            f"顯示超長線多頭防線尚未破壞；{bb['band_verdict']}（%B={bb['pct_b']:.1f}%），"
            f"後續重要長線支撐可鎖定月中軌 {bb['mid']:,.0f} 點附近。"
        )
    else:
        b_tone = "bear_extreme" if bb["band_zone"] == "lower_touch" else "bear"
        b_txt = (
            f"台股大盤 ({bb['close']:,.2f}) 已跌破月K布林中軌 ({bb['mid']:,.2f})，長線結構轉弱；"
            f"{bb['band_verdict']}（%B={bb['pct_b']:.1f}%），反彈先視月中軌 {bb['mid']:,.0f} 點為首要反壓。"
        )
    insights.append({"tag": "月K布林通道位階", "tone": b_tone, "text": b_txt})

    # Contrarian / Special alert
    special_alerts = []
    if avg_below >= 80 and bb["above_mid"] and total_golden <= 2:
        special_alerts.append(
            "【結構背離提示】目前呈現「權值／大盤守住月布林中軌，但逾八成個股跌破季線」的明顯分歧，切勿只看加權點數而忽略個股修正風險；同時因廣度極度超跌，空單追空亦須提防急彈軋空。"
        )
    if r <= 135 and avg_below >= 75:
        special_alerts.append(
            "【極端恐慌觀察】融資維持率逼近斷頭區且個股全面跌破季線，屬高風險但也可能孕育中長線左側分批布局機會，請等待日線止跌量縮再行評估。"
        )
    if bb["band_zone"] == "upper_touch" and avg_below <= 25 and r >= 175:
        special_alerts.append(
            "【高檔過熱警示】指數觸及月布林上軌、多數個股乖離偏大且融資維持率高檔，追高風險回報比偏低，建議分批獲利或設定移動停利。"
        )

    return {
        "total_score": total_score,
        "regime": regime,
        "regime_level": regime_level,
        "action_title": action_title,
        "pillars": [
            {"name": "國際5指數月KD", "score": round(p_intl, 1), "max": 25},
            {"name": "台股/OTC月KD", "score": round(p_tw_kd, 1), "max": 25},
            {"name": "上市櫃季線廣度", "score": round(p_breadth, 1), "max": 20},
            {"name": "融資維持率水位", "score": round(p_margin, 1), "max": 15},
            {"name": "月K布林通道位階", "score": round(p_bb, 1), "max": 15},
        ],
        "insights": insights,
        "special_alerts": special_alerts,
    }


def fetch_tw_monthly_revenue_map(session) -> tuple:
    """
    Fetch official latest monthly revenue for ALL TWSE + TPEx stocks in 2 parallel calls:
      - rev_ym: e.g. '2026/11'
      - rev_mom: 單月月增率 (上月比較增減%)
      - rev_yoy_m: 單月年增率 (去年同月增減%)
      - rev_cum_yoy: 月累計年增率 (累計營業收入-前期比較增減%)
    """
    def _parse_float(v):
        if v is None:
            return None
        s = str(v).replace(",", "").strip()
        if not s or s in ("-", "--", "N/A"):
            return None
        try:
            return round(float(s), 1)
        except Exception:
            return None

    def _roc_ym_to_ad(s):
        s = str(s or "").strip()
        if len(s) == 5 and s.isdigit():
            return f"{int(s[:3]) + 1911}/{s[3:]}"
        if len(s) == 6 and s.isdigit():
            return f"{s[:4]}/{s[4:]}"
        return s

    def _fetch(url):
        r = session.get(url, timeout=20)
        r.raise_for_status()
        out = {}
        latest_ym = ""
        for row in r.json():
            code = str(row.get("公司代號", "")).strip()
            if not code:
                continue
            ym = _roc_ym_to_ad(row.get("資料年月", ""))
            if ym > latest_ym:
                latest_ym = ym
            out[code] = {
                "rev_ym": ym,
                "rev_mom": _parse_float(row.get("營業收入-上月比較增減(%)")),
                "rev_yoy_m": _parse_float(row.get("營業收入-去年同月增減(%)")),
                "rev_cum_yoy": _parse_float(row.get("累計營業收入-前期比較增減(%)")),
            }
        return out, latest_ym

    mrev = {}
    latest_ym = ""
    with ThreadPoolExecutor(max_workers=2) as ex:
        f1 = ex.submit(_fetch, "https://openapi.twse.com.tw/v1/opendata/t187ap05_L")
        f2 = ex.submit(_fetch, "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O")
        for fut in (f1, f2):
            try:
                d, ym = fut.result()
                mrev.update(d)
                if ym > latest_ym:
                    latest_ym = ym
            except Exception:
                pass
    return mrev, latest_ym


def run_full_analysis() -> dict:
    """Execute all live queries concurrently and return the complete structured report."""
    t0 = time.time()
    session = _create_session()
    errors = []

    yahoo_specs = [
        (1, "美國費半月KD是否還是金叉還是死叉", "美國費半指數", "^SOX"),
        (2, "美國納斯達克月KD是否還是金叉還是死叉", "美國納斯達克", "^IXIC"),
        (3, "美國SP500月KD是否還是金叉還是死叉", "美國 S&P 500", "^GSPC"),
        (4, "美國道瓊月KD是否還是金叉還是死叉", "美國道瓊指數", "^DJI"),
        (5, "韓國指數月KD是否還是金叉還是死叉", "韓國 KOSPI", "^KS11"),
        (6, "台股大盤月KD是否還是金叉還是死叉", "台股加權指數", "^TWII"),
    ]

    bars_map = {}
    otc_bars = None
    breadth_res = None
    concepts_res = None
    sectors_res = None
    bc_res = None
    fin_res = None
    mrev_res = ({}, "")

    with ThreadPoolExecutor(max_workers=17) as ex:
        fut_map = {}
        for spec in yahoo_specs:
            fut_map[ex.submit(fetch_yahoo_monthly, session, spec[3])] = ("yahoo", spec)
        fut_map[ex.submit(fetch_otc_monthly, session)] = ("otc", None)
        fut_map[ex.submit(fetch_market_breadth, session)] = ("breadth", None)
        fut_map[ex.submit(fetch_us_tw_concepts, session)] = ("concepts", None)
        fut_map[ex.submit(fetch_sectors_and_leaders, session)] = ("sectors", None)
        fut_map[ex.submit(fetch_business_cycle, _create_session())] = ("business_cycle", None)
        fut_map[ex.submit(fetch_financials_valuation, session, None, fetch_yahoo_monthly, calc_bollinger)] = ("financials", None)
        fut_map[ex.submit(fetch_tw_monthly_revenue_map, session)] = ("mrev", None)

        for fut in as_completed(fut_map):
            kind, meta = fut_map[fut]
            try:
                res = fut.result()
                if kind == "yahoo":
                    bars_map[meta[3]] = res
                elif kind == "otc":
                    otc_bars = res
                elif kind == "breadth":
                    breadth_res = res
                elif kind == "concepts":
                    concepts_res = res
                elif kind == "sectors":
                    sectors_res = res
                elif kind == "business_cycle":
                    bc_res = res
                elif kind == "financials":
                    fin_res = res
                elif kind == "mrev":
                    mrev_res = res
            except Exception as e:
                label = meta[2] if kind == "yahoo" else kind
                errors.append(f"{label}: {e}")

    # Attach official TWSE/TPEx monthly revenue (MoM, YoY, Cumulative YoY) to all Taiwan stocks
    mrev_map, mrev_ym = mrev_res
    def _attach_mrev(item_dict, code_key):
        code = str(item_dict.get(code_key, "")).strip()
        mv = mrev_map.get(code, {})
        item_dict["rev_ym"] = mv.get("rev_ym") or mrev_ym
        item_dict["rev_mom"] = mv.get("rev_mom")
        item_dict["rev_yoy_m"] = mv.get("rev_yoy_m")
        item_dict["rev_cum_yoy"] = mv.get("rev_cum_yoy")

    if sectors_res:
        sectors_res["rev_ym"] = mrev_ym
        for grp in sectors_res.get("concept_groups", []):
            for ld in grp.get("leaders", []):
                _attach_mrev(ld, "code")
        for key in ("top_breakout_1m", "top_breakout_1w"):
            for st in sectors_res.get(key, []):
                _attach_mrev(st, "code")

    if concepts_res:
        concepts_res["rev_ym"] = mrev_ym
        for th in concepts_res.get("themes", []):
            for st in th.get("tw_stocks", []):
                _attach_mrev(st, "symbol")
        for key in ("tw_strongest_1m", "tw_weakest_1m"):
            for st in concepts_res.get(key, []):
                _attach_mrev(st, "symbol")

    if not breadth_res:
        raise RuntimeError(f"市場廣度資料抓取失敗: {'; '.join(errors)}")
    twse_b, tpex_b, twse_day_prices, twse_day_date, tv_twse_prices = breadth_res

    # Fetch Margin Maintenance Ratio using official TWSE MI_MARGN + MI_INDEX + fallback prices
    margin = fetch_margin_maintenance(session, twse_day_prices, tv_twse_prices)

    # Build 7 KD analyses in exact order 1..7
    kd_list = []
    for no, question, name, sym in yahoo_specs:
        if sym not in bars_map:
            raise RuntimeError(f"缺少 {name} ({sym}) 資料: {'; '.join(errors)}")
        kd_list.append(
            analyze_kd_item(no, question, name, sym, bars_map[sym], f"Yahoo Finance ({sym})")
        )

    if not otc_bars:
        raise RuntimeError(f"缺少台股OTC指數資料: {'; '.join(errors)}")
    kd_list.append(
        analyze_kd_item(
            7,
            "台股otc指數月KD是否還是金叉還是死叉",
            "台股 OTC (櫃買)",
            "TPEx",
            otc_bars,
            "FinMind + TPEx 櫃買中心官方",
        )
    )

    # Monthly Bollinger Bands for TWII (items 11-12)
    bb = analyze_bollinger_twii(bars_map["^TWII"])

    # Overall bull/bear score and narrative
    overall = compute_overall_analysis(kd_list, twse_b, tpex_b, margin, bb)

    # Append H2-2026 US-TW fundamental concepts rotation insight
    if concepts_res:
        bt = concepts_res["best_theme"]
        wt = concepts_res["worst_theme"]
        top_tw = concepts_res["tw_strongest_1m"][:3]
        top_str = "、".join(
            f"{s['name']}({s['symbol']} 近1月{s['chg_1m']:+.1f}%)"
            for s in top_tw
            if s.get("chg_1m") is not None
        )
        c_tone = "bull" if (bt.get("tw_1m") or 0) > 0 else "neutral"
        overall["insights"].append({
            "tag": "美股新概念×台鏈輪動",
            "tone": c_tone,
            "text": (
                f"近半年 6 大有基本面美股新概念中，近 1 月台鏈最抗跌為「{bt['title']}」（台均 {bt['tw_1m']:+.1f}%／美均 {bt['us_1m']:+.1f}%），"
                f"修正最深為「{wt['title']}」（台均 {wt['tw_1m']:+.1f}%）；"
                f"近 1 月相對強勢台股：{top_str}。"
            ),
        })

    if bc_res:
        overall["insights"].append({
            "tag": "景氣燈號與高低檔反轉",
            "tone": bc_res["reversal_signal"],
            "text": (
                f"國發會最新 ({bc_res['latest_ym']}) 景氣對策信號 {bc_res['score']} 分【{bc_res['light_name']}】"
                f"（連 {bc_res['streak_months']} 個月{bc_res['light_name']}，較上月 {bc_res['mom_diff']:+d} 分）"
                f"→ 判定：{bc_res['reversal_verdict']}。"
            ),
        })

    if sectors_res and sectors_res.get("sectors_rank"):
        sr = sectors_res["sectors_rank"]
        top3 = "、".join(f"{x['industry']}({x['w_1m']:+.1f}%)" for x in sr[:3] if x["w_1m"] is not None)
        bot2 = "、".join(f"{x['industry']}({x['w_1m']:+.1f}%)" for x in sr[-2:] if x["w_1m"] is not None)
        overall["insights"].append({
            "tag": "台股類股排行與主流概念",
            "tone": "bull" if (sr[0].get("w_1m") or 0) > 0 else "neutral",
            "text": (
                f"全市場 {sectors_res['sector_count']} 大官方類股近 1 月（市值加權）最強前 3 名：{top3}；"
                f"修正最深：{bot2}。可於下方「類股排行→新概念細分→龍頭股」檢視完整資金輪動與強勢龍頭。"
            ),
        })

    # Build unified 12-item table exactly mirroring user's Excel sheet
    items_12 = []
    for kd in kd_list:
        items_12.append({
            "no": kd["no"],
            "question": kd["question"],
            "answer": f"{kd['verdict']}（{kd['state']}）",
            "signal": kd["signal"],
            "key_metric": f"K={kd['K']:.2f} / D={kd['D']:.2f}（收 {kd['close']:,.2f}）",
            "detail": kd["detail"],
            "data_date": kd["last_date"],
            "source": kd["source"],
        })

    items_12.append({
        "no": 8,
        "question": "台股上市股票跌破季線數比例",
        "answer": f"{twse_b['below_pct']:.2f}%（{twse_b['state']}）",
        "signal": twse_b["signal"],
        "key_metric": f"{twse_b['below_count']} / {twse_b['total']} 檔低於 60MA（站上 {twse_b['above_pct']:.2f}%）",
        "detail": (
            f"上市普通股共統計 {twse_b['total']} 檔，{twse_b['below_count']} 檔低於季線(60MA)"
            + (f"；低於月線(20MA) {twse_b['below_ma20_pct']:.1f}%" if twse_b["below_ma20_pct"] is not None else "")
            + (f"、低於年線(200MA) {twse_b['below_ma200_pct']:.1f}%" if twse_b["below_ma200_pct"] is not None else "")
        ),
        "data_date": datetime.date.today().isoformat(),
        "source": twse_b["source"],
    })

    items_12.append({
        "no": 9,
        "question": "台股OTC股票跌破季線數比例",
        "answer": f"{tpex_b['below_pct']:.2f}%（{tpex_b['state']}）",
        "signal": tpex_b["signal"],
        "key_metric": f"{tpex_b['below_count']} / {tpex_b['total']} 檔低於 60MA（站上 {tpex_b['above_pct']:.2f}%）",
        "detail": (
            f"上櫃普通股共統計 {tpex_b['total']} 檔，{tpex_b['below_count']} 檔低於季線(60MA)"
            + (f"；低於月線(20MA) {tpex_b['below_ma20_pct']:.1f}%" if tpex_b["below_ma20_pct"] is not None else "")
            + (f"、低於年線(200MA) {tpex_b['below_ma200_pct']:.1f}%" if tpex_b["below_ma200_pct"] is not None else "")
        ),
        "data_date": datetime.date.today().isoformat(),
        "source": tpex_b["source"],
    })

    items_12.append({
        "no": 10,
        "question": "台股大盤融資維持率",
        "answer": f"{margin['ratio']:.2f}%（{margin['state']}）",
        "signal": margin["signal"],
        "key_metric": f"融資市值 {margin['total_mv_yi']:,.1f} 億 ÷ 餘額 {margin['total_loan_yi']:,.1f} 億（日增減 {margin['loan_change_yi']:+.2f} 億）",
        "detail": margin["note"],
        "data_date": margin["date"],
        "source": margin["source"],
    })

    items_12.append({
        "no": 11,
        "question": "台股指數位置是否在月K布林道中軌上還是下",
        "answer": bb["mid_verdict"],
        "signal": bb["mid_signal"],
        "key_metric": f"指數 {bb['close']:,.2f} vs 月中軌(20MA) {bb['mid']:,.2f}（{bb['dist_mid_pct']:+.2f}%）",
        "detail": bb["mid_detail"],
        "data_date": bb["last_date"],
        "source": bb["source"],
    })

    items_12.append({
        "no": 12,
        "question": "台股指數位置是否在觸及月K布林道上軌還是下軌上",
        "answer": bb["band_verdict"],
        "signal": bb["band_signal"],
        "key_metric": f"上軌 {bb['upper']:,.2f} / 中軌 {bb['mid']:,.2f} / 下軌 {bb['lower']:,.2f}（%B={bb['pct_b']:.1f}%）",
        "detail": bb["band_detail"],
        "data_date": bb["last_date"],
        "source": bb["source"],
    })

    elapsed = round(time.time() - t0, 2)
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    return {
        "generated_at": now_str,
        "elapsed_sec": elapsed,
        "overall": overall,
        "items_12": items_12,
        "kd_indices": kd_list,
        "breadth": {"twse": twse_b, "tpex": tpex_b},
        "margin": margin,
        "bollinger": bb,
        "business_cycle": bc_res,
        "concepts": concepts_res,
        "sectors_analysis": sectors_res,
        "financials_val": fin_res,
        "warnings": errors,
    }


def export_csv_bytes(report: dict) -> bytes:
    """Export 12-item table + overall summary as UTF-8-SIG CSV (opens cleanly in Taiwan Excel)."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["台股多空自動分析報告", f"查詢時間：{report['generated_at']}", "", "", "", ""])
    ov = report["overall"]
    writer.writerow([
        "綜合多空評分",
        f"{ov['total_score']} / 100",
        "多空研判",
        ov["regime"],
        "操作建議",
        ov["action_title"],
    ])
    writer.writerow([])
    writer.writerow(["編號", "分析項目", "今日結論", "關鍵數值", "詳細解讀", "資料日期"])
    for item in report["items_12"]:
        writer.writerow([
            item["no"],
            item["question"],
            item["answer"],
            item["key_metric"],
            item["detail"],
            item["data_date"],
        ])
    writer.writerow([])
    writer.writerow(["綜合多空分析重點"])
    for ins in ov["insights"]:
        writer.writerow([ins["tag"], ins["text"]])
    for alert in ov.get("special_alerts", []):
        writer.writerow(["特別提示", alert])

    bc = report.get("business_cycle")
    if bc:
        writer.writerow([])
        writer.writerow(["=== 台灣景氣對策信號（景氣燈號）與高低檔反轉分析 ==="])
        writer.writerow([
            "最新月份", bc["latest_ym"], "綜合判斷分數", f"{bc['score']} 分",
            "燈號", f"{bc['light_name']}（連 {bc['streak_months']} 個月）",
        ])
        writer.writerow([
            "高低檔反轉判定", bc["reversal_verdict"],
            "較上月增減", f"{bc['mom_diff']:+d} 分",
            "3月均線 / 6月均線", f"{bc['ma3']} / {bc['ma6']}",
        ])
        writer.writerow(["反轉詳細解讀", bc["reversal_detail"]])

    concepts = report.get("concepts")
    if concepts and concepts.get("themes"):
        writer.writerow([])
        writer.writerow(["=== 近半年美股有基本面新概念股 × 台灣關聯供應鏈近期漲跌幅與基本面 ==="])
        writer.writerow([
            "概念主題", "市場", "代號", "名稱", "供應鏈定位",
            "收盤價", "1日%", "近1週%", "近1月%", "近3月%", "近6月%",
            "季線位置", "月營收期別", "單月月增(MoM%)", "單月年增(YoY%)", "月累計年增(%)", "季報營收YoY(TTM)", "毛利率%", "近四季EPS", "本益比P/E", "近四季ROE%", "最新一季ROE%", "殖利率%",
        ])
        for th in concepts["themes"]:
            for mkt_lbl, key in [("美股概念", "us_stocks"), ("台股關聯", "tw_stocks")]:
                for s in th[key]:
                    ma60_txt = "站上季線" if s["above_ma60"] is True else ("跌破季線" if s["above_ma60"] is False else "-")
                    writer.writerow([
                        th["title"],
                        mkt_lbl,
                        s["symbol"],
                        s["name"],
                        s["role"],
                        s["close"] if s["close"] is not None else "",
                        f"{s['chg_1d']:+.2f}%" if s["chg_1d"] is not None else "",
                        f"{s['chg_1w']:+.2f}%" if s["chg_1w"] is not None else "",
                        f"{s['chg_1m']:+.2f}%" if s["chg_1m"] is not None else "",
                        f"{s['chg_3m']:+.2f}%" if s["chg_3m"] is not None else "",
                        f"{s['chg_6m']:+.2f}%" if s["chg_6m"] is not None else "",
                        ma60_txt,
                        s.get("rev_ym", "") if key == "tw_stocks" else "",
                        f"{s['rev_mom']:+.1f}%" if s.get("rev_mom") is not None else "",
                        f"{s['rev_yoy_m']:+.1f}%" if s.get("rev_yoy_m") is not None else "",
                        f"{s['rev_cum_yoy']:+.1f}%" if s.get("rev_cum_yoy") is not None else "",
                        f"{s['rev_yoy_ttm']:+.1f}%" if s["rev_yoy_ttm"] is not None else "",
                        f"{s['gross_margin']:.1f}%" if s["gross_margin"] is not None else "",
                        s["eps_ttm"] if s["eps_ttm"] is not None else "",
                        s["pe_ttm"] if s["pe_ttm"] is not None else "",
                        f"{s['roe_ttm']:.1f}%" if s.get("roe_ttm") is not None else "",
                        f"{s['roe_q']:.1f}%" if s.get("roe_q") is not None else "",
                        f"{s['div_yield']:.2f}%" if s.get("div_yield") is not None else "",
                    ])

    sec = report.get("sectors_analysis")
    if sec and sec.get("sectors_rank"):
        writer.writerow([])
        writer.writerow(["=== 台股 30 大官方類股漲跌幅排行 ==="])
        writer.writerow(["排名", "官方類股", "檔數", "1日%(市值加權)", "近1週%(市值加權)", "近1月%(市值加權)", "近3月%(市值加權)", "近1月均幅%", "站上季線%", "類股強勢代表"])
        for s in sec["sectors_rank"]:
            movers = " / ".join(f"{m['name']}({m['code']} {m['chg_1m']:+.1f}%)" for m in s["top_movers"] if m.get("chg_1m") is not None)
            writer.writerow([
                s["rank"], s["industry"], s["count"],
                f"{s['w_1d']:+.2f}%" if s["w_1d"] is not None else "",
                f"{s['w_1w']:+.2f}%" if s["w_1w"] is not None else "",
                f"{s['w_1m']:+.2f}%" if s["w_1m"] is not None else "",
                f"{s['w_3m']:+.2f}%" if s["w_3m"] is not None else "",
                f"{s['avg_1m']:+.2f}%" if s["avg_1m"] is not None else "",
                f"{s['above60_pct']:.1f}%",
                movers,
            ])

        writer.writerow([])
        writer.writerow(["=== 細分 7 大最新概念股與龍頭清單 ==="])
        writer.writerow(["新概念主題", "所屬類股", "角色定位", "代號", "名稱", "市值(億)", "收盤價", "近1週%", "近1月%", "近3月%", "季線", "月營收期別", "月增(MoM%)", "單月年增(YoY%)", "月累計年增(%)", "EPS", "P/E", "近四季ROE%", "最新一季ROE%", "殖利率%"])
        for grp in sec.get("concept_groups", []):
            for ld in grp.get("leaders", []):
                ma_t = "站上" if ld["above_ma60"] is True else ("跌破" if ld["above_ma60"] is False else "-")
                writer.writerow([
                    grp["title"], grp["sectors"], ld["badge"], ld["code"], ld["name"],
                    ld["mc_yi"] if ld["mc_yi"] is not None else "",
                    ld["close"] if ld["close"] is not None else "",
                    f"{ld['chg_1w']:+.1f}%" if ld["chg_1w"] is not None else "",
                    f"{ld['chg_1m']:+.1f}%" if ld["chg_1m"] is not None else "",
                    f"{ld['chg_3m']:+.1f}%" if ld["chg_3m"] is not None else "",
                    ma_t,
                    ld.get("rev_ym", ""),
                    f"{ld['rev_mom']:+.1f}%" if ld.get("rev_mom") is not None else "",
                    f"{ld['rev_yoy_m']:+.1f}%" if ld.get("rev_yoy_m") is not None else "",
                    f"{ld['rev_cum_yoy']:+.1f}%" if ld.get("rev_cum_yoy") is not None else "",
                    ld["eps"] if ld["eps"] is not None else "",
                    ld["pe"] if ld["pe"] is not None else "",
                    f"{ld['roe']:.1f}%" if ld.get("roe") is not None else "",
                    f"{ld['roe_q']:.1f}%" if ld.get("roe_q") is not None else "",
                    f"{ld['div_yield']:.2f}%" if ld.get("div_yield") is not None else "",
                ])

    fin = report.get("financials_val")
    if fin and fin.get("stocks"):
        writer.writerow([])
        writer.writerow(["=== 第三頁：金融股（富邦金／國泰金／中信金）殖利率法 ＆ 股價淨值比(PBR) ＆ 月K布林下緣估價 ==="])
        writer.writerow([
            "代號", "名稱", "最新現價", "最新現金股利", "5年均現金股利", "目前殖利率(最新)",
            "殖利率法-便宜(6%)", "殖利率法-合理(5%)", "殖利率法-昂貴(4%)", "殖利率法位階",
            "普通股淨值(BVPS)", "目前PBR", "5年PBR便宜/合理/昂貴倍數",
            "PBR法-便宜價", "PBR法-合理價", "PBR法-昂貴價", "PBR法位階",
            "月布林下緣(最佳買進價)", "接近下緣區(+5%)", "月中軌(20MA)", "月上軌", "距下緣%", "月布林%B", "月K布林買點判定",
            "雙法綜合建議",
        ])
        for st in fin["stocks"]:
            yv = st["yield_valuation"]["latest_cash"]
            pv = st["pbr_valuation"]
            mbb = st.get("monthly_bollinger") or {}
            writer.writerow([
                st["code"], st["name"], st["price"],
                st["dividends"]["latest_cash"], st["dividends"]["avg5_cash"],
                f"{st['dividends']['dy_latest']:.2f}%",
                yv["cheap"], yv["fair"], yv["expensive"], yv["zone"]["label"],
                st["bvps"], f"{st['live_pbr']:.2f}x",
                f"{pv['cheap_x']}x / {pv['fair_x']}x / {pv['expensive_x']}x",
                pv["cheap"], pv["fair"], pv["expensive"], pv["zone"]["label"],
                mbb.get("lower", ""),
                f"{mbb['lower']}~{mbb['near_lower_hi']}" if mbb.get("lower") else "",
                mbb.get("mid", ""), mbb.get("upper", ""),
                f"{mbb['dist_lower_pct']:+.1f}%" if mbb.get("dist_lower_pct") is not None else "",
                f"{mbb['pct_b']:.1f}%" if mbb.get("pct_b") is not None else "",
                mbb.get("verdict", ""),
                st["combined"],
            ])
    return buf.getvalue().encode("utf-8-sig")


if __name__ == "__main__":
    import json
    rep = run_full_analysis()
    print(f"Done in {rep['elapsed_sec']}s | Score={rep['overall']['total_score']} ({rep['overall']['regime']})")
    for it in rep["items_12"]:
        print(f"  {it['no']:2d}. {it['question']} => {it['answer']} | {it['key_metric']}")
