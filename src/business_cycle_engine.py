# -*- coding: utf-8 -*-
"""
台灣國發會 (NDC) 景氣對策信號（景氣燈號）即時查詢與高低檔反轉分析模組
資料來源：國家發展委員會 景氣指標查詢系統 (https://index.ndc.gov.tw)
"""

import re

NDC_PAGE_URL = "https://index.ndc.gov.tw/n/zh_tw/data/eco/indicators"
NDC_LIGHT_URL = "https://index.ndc.gov.tw/n/json/lightscore"
NDC_IND_URL = "https://index.ndc.gov.tw/n/json/data/eco/indicators"


def score_to_light(score: float):
    """Map NDC business cycle score (9-45) to official 5-color signal."""
    if score >= 38:
        return {"name": "紅燈", "desc": "景氣過熱", "code": "red", "color": "#ef4444"}
    if score >= 32:
        return {"name": "黃紅燈", "desc": "景氣轉向偏熱", "code": "yellow_red", "color": "#f97316"}
    if score >= 23:
        return {"name": "綠燈", "desc": "景氣穩定", "code": "green", "color": "#22c55e"}
    if score >= 17:
        return {"name": "黃藍燈", "desc": "景氣趨弱", "code": "yellow_blue", "color": "#eab308"}
    return {"name": "藍燈", "desc": "景氣低迷", "code": "blue", "color": "#3b82f6"}


def _sub_score_to_light(n: int):
    mapping = {
        5: ("紅燈", "red", "#ef4444"),
        4: ("黃紅燈", "yellow_red", "#f97316"),
        3: ("綠燈", "green", "#22c55e"),
        2: ("黃藍燈", "yellow_blue", "#eab308"),
        1: ("藍燈", "blue", "#3b82f6"),
    }
    return mapping.get(n, ("—", "neutral", "#94a3b8"))


def _fmt_ym(x: str) -> str:
    s = str(x).strip()
    if len(s) == 6 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}"
    return s


def fetch_business_cycle(session) -> dict:
    """Fetch official NDC business cycle scores, leading index, and 9 sub-indicators."""
    r_page = session.get(NDC_PAGE_URL, timeout=20)
    r_page.raise_for_status()
    m = re.search(r'csrf-token"\s+content="([^"]+)"', r_page.text)
    if not m:
        raise RuntimeError("無法取得國發會景氣系統 CSRF Token")
    token = m.group(1)

    hdrs = {
        "X-CSRF-TOKEN": token,
        "X-Requested-With": "XMLHttpRequest",
        "Referer": NDC_PAGE_URL,
    }

    r_ls = session.post(NDC_LIGHT_URL, headers=hdrs, data={}, timeout=20)
    r_ls.raise_for_status()
    ls = r_ls.json()

    r_ind = session.post(NDC_IND_URL, headers=hdrs, data={}, timeout=25)
    r_ind.raise_for_status()
    ind = r_ind.json()

    # 1. Extract complete historical monthly scores (line id "12": 景氣對策信號(分))
    score_series = []
    line_dict = ind.get("line", {})
    raw_scores = line_dict.get("12", {}).get("data", []) if isinstance(line_dict, dict) else []
    for pt in raw_scores:
        if pt.get("y") is not None:
            ym = _fmt_ym(pt["x"])
            val = int(round(float(pt["y"])))
            lt = score_to_light(val)
            score_series.append({
                "ym": ym,
                "score": val,
                "light": lt["name"],
                "code": lt["code"],
                "color": lt["color"],
            })

    # Merge any fresher points from lightscore API if present
    existing_ym = {p["ym"]: i for i, p in enumerate(score_series)}
    for pt in ls.get("line", []):
        if pt.get("y") is not None:
            ym = _fmt_ym(pt["x"])
            val = int(round(float(pt["y"])))
            lt = score_to_light(val)
            rec = {"ym": ym, "score": val, "light": lt["name"], "code": lt["code"], "color": lt["color"]}
            if ym in existing_ym:
                score_series[existing_ym[ym]] = rec
            else:
                score_series.append(rec)
    score_series.sort(key=lambda p: p["ym"])

    if len(score_series) < 6:
        raise RuntimeError("景氣對策信號歷史資料不足")

    # 2. Extract Leading Indicator (不含趨勢指數, line id "34")
    lead_series = []
    raw_lead = line_dict.get("34", {}).get("data", []) if isinstance(line_dict, dict) else []
    for pt in raw_lead:
        if pt.get("y") is not None:
            lead_series.append({"ym": _fmt_ym(pt["x"]), "val": round(float(pt["y"]), 2)})
    lead_series.sort(key=lambda p: p["ym"])

    lead_latest = lead_series[-1] if lead_series else None
    lead_prev = lead_series[-2] if len(lead_series) >= 2 else None
    lead_3m = lead_series[-4] if len(lead_series) >= 4 else None
    lead_mom = round(lead_latest["val"] - lead_prev["val"], 2) if (lead_latest and lead_prev) else None
    lead_3m_diff = round(lead_latest["val"] - lead_3m["val"], 2) if (lead_latest and lead_3m) else None

    # Count consecutive up/down months in leading indicator
    lead_streak = 0
    lead_dir = "flat"
    if len(lead_series) >= 2:
        for i in range(len(lead_series) - 1, 0, -1):
            diff = lead_series[i]["val"] - lead_series[i - 1]["val"]
            if i == len(lead_series) - 1:
                if diff > 0:
                    lead_dir = "up"
                    lead_streak = 1
                elif diff < 0:
                    lead_dir = "down"
                    lead_streak = 1
                else:
                    break
            else:
                if (lead_dir == "up" and diff > 0) or (lead_dir == "down" and diff < 0):
                    lead_streak += 1
                else:
                    break

    # 3. Extract 9 constituent sub-indicators from lightscore["right"]
    sub_items = []
    right_dict = ls.get("right", {})
    if isinstance(right_dict, dict):
        ordered = sorted(right_dict.values(), key=lambda x: x.get("sort", 99))
        for item in ordered:
            ds = item.get("d", [])
            if not ds:
                continue
            cur_d = ds[-1]
            prev_d = ds[-2] if len(ds) >= 2 else None
            n_cur = int(cur_d["n"]) if cur_d.get("n") is not None else 0
            n_prev = int(prev_d["n"]) if (prev_d and prev_d.get("n") is not None) else n_cur
            lt_name, lt_code, lt_col = _sub_score_to_light(n_cur)
            sub_items.append({
                "name": item.get("lang", ""),
                "ym": _fmt_ym(cur_d.get("m", "")),
                "score": n_cur,
                "prev_score": n_prev,
                "diff": n_cur - n_prev,
                "light": lt_name,
                "code": lt_code,
                "color": lt_col,
            })

    # 4. High/Low Reversal Analysis
    cur = score_series[-1]
    prev = score_series[-2]
    cur_score = cur["score"]
    prev_score = prev["score"]
    mom_diff = cur_score - prev_score
    cur_light = score_to_light(cur_score)

    ma3 = round(sum(p["score"] for p in score_series[-3:]) / 3.0, 2)
    ma6 = round(sum(p["score"] for p in score_series[-6:]) / 6.0, 2)
    recent_12 = score_series[-12:]
    peak_12 = max(p["score"] for p in recent_12)
    trough_12 = min(p["score"] for p in recent_12)
    had_red_3m = any(p["score"] >= 38 for p in score_series[-4:-1])
    had_blue_3m = any(p["score"] <= 16 for p in score_series[-4:-1])

    # Consecutive months in current light color
    streak = 0
    for p in reversed(score_series):
        if p["code"] == cur_light["code"]:
            streak += 1
        else:
            break

    # Determine Reversal Status & Actionable Interpretation
    lead_note = ""
    if lead_latest and lead_mom is not None:
        if lead_dir == "down":
            lead_note = f"領先指標(不含趨勢) {lead_latest['val']:.2f}，已連續 {lead_streak} 個月下滑（近3月 {lead_3m_diff:+.2f}）。"
        elif lead_dir == "up":
            lead_note = f"領先指標(不含趨勢) {lead_latest['val']:.2f}，已連續 {lead_streak} 個月回升（近3月 {lead_3m_diff:+.2f}）。"
        else:
            lead_note = f"領先指標(不含趨勢) {lead_latest['val']:.2f}（持平）。"

    if had_red_3m and cur_score < 38 and cur_score <= ma3:
        reversal_verdict = "已現高檔反轉（紅燈轉弱）"
        reversal_type = "high_reversal_confirmed"
        reversal_signal = "bear"
        reversal_detail = (
            f"分數自近月紅燈高點 ({peak_12}分) 跌落至 {cur_score} 分（{cur_light['name']}），且低於 3 月均線 ({ma3:.1f}分)。"
            f"符合景氣循環高檔見頂回落訊號，歷史上股市易同步進入波段修正。{lead_note}"
        )
    elif cur_score >= 38:
        if streak >= 6 or mom_diff < 0 or lead_dir == "down":
            reversal_verdict = "紅燈高檔鈍化・高檔反轉警戒"
            reversal_type = "high_reversal_watch"
            reversal_signal = "bear_warn"
            reversal_detail = (
                f"已連續 {streak} 個月亮「紅燈」（最新 {cur['ym']} 為 {cur_score} 分，較前月 {mom_diff:+d} 分，近12月高點 {peak_12} 分）。"
                f"台灣歷史上紅燈多維持 6～12 個月後反轉，目前屬景氣過熱末段，嚴防「紅燈轉黃紅燈」觸發高檔反轉，操作宜逢高減碼控風險。{lead_note}"
            )
        else:
            reversal_verdict = "紅燈初升擴張（留意過熱）"
            reversal_type = "high_expansion"
            reversal_signal = "bull_warn"
            reversal_detail = (
                f"最新 {cur['ym']} 為 {cur_score} 分（紅燈第 {streak} 個月），景氣強勁但已進入高檔區，須開始追蹤後續是否出現動能鈍化。{lead_note}"
            )
    elif had_blue_3m and cur_score >= 17 and cur_score >= ma3:
        reversal_verdict = "已現低檔反轉（藍燈翻揚）"
        reversal_type = "low_reversal_confirmed"
        reversal_signal = "bull"
        reversal_detail = (
            f"分數自藍燈低點 ({trough_12}分) 站回 {cur_score} 分（{cur_light['name']}），且高於 3 月均線 ({ma3:.1f}分)。"
            f"符合「藍燈轉黃藍燈」經典景氣落底反轉訊號，屬中長線偏多佈局窗口。{lead_note}"
        )
    elif cur_score <= 16:
        if mom_diff > 0 or (lead_dir == "up" and lead_streak >= 2):
            reversal_verdict = "藍燈築底・醞釀低檔反轉"
            reversal_type = "low_reversal_watch"
            reversal_signal = "bull_warn"
            reversal_detail = (
                f"目前處於第 {streak} 個月藍燈（{cur_score} 分，較前月 {mom_diff:+d} 分），但已見止跌或領先指標回升跡象，屬長線左側分批佈局區。{lead_note}"
            )
        else:
            reversal_verdict = "藍燈低迷築底（待反轉訊號）"
            reversal_type = "low_trough"
            reversal_signal = "neutral"
            reversal_detail = (
                f"已連續 {streak} 個月亮藍燈（{cur_score} 分），基本面仍處谷底清洗期，適合長線定期定額、靜待分數回升至 17 分以上確認低檔反轉。{lead_note}"
            )
    else:
        # Middle zones: 黃紅燈 (32-37), 綠燈 (23-31), 黃藍燈 (17-22)
        if cur_score < ma3 and ma3 < ma6:
            reversal_verdict = f"{cur_light['name']}・高檔降溫下行中"
            reversal_type = "cooling"
            reversal_signal = "bear_warn"
            reversal_detail = (
                f"最新 {cur['ym']} 為 {cur_score} 分（{cur_light['name']}），低於 3 月均線 ({ma3:.1f}) 與 6 月均線 ({ma6:.1f})，"
                f"景氣呈現高檔降溫趨勢。{lead_note}"
            )
        elif cur_score > ma3 and ma3 >= ma6:
            reversal_verdict = f"{cur_light['name']}・景氣穩步擴張"
            reversal_type = "expanding"
            reversal_signal = "bull"
            reversal_detail = (
                f"最新 {cur['ym']} 為 {cur_score} 分（{cur_light['name']}），站穩 3 月均線 ({ma3:.1f}) 與 6 月均線 ({ma6:.1f}) 之上，"
                f"未見高檔反轉跡象。{lead_note}"
            )
        else:
            reversal_verdict = f"{cur_light['name']}・中段區間整理"
            reversal_type = "sideways"
            reversal_signal = "neutral"
            reversal_detail = (
                f"最新 {cur['ym']} 為 {cur_score} 分（{cur_light['name']}，較前月 {mom_diff:+d} 分），3 月均線 {ma3:.1f} 分，尚未出現明確高低檔反轉。{lead_note}"
            )

    return {
        "latest_ym": cur["ym"],
        "score": cur_score,
        "prev_score": prev_score,
        "mom_diff": mom_diff,
        "light_name": cur_light["name"],
        "light_desc": cur_light["desc"],
        "light_code": cur_light["code"],
        "light_color": cur_light["color"],
        "streak_months": streak,
        "ma3": ma3,
        "ma6": ma6,
        "peak_12m": peak_12,
        "trough_12m": trough_12,
        "reversal_verdict": reversal_verdict,
        "reversal_type": reversal_type,
        "reversal_signal": reversal_signal,
        "reversal_detail": reversal_detail,
        "leading": {
            "latest_ym": lead_latest["ym"] if lead_latest else "",
            "val": lead_latest["val"] if lead_latest else None,
            "mom": lead_mom,
            "diff_3m": lead_3m_diff,
            "dir": lead_dir,
            "streak": lead_streak,
        },
        "sub_indicators": sub_items,
        "published_date": ind.get("latest_date", ""),
        "next_release": ls.get("next", ""),
        "history_60m": score_series[-60:],   # last 5 years for colored-dot chart
        "history_120m": score_series[-120:], # last 10 years for long-cycle view
        "source": f"國發會 景氣指標查詢系統 ({cur['ym']}，公告日 {ind.get('latest_date', '')})",
    }
