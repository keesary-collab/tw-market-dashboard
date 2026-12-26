# -*- coding: utf-8 -*-
"""
台股多空自動分析儀（免安裝可攜版主程式）
雙擊執行後自動啟動本機微型伺服器、即時查詢今日 12 項指標並自動開啟互動式分析儀表板。
"""

import argparse
import datetime
import json
import os
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, urlparse

from dashboard_html import build_html
from market_engine import export_csv_bytes, run_full_analysis


def get_app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.basename(here).lower() == "src":
        return os.path.dirname(here)
    return here


class ReportStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._report = None
        self._error = None
        self._loading = False
        self._done_event = threading.Event()

    def start_background_fetch(self):
        with self._lock:
            if self._loading:
                return
            self._loading = True
            self._done_event.clear()
        threading.Thread(target=self._fetch_worker, daemon=True).start()

    def _fetch_worker(self):
        try:
            rep = run_full_analysis()
            with self._lock:
                self._report = rep
                self._error = None
        except Exception as e:
            with self._lock:
                self._error = str(e)
        finally:
            with self._lock:
                self._loading = False
            self._done_event.set()

    def get_report(self, force_refresh: bool = False):
        if force_refresh:
            self.start_background_fetch()
            self._done_event.wait(timeout=60)
        else:
            with self._lock:
                need_wait = self._loading
                has_data = self._report is not None or self._error is not None
            if not has_data and not need_wait:
                self.start_background_fetch()
                need_wait = True
            if need_wait:
                self._done_event.wait(timeout=60)

        with self._lock:
            if self._error and not self._report:
                return None, self._error
            if self._error and force_refresh:
                return None, self._error
            return self._report, None


def make_handler(store: ReportStore, server_ref: dict):
    class AnalyzerHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            # Keep console clean for end users
            pass

        def _send_bytes(self, code: int, content_type: str, data: bytes, extra_headers=None):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            if extra_headers:
                for k, v in extra_headers.items():
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def _send_json(self, code: int, obj: dict):
            data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self._send_bytes(code, "application/json; charset=utf-8", data)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/" or path == "/index.html":
                html = build_html(initial_report=None, is_snapshot=False).encode("utf-8")
                self._send_bytes(200, "text/html; charset=utf-8", html)
                return

            if path == "/api/data":
                rep, err = store.get_report(force_refresh=False)
                if err:
                    self._send_json(500, {"error": err})
                else:
                    self._send_json(200, rep)
                return

            if path == "/api/refresh":
                rep, err = store.get_report(force_refresh=True)
                if err:
                    self._send_json(500, {"error": err})
                else:
                    self._send_json(200, rep)
                return

            if path == "/api/export/csv":
                rep, err = store.get_report(force_refresh=False)
                if err or not rep:
                    self._send_json(500, {"error": err or "尚無資料"})
                    return
                csv_bytes = export_csv_bytes(rep)
                ts = datetime.datetime.now().strftime("%Y%m%d_%H%M")
                fname = f"台股多空分析_{ts}.csv"
                self._send_bytes(
                    200,
                    "text/csv; charset=utf-8",
                    csv_bytes,
                    extra_headers={
                        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(fname)}"
                    },
                )
                return

            self._send_json(404, {"error": "Not found"})

        def do_POST(self):
            path = urlparse(self.path).path
            if path == "/api/save-snapshot":
                rep, err = store.get_report(force_refresh=False)
                if err or not rep:
                    self._send_json(500, {"error": err or "尚無資料"})
                    return
                ts = datetime.datetime.now().strftime("%Y%m%d_%H%M")
                filename = f"台股多空分析報告_{ts}.html"
                out_path = os.path.join(get_app_dir(), filename)
                html = build_html(initial_report=rep, is_snapshot=True)
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(html)
                print(f"[已儲存離線報告] {out_path}")
                self._send_json(200, {"ok": True, "filename": filename, "path": out_path})
                return

            if path == "/api/shutdown":
                self._send_json(200, {"ok": True})
                srv = server_ref.get("server")
                if srv:
                    threading.Thread(target=srv.shutdown, daemon=True).start()
                return

            self._send_json(404, {"error": "Not found"})

    return AnalyzerHandler


def print_console_summary(rep: dict):
    ov = rep["overall"]
    print("-" * 64)
    print(f" 查詢完成（耗時 {rep['elapsed_sec']} 秒）｜時間：{rep['generated_at']}")
    print(f" 綜合多空評分：{ov['total_score']} / 100  =>  【{ov['regime']}】")
    print(f" 操作建議：{ov['action_title']}")
    print("-" * 64)
    for it in rep["items_12"]:
        print(f" {it['no']:2d}. {it['question']}")
        print(f"     -> {it['answer']} | {it['key_metric']}")
    bc = rep.get("business_cycle")
    if bc:
        print("-" * 64)
        print(
            f" 🚦 台灣景氣燈號 ({bc['latest_ym']})：{bc['score']} 分【{bc['light_name']}・連{bc['streak_months']}月】"
            f" => {bc['reversal_verdict']}"
        )
    concepts = rep.get("concepts")
    if concepts and concepts.get("themes"):
        print("-" * 64)
        print(" 近半年美股有基本面新概念 × 台灣關聯股（近期漲跌幅均幅）：")
        for th in concepts["themes"]:
            u1w, u1m = th["us_avg"]["1w"], th["us_avg"]["1m"]
            t1w, t1m = th["tw_avg"]["1w"], th["tw_avg"]["1m"]
            u1w_s = f"{u1w:+.1f}%" if u1w is not None else "—"
            u1m_s = f"{u1m:+.1f}%" if u1m is not None else "—"
            t1w_s = f"{t1w:+.1f}%" if t1w is not None else "—"
            t1m_s = f"{t1m:+.1f}%" if t1m is not None else "—"
            print(f"  {th['icon']} {th['title']} [{th['linkage']}]")
            print(f"     美股均：1週 {u1w_s} / 1月 {u1m_s} ｜ 台鏈均：1週 {t1w_s} / 1月 {t1m_s}")
    sec = rep.get("sectors_analysis")
    if sec and sec.get("sectors_rank"):
        print("-" * 64)
        print(f" 台股 {sec['sector_count']} 大官方類股近 1 月排行 Top 5（市值加權）：")
        for s in sec["sectors_rank"][:5]:
            print(f"   #{s['rank']} {s['industry']:8s} | 1週 {s['w_1w']:+.2f}% / 1月 {s['w_1m']:+.2f}% / 3月 {s['w_3m']:+.2f}% | 站上季線 {s['above60_pct']:.1f}%")
    fin = rep.get("financials_val")
    if fin and fin.get("stocks"):
        print("-" * 64)
        print(" 💰 金融三雄估價（殖利率法 6%/5%/4% ｜ PBR法 ｜ 月K布林下緣最佳買價）：")
        for st in fin["stocks"]:
            yv = st["yield_valuation"]["latest_cash"]
            pv = st["pbr_valuation"]
            mbb = st.get("monthly_bollinger") or {}
            bb_str = f"月布林下緣 {mbb['lower']} (中軌 {mbb['mid']}, %B={mbb['pct_b']}%)" if mbb.get("lower") else "—"
            print(
                f"   {st['code']} {st['name']} 現價 {st['price']} | 殖利率: {yv['cheap']}/{yv['fair']}/{yv['expensive']}"
                f" | PBR({st['live_pbr']}x): {pv['cheap']}/{pv['fair']}/{pv['expensive']} | {bb_str}"
            )
    print("-" * 64)


def main():
    # Ensure UTF-8 console output on Windows
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    parser = argparse.ArgumentParser(description="台股多空自動分析儀（免安裝可攜版）")
    parser.add_argument("--no-browser", action="store_true", help="不自動開啟瀏覽器")
    parser.add_argument("--port", type=int, default=0, help="指定本機連接埠（預設自動分配）")
    parser.add_argument("--export-html", type=str, default="", help="直接產出離線 HTML 報告並結束")
    parser.add_argument("--export-csv", type=str, default="", help="直接產出 CSV 報表並結束")
    parser.add_argument("--smoke-test", action="store_true", help="執行完整抓取與驗證後自動結束")
    args = parser.parse_args()

    print("=" * 64)
    print("  📊 台股多空自動分析儀 v1.5（純文字腳本版）")
    print("  第1頁：多空＋景氣燈號｜第2頁：類股＋新概念｜第3頁：金融股三法估價")
    print("=" * 64)

    # CLI direct export / smoke test mode
    if args.export_html or args.export_csv or args.smoke_test:
        print("正在即時查詢今日市場數據…")
        rep = run_full_analysis()
        print_console_summary(rep)
        if args.export_html:
            with open(args.export_html, "w", encoding="utf-8") as f:
                f.write(build_html(initial_report=rep, is_snapshot=True))
            print(f"[已匯出 HTML] {args.export_html}")
        if args.export_csv:
            with open(args.export_csv, "wb") as f:
                f.write(export_csv_bytes(rep))
            print(f"[已匯出 CSV] {args.export_csv}")
        return

    store = ReportStore()
    # Kick off live fetch immediately while browser launches
    store.start_background_fetch()

    server_ref = {}
    handler_cls = make_handler(store, server_ref)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler_cls)
    httpd.daemon_threads = True
    server_ref["server"] = httpd
    port = httpd.server_address[1]
    url = f"http://127.0.0.1:{port}/"

    print(f"儀表板網址：{url}")
    print("正在開啟瀏覽器並同步抓取最新行情（約 2～4 秒）…")
    print("提示：可在網頁右上角按「關閉程式」，或直接關閉此視窗結束執行。")
    print()

    if not args.no_browser:
        threading.Timer(0.35, lambda: webbrowser.open(url)).start()

    # Print console summary once initial background fetch finishes
    def _log_initial_summary():
        rep, err = store.get_report(force_refresh=False)
        if rep:
            print_console_summary(rep)
        elif err:
            print(f"[警告] 初次查詢發生錯誤：{err}")

    threading.Thread(target=_log_initial_summary, daemon=True).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        print("程式已關閉，感謝使用！")


if __name__ == "__main__":
    main()
