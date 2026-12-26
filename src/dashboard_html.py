# -*- coding: utf-8 -*-
"""
自給自足互動式儀表板 HTML 產生器（免外連 CDN、支援即時模式與離線快照模式）
採用台股習慣配色：紅＝偏多／金叉、綠＝偏空／死叉、琥珀＝警戒／中性觀察
"""

import json

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant-TW" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="台股多空分析儀">
<meta name="theme-color" content="#0b1120">
<title>台股多空自動分析儀｜12項核心指標即時診斷</title>
<style>
:root {
  --bg: #0b1120;
  --bg-card: #111a2e;
  --bg-card-alt: #16223a;
  --border: #22304d;
  --text: #eef2ff;
  --text-muted: #94a3b8;
  --text-dim: #64748b;
  /* 台股慣例：紅多綠空 */
  --bull: #f43f5e;
  --bull-bg: rgba(244, 63, 94, 0.14);
  --bull-border: rgba(244, 63, 94, 0.42);
  --bear: #10b981;
  --bear-bg: rgba(16, 185, 129, 0.14);
  --bear-border: rgba(16, 185, 129, 0.42);
  --warn: #f59e0b;
  --warn-bg: rgba(245, 158, 11, 0.14);
  --warn-border: rgba(245, 158, 11, 0.42);
  --accent: #38bdf8;
  --accent-bg: rgba(56, 189, 248, 0.14);
  --shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
  --chart-grid: rgba(148, 163, 184, 0.14);
  --chart-k: #fb7185;
  --chart-d: #38bdf8;
}
[data-theme="light"] {
  --bg: #f1f5f9;
  --bg-card: #ffffff;
  --bg-card-alt: #f8fafc;
  --border: #dbe3ef;
  --text: #0f172a;
  --text-muted: #475569;
  --text-dim: #64748b;
  --bull: #dc2626;
  --bull-bg: rgba(220, 38, 38, 0.10);
  --bull-border: rgba(220, 38, 38, 0.35);
  --bear: #059669;
  --bear-bg: rgba(5, 150, 105, 0.10);
  --bear-border: rgba(5, 150, 105, 0.35);
  --warn: #d97706;
  --warn-bg: rgba(217, 119, 6, 0.11);
  --warn-border: rgba(217, 119, 6, 0.35);
  --accent: #0284c7;
  --accent-bg: rgba(2, 132, 199, 0.10);
  --shadow: 0 6px 20px rgba(15, 23, 42, 0.08);
  --chart-grid: rgba(100, 116, 139, 0.18);
  --chart-k: #dc2626;
  --chart-d: #0284c7;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: "Microsoft JhengHei", "PingFang TC", "Noto Sans TC", "Segoe UI", system-ui, sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.55;
  min-height: 100vh;
}
.container {
  max-width: 1360px;
  margin: 0 auto;
  padding: 20px 22px 48px;
}

/* Header */
.topbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 16px 22px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: var(--shadow);
  margin-bottom: 20px;
}
.brand h1 {
  font-size: 1.38rem;
  font-weight: 800;
  letter-spacing: 0.4px;
  display: flex;
  align-items: center;
  gap: 10px;
}
.brand .sub {
  font-size: 0.82rem;
  color: var(--text-muted);
  margin-top: 3px;
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
}
.legend-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 0.78rem;
  padding: 2px 10px;
  border-radius: 999px;
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
}
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.dot.bull { background: var(--bull); }
.dot.bear { background: var(--bear); }
.dot.warn { background: var(--warn); }

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.btn {
  appearance: none;
  border: 1px solid var(--border);
  background: var(--bg-card-alt);
  color: var(--text);
  font-family: inherit;
  font-size: 0.84rem;
  font-weight: 600;
  padding: 8px 13px;
  border-radius: 10px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  transition: all 0.16s ease;
}
.btn:hover { border-color: var(--accent); transform: translateY(-1px); }
.btn:disabled { opacity: 0.5; cursor: not-allowed; transform: none; }
.btn-primary {
  background: linear-gradient(135deg, #2563eb, #0284c7);
  border-color: transparent;
  color: #fff;
}
.btn-primary:hover { filter: brightness(1.1); border-color: transparent; }
.btn-danger { color: var(--bull); border-color: var(--bull-border); }
.btn-danger:hover { background: var(--bull-bg); }

/* Cards & Grid */
.card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 20px 22px;
  box-shadow: var(--shadow);
  margin-bottom: 20px;
}
.card-title {
  font-size: 1.08rem;
  font-weight: 800;
  margin-bottom: 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.card-title small {
  font-size: 0.8rem;
  font-weight: 500;
  color: var(--text-muted);
}

/* Hero Section */
.hero-grid {
  display: grid;
  grid-template-columns: 360px 1fr;
  gap: 22px;
  align-items: stretch;
}
@media (max-width: 980px) {
  .hero-grid { grid-template-columns: 1fr; }
}
.gauge-box {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 18px 18px 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
}
.regime-badge {
  font-size: 1.25rem;
  font-weight: 900;
  padding: 6px 18px;
  border-radius: 999px;
  margin-top: 6px;
  letter-spacing: 1px;
}
.regime-strong_bull, .regime-bull { color: var(--bull); background: var(--bull-bg); border: 1px solid var(--bull-border); }
.regime-neutral { color: var(--warn); background: var(--warn-bg); border: 1px solid var(--warn-border); }
.regime-bear, .regime-strong_bear { color: var(--bear); background: var(--bear-bg); border: 1px solid var(--bear-border); }

.pillars { width: 100%; margin-top: 14px; display: flex; flex-direction: column; gap: 8px; }
.pillar-row { font-size: 0.82rem; }
.pillar-head { display: flex; justify-content: space-between; margin-bottom: 3px; color: var(--text-muted); }
.pillar-head strong { color: var(--text); }
.pillar-track { height: 7px; border-radius: 999px; background: var(--border); overflow: hidden; }
.pillar-fill { height: 100%; border-radius: 999px; transition: width 0.6s ease; }

.diagnosis-box {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.action-banner {
  padding: 13px 16px;
  border-radius: 12px;
  border-left: 4px solid var(--accent);
  background: var(--bg-card-alt);
  font-size: 0.98rem;
  font-weight: 700;
}
.action-banner span {
  display: block;
  font-size: 0.78rem;
  color: var(--text-muted);
  font-weight: 600;
  margin-bottom: 2px;
}
.insight-list {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}
@media (max-width: 720px) {
  .insight-list { grid-template-columns: 1fr; }
}
.insight-item {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 12px 14px;
  font-size: 0.87rem;
}
.insight-tag {
  display: inline-block;
  font-size: 0.76rem;
  font-weight: 800;
  padding: 2px 9px;
  border-radius: 6px;
  margin-bottom: 6px;
}
.tone-bull { color: var(--bull); background: var(--bull-bg); }
.tone-bull_warn, .tone-neutral { color: var(--warn); background: var(--warn-bg); }
.tone-bear, .tone-bear_extreme { color: var(--bear); background: var(--bear-bg); }

.alert-banner {
  padding: 11px 14px;
  border-radius: 10px;
  background: var(--warn-bg);
  border: 1px solid var(--warn-border);
  color: var(--text);
  font-size: 0.86rem;
  line-height: 1.5;
}

/* Badges */
.pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 0.82rem;
  font-weight: 700;
  white-space: nowrap;
}
.sig-bull { color: var(--bull); background: var(--bull-bg); border: 1px solid var(--bull-border); }
.sig-bull_warn { color: var(--warn); background: var(--warn-bg); border: 1px solid var(--warn-border); }
.sig-neutral { color: var(--accent); background: var(--accent-bg); border: 1px solid rgba(56,189,248,0.35); }
.sig-bear_warn { color: var(--warn); background: var(--warn-bg); border: 1px solid var(--warn-border); }
.sig-bear { color: var(--bear); background: var(--bear-bg); border: 1px solid var(--bear-border); }

/* 12-Item Table */
.table-wrap { overflow-x: auto; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.88rem;
}
th, td {
  padding: 11px 12px;
  text-align: left;
  border-bottom: 1px solid var(--border);
  vertical-align: middle;
}
th {
  color: var(--text-muted);
  font-weight: 700;
  font-size: 0.8rem;
  background: var(--bg-card-alt);
  white-space: nowrap;
}
tbody tr:hover { background: rgba(56, 189, 248, 0.05); }
.col-no { width: 42px; text-align: center; font-weight: 800; color: var(--text-muted); }
.col-q { font-weight: 700; min-width: 220px; }
.col-metric { font-family: "Consolas", "SFMono-Regular", monospace; font-size: 0.84rem; white-space: nowrap; }
.col-detail { color: var(--text-muted); font-size: 0.82rem; min-width: 240px; }
.col-date { font-family: "Consolas", monospace; font-size: 0.78rem; color: var(--text-dim); white-space: nowrap; }

/* 7 KD Cards Grid */
.kd-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(295px, 1fr));
  gap: 14px;
}
.kd-card {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.kd-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
.kd-name { font-weight: 800; font-size: 0.98rem; }
.kd-sym { font-size: 0.75rem; color: var(--text-dim); font-family: monospace; }
.kd-nums {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  font-family: "Consolas", monospace;
  font-size: 0.84rem;
}
.kd-price { font-size: 1.05rem; font-weight: 800; color: var(--text); }
.kd-kv { display: flex; gap: 10px; }
.k-val { color: var(--chart-k); font-weight: 700; }
.d-val { color: var(--chart-d); font-weight: 700; }
.kd-svg-wrap { position: relative; width: 100%; height: 112px; }

/* Two-Column Deep Charts */
.two-col {
  display: grid;
  grid-template-columns: 1.15fr 0.85fr;
  gap: 20px;
}
@media (max-width: 1024px) {
  .two-col { grid-template-columns: 1fr; }
}
.bb-stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  margin-bottom: 14px;
}
@media (max-width: 640px) {
  .bb-stats { grid-template-columns: repeat(2, 1fr); }
}
.stat-tile {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px 12px;
}
.stat-tile .lbl { font-size: 0.75rem; color: var(--text-muted); }
.stat-tile .val { font-size: 1.05rem; font-weight: 800; font-family: "Consolas", monospace; margin-top: 2px; }
.stat-tile .sub { font-size: 0.74rem; color: var(--text-dim); }

/* Breadth & Margin */
.donuts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-bottom: 16px;
}
.donut-box {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px;
  text-align: center;
}
.donut-title { font-weight: 800; font-size: 0.92rem; margin-bottom: 6px; }
.donut-sub { font-size: 0.78rem; color: var(--text-muted); margin-top: 6px; }

.margin-box {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 16px;
}
.margin-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 10px; }
.margin-big { font-size: 1.75rem; font-weight: 900; font-family: "Consolas", monospace; }
.thermo-wrap { position: relative; padding: 20px 0 24px; }
.thermo-bar {
  height: 14px;
  border-radius: 999px;
  background: linear-gradient(90deg,
    #059669 0%,
    #10b981 18%,
    #f59e0b 38%,
    #38bdf8 58%,
    #f43f5e 82%,
    #dc2626 100%
  );
  position: relative;
}
.thermo-marker {
  position: absolute;
  top: -7px;
  width: 6px;
  height: 28px;
  background: #fff;
  border: 2px solid #0f172a;
  border-radius: 4px;
  transform: translateX(-50%);
  box-shadow: 0 2px 8px rgba(0,0,0,0.45);
}
.thermo-ticks {
  display: flex;
  justify-content: space-between;
  font-size: 0.72rem;
  color: var(--text-muted);
  margin-top: 8px;
  font-family: monospace;
}
.margin-meta {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-top: 10px;
  font-size: 0.8rem;
  color: var(--text-muted);
}
.margin-meta strong { display: block; color: var(--text); font-family: monospace; font-size: 0.92rem; }

/* Tooltip */
.chart-tip {
  position: fixed;
  pointer-events: none;
  z-index: 999;
  background: rgba(15, 23, 42, 0.95);
  color: #f8fafc;
  border: 1px solid #334155;
  border-radius: 8px;
  padding: 7px 10px;
  font-size: 0.78rem;
  font-family: "Consolas", "Microsoft JhengHei", monospace;
  box-shadow: 0 8px 24px rgba(0,0,0,0.4);
  display: none;
  white-space: pre-line;
}

/* Loading overlay & Toast */
.overlay {
  position: fixed;
  inset: 0;
  background: rgba(11, 17, 32, 0.86);
  backdrop-filter: blur(5px);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  gap: 14px;
  color: #f8fafc;
}
.overlay.hidden { display: none; }
.spinner {
  width: 48px; height: 48px;
  border: 4px solid rgba(56, 189, 248, 0.25);
  border-top-color: #38bdf8;
  border-radius: 50%;
  animation: spin 0.85s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

.toast {
  position: fixed;
  bottom: 24px;
  right: 24px;
  background: #0f172a;
  color: #f8fafc;
  border: 1px solid var(--accent);
  padding: 11px 16px;
  border-radius: 10px;
  font-size: 0.86rem;
  box-shadow: 0 10px 30px rgba(0,0,0,0.4);
  opacity: 0;
  transform: translateY(12px);
  transition: all 0.25s ease;
  z-index: 1100;
  pointer-events: none;
}
.toast.show { opacity: 1; transform: translateY(0); }

details.method-box {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 14px 18px;
  font-size: 0.84rem;
  color: var(--text-muted);
}
details.method-box summary {
  cursor: pointer;
  font-weight: 700;
  color: var(--text);
}
details.method-box ul { margin: 10px 0 0 18px; line-height: 1.75; }
.footer-note {
  text-align: center;
  margin-top: 18px;
  font-size: 0.78rem;
  color: var(--text-dim);
}

/* US-TW Concept Module */
.concept-summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}
.theme-mini {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 13px;
  padding: 13px 15px;
  cursor: pointer;
  transition: border-color 0.16s ease, transform 0.16s ease;
}
.theme-mini:hover {
  border-color: var(--accent);
  transform: translateY(-2px);
}
.theme-mini-cta {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 9px;
  border-radius: 999px;
  border: 1px solid rgba(56, 189, 248, 0.35);
  background: var(--accent-bg);
  color: var(--accent);
  font-weight: 700;
  transition: background 0.16s ease, color 0.16s ease;
}
.theme-mini:hover .theme-mini-cta,
.theme-mini.active .theme-mini-cta {
  background: var(--accent);
  color: #0b1120;
  border-color: var(--accent);
}
.theme-mini.active {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.35), var(--shadow);
  background: linear-gradient(180deg, rgba(56, 189, 248, 0.10), var(--bg-card-alt));
}
@keyframes flashHighlight {
  0% { box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.85); border-color: var(--accent); }
  100% { box-shadow: 0 0 0 0 rgba(56, 189, 248, 0); }
}
.flash-focus {
  animation: flashHighlight 1.2s ease-out;
}
.theme-mini-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 8px;
}
.theme-mini-title { font-weight: 800; font-size: 0.94rem; }
.theme-perf-grid {
  display: grid;
  grid-template-columns: 58px repeat(4, 1fr);
  gap: 4px;
  font-family: "Consolas", monospace;
  font-size: 0.78rem;
  align-items: center;
}
.theme-perf-hdr { color: var(--text-dim); font-size: 0.72rem; text-align: right; }
.theme-perf-val { text-align: right; font-weight: 700; }

.rank-pair {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-bottom: 16px;
}
@media (max-width: 860px) { .rank-pair { grid-template-columns: 1fr; } }
.rank-box {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 12px 14px;
}
.rank-box-title { font-weight: 800; font-size: 0.88rem; margin-bottom: 8px; }
.rank-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding: 5px 0;
  border-bottom: 1px dashed var(--border);
  font-size: 0.82rem;
}
.rank-row:last-child { border-bottom: none; }

.concept-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 14px;
}
.tab-pills { display: flex; flex-wrap: wrap; gap: 6px; }
.tab-pill {
  appearance: none;
  border: 1px solid var(--border);
  background: var(--bg-card-alt);
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.8rem;
  font-weight: 700;
  padding: 6px 11px;
  border-radius: 999px;
  cursor: pointer;
}
.tab-pill.active, .tab-pill:hover {
  color: var(--text);
  border-color: var(--accent);
  background: var(--accent-bg);
}
.sort-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 0.82rem; }
.sort-select {
  background: var(--bg-card-alt);
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 6px 10px;
  font-family: inherit;
  font-size: 0.82rem;
}
.theme-block {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 16px 18px;
  margin-bottom: 14px;
}
.theme-block-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.theme-block-title { font-size: 1.02rem; font-weight: 800; }
.theme-thesis { font-size: 0.83rem; color: var(--text-muted); margin-bottom: 12px; }
.sub-tbl-title {
  font-size: 0.84rem;
  font-weight: 800;
  margin: 10px 0 6px;
  color: var(--accent);
  display: flex;
  align-items: center;
  gap: 8px;
}
.num-cell { font-family: "Consolas", monospace; text-align: right; white-space: nowrap; font-size: 0.82rem; }
.chg-up { color: var(--bull); font-weight: 700; }
.chg-dn { color: var(--bear); font-weight: 700; }
.chg-flat { color: var(--text-muted); }
.ma-tag {
  font-size: 0.72rem;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 6px;
  white-space: nowrap;
}
.ma-above { color: var(--bull); background: var(--bull-bg); }
.ma-below { color: var(--bear); background: var(--bear-bg); }

/* Sector Ranking & New Concept Leaders */
.sector-bar-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 150px;
}
.sector-bar-track {
  flex: 1;
  height: 8px;
  background: var(--border);
  border-radius: 999px;
  position: relative;
  overflow: hidden;
}
.sector-bar-fill {
  height: 100%;
  border-radius: 999px;
}
.mover-chip {
  display: inline-block;
  font-size: 0.75rem;
  padding: 2px 7px;
  border-radius: 6px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  margin: 1px 3px 1px 0;
  white-space: nowrap;
}
.leader-badge {
  display: inline-block;
  font-size: 0.74rem;
  font-weight: 800;
  padding: 2px 8px;
  border-radius: 999px;
  white-space: nowrap;
}
.leader-king { color: var(--warn); background: var(--warn-bg); border: 1px solid var(--warn-border); }
.leader-rocket { color: var(--bull); background: var(--bull-bg); border: 1px solid var(--bull-border); }

/* 2-Page Mode Switcher */
.page-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 18px;
  padding: 8px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 14px;
  box-shadow: var(--shadow);
  position: sticky;
  top: 10px;
  z-index: 50;
}
.page-tab {
  flex: 1;
  min-width: 240px;
  appearance: none;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.96rem;
  font-weight: 800;
  padding: 11px 16px;
  border-radius: 10px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: all 0.16s ease;
}
.page-tab:hover {
  color: var(--text);
  background: var(--bg-card-alt);
}
.page-tab.active {
  color: #ffffff;
  background: linear-gradient(135deg, #2563eb, #0284c7);
  box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
}
.page-tab .page-sub {
  font-size: 0.74rem;
  font-weight: 600;
  opacity: 0.85;
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.15);
}

/* Business Cycle Signal (景氣燈號) */
.bc-top-grid {
  display: grid;
  grid-template-columns: 310px 1fr;
  gap: 16px;
  margin-bottom: 14px;
}
@media (max-width: 900px) {
  .bc-top-grid { grid-template-columns: 1fr; }
}
.bc-light-card {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 16px;
  display: flex;
  align-items: center;
  gap: 16px;
}
.bc-orb {
  width: 68px;
  height: 68px;
  border-radius: 50%;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: 900;
  font-family: "Consolas", monospace;
  font-size: 1.55rem;
  box-shadow: 0 0 22px rgba(239, 68, 68, 0.45);
  border: 3px solid rgba(255,255,255,0.35);
}
.bc-reversal-box {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
}
.bc-stats-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  margin-bottom: 12px;
}
@media (max-width: 720px) {
  .bc-stats-row { grid-template-columns: repeat(2, 1fr); }
}
.bc-sub-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(195px, 1fr));
  gap: 8px;
  margin-top: 12px;
}
.bc-sub-item {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 9px;
  padding: 7px 10px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 0.78rem;
}
.bc-dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  display: inline-block;
  flex-shrink: 0;
}

/* Page 3: Financial Stock Valuation */
.fin-ctrl-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 15px;
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 12px;
  margin-bottom: 16px;
  font-size: 0.83rem;
}
.fin-input {
  width: 64px;
  padding: 4px 7px;
  border-radius: 7px;
  border: 1px solid var(--border);
  background: var(--bg-card);
  color: var(--text);
  font-family: "Consolas", monospace;
  font-size: 0.84rem;
  font-weight: 700;
  text-align: right;
}
.fin-cards-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 18px;
}
.fin-card {
  background: var(--bg-card-alt);
  border: 1px solid var(--border);
  border-radius: 15px;
  padding: 18px 20px;
}
.fin-card-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 14px;
}
.fin-body-grid {
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  gap: 18px;
  align-items: start;
}
@media (max-width: 960px) {
  .fin-body-grid { grid-template-columns: 1fr; }
}
.val-box {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 13px 15px;
  margin-bottom: 12px;
}
.val-box-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
  font-weight: 800;
  font-size: 0.9rem;
}
.val-price-triple {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin: 8px 0 10px;
}
.vp-cell {
  border-radius: 9px;
  padding: 8px 10px;
  text-align: center;
  border: 1px solid var(--border);
  background: var(--bg-card-alt);
}
.vp-cell .t { font-size: 0.72rem; color: var(--text-muted); }
.vp-cell .p { font-size: 1.12rem; font-weight: 900; font-family: "Consolas", monospace; margin-top: 2px; }
.vp-cell .s { font-size: 0.71rem; color: var(--text-dim); }
.val-track {
  position: relative;
  height: 12px;
  border-radius: 999px;
  background: linear-gradient(90deg, #10b981 0%, #34d399 28%, #f59e0b 58%, #f43f5e 100%);
  margin: 14px 0 6px;
}
.val-needle {
  position: absolute;
  top: -7px;
  width: 6px;
  height: 26px;
  background: #fff;
  border: 2px solid #0f172a;
  border-radius: 4px;
  transform: translateX(-50%);
  box-shadow: 0 2px 8px rgba(0,0,0,0.45);
}
.val-tick-labels {
  display: flex;
  justify-content: space-between;
  font-size: 0.72rem;
  color: var(--text-dim);
  font-family: "Consolas", monospace;
}
.div-mini-tbl {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.79rem;
  margin-top: 8px;
}
.div-mini-tbl th, .div-mini-tbl td {
  padding: 5px 8px;
  border-bottom: 1px solid var(--border);
  text-align: right;
  font-family: "Consolas", monospace;
}
.div-mini-tbl th:first-child, .div-mini-tbl td:first-child { text-align: left; }
</style>
</head>
<body>

<div id="loadingOverlay" class="overlay">
  <div class="spinner"></div>
  <div style="font-size:1.08rem;font-weight:700;">正在即時查詢全球指數、台股季線廣度與證交所融資資料…</div>
  <div style="font-size:0.84rem;color:#94a3b8;">涵蓋 12 項核心多空指標（約需 2～4 秒）</div>
</div>

<div id="chartTip" class="chart-tip"></div>
<div id="toast" class="toast"></div>

<div class="container">
  <header class="topbar">
    <div class="brand">
      <h1>📊 台股多空自動分析儀</h1>
      <div class="sub">
        <span id="metaTime">查詢時間：讀取中…</span>
        <span id="metaElapsed"></span>
        <span class="legend-pill">
          <span class="dot bull"></span>紅＝偏多／金叉
          <span class="dot bear" style="margin-left:6px;"></span>綠＝偏空／死叉
          <span class="dot warn" style="margin-left:6px;"></span>琥珀＝警戒／觀察
        </span>
      </div>
    </div>
    <div class="actions" id="actionBar">
      <button class="btn btn-primary" id="btnRefresh" onclick="refreshData()">🔄 重新查詢</button>
      <button class="btn" onclick="copyExcelTSV()">📋 複製12項結論(貼Excel)</button>
      <button class="btn" id="btnCsv" onclick="downloadCSV()">📥 匯出 Excel (CSV)</button>
      <button class="btn" id="btnSnapshot" onclick="saveSnapshot()">📄 儲存離線報告</button>
      <button class="btn" id="btnTheme" onclick="toggleTheme()">☀️ 淺色</button>
      <button class="btn btn-danger" id="btnShutdown" onclick="shutdownApp()">⏻ 關閉程式</button>
    </div>
  </header>

  <div id="errorBox" class="alert-banner" style="display:none;margin-bottom:18px;"></div>

  <!-- 3-Page Mode Switcher -->
  <nav class="page-nav" aria-label="主要分頁切換">
    <button class="page-tab active" id="mainTab1" onclick="switchMainPage(1)">
      <span>📄 第一頁：大盤多空總覽・景氣燈號</span>
      <span class="page-sub">12項指標＋景氣反轉</span>
    </button>
    <button class="page-tab" id="mainTab2" onclick="switchMainPage(2)">
      <span>🏆 第二頁：30 大類股排行・新概念龍頭</span>
      <span class="page-sub">類股排行＋美台供應鏈</span>
    </button>
    <button class="page-tab" id="mainTab3" onclick="switchMainPage(3)">
      <span>💰 第三頁：金融股估價（富邦／國泰／中信金）</span>
      <span class="page-sub">殖利率＋淨值比＋月布林下緣</span>
    </button>
  </nav>

  <!-- ==================== PAGE 1 ==================== -->
  <div id="page1View">

  <!-- Hero Summary -->
  <section class="card">
    <div class="card-title">
      <span>🧭 現今多空綜合研判</span>
      <small>依據 12 項國際月KD、台股月KD、市場廣度、融資維持率與月布林位階加權計算</small>
    </div>
    <div class="hero-grid">
      <div class="gauge-box">
        <div id="gaugeSvgWrap" style="width:100%;max-width:290px;"></div>
        <div id="regimeBadge" class="regime-badge">分析中</div>
        <div id="pillarsBox" class="pillars"></div>
      </div>
      <div class="diagnosis-box">
        <div class="action-banner">
          <span>核心操作策略建議</span>
          <div id="actionTitle">—</div>
        </div>
        <div id="specialAlerts"></div>
        <div id="insightsGrid" class="insight-list"></div>
      </div>
    </div>
  </section>

  <!-- 12-Item Exact Checklist Table -->
  <section class="card">
    <div class="card-title">
      <span>📋 12 項核心指標今日查詢明細表</span>
      <small>編號 1～12 完全對應檢核清單</small>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th class="col-no">#</th>
            <th>查詢項目</th>
            <th>今日判定結論</th>
            <th>關鍵數據</th>
            <th>多空解讀</th>
            <th>資料日期</th>
          </tr>
        </thead>
        <tbody id="itemsTableBody"></tbody>
      </table>
    </div>
  </section>

  <!-- 7 Monthly KD Charts -->
  <section class="card">
    <div class="card-title">
      <span>📈 七大指數月 KD (9, 3, 3) 趨勢走勢圖（近 15 個月）</span>
      <small>實線(紅)＝K值｜虛線(藍)＝D值｜滑鼠移至圖表可查看每月精確數值</small>
    </div>
    <div id="kdGrid" class="kd-grid"></div>
  </section>

  <!-- Bollinger + Breadth & Margin -->
  <section class="two-col">
    <div class="card" style="margin-bottom:0;">
      <div class="card-title">
        <span>📉 台股大盤月K布林通道 (20MA ± 2σ)</span>
        <small id="bbDateLabel">近 24 個月走勢</small>
      </div>
      <div id="bbStats" class="bb-stats"></div>
      <div id="bbChartWrap" style="width:100%;height:290px;position:relative;"></div>
      <div id="bbSummaryNote" style="margin-top:10px;font-size:0.84rem;color:var(--text-muted);"></div>
    </div>

    <div class="card" style="margin-bottom:0;">
      <div class="card-title">
        <span>⚖️ 市場廣度（跌破季線比例）＆ 大盤融資維持率</span>
      </div>
      <div id="donutsRow" class="donuts-row"></div>
      <div id="marginBox" class="margin-box"></div>
    </div>
  </section>

  <div style="height:20px;"></div>

  <!-- Business Cycle Signal (景氣對策信號) placed directly under Bollinger Bands section -->
  <section class="card" id="businessCycleSection" style="display:none;">
    <div class="card-title">
      <span>🚦 台灣景氣對策信號（景氣燈號）與高低檔反轉分析</span>
      <small id="bcMeta">資料來源：國發會 景氣指標查詢系統</small>
    </div>

    <div class="bc-top-grid">
      <div class="bc-light-card" id="bcLightCard"></div>
      <div class="bc-reversal-box" id="bcReversalBox"></div>
    </div>

    <div class="bc-stats-row" id="bcStatsRow"></div>

    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
      <div style="font-size:0.82rem;color:var(--text-muted);display:flex;flex-wrap:wrap;gap:10px;align-items:center;">
        <span><b>燈號分數區間：</b></span>
        <span><span class="bc-dot" style="background:#ef4444;"></span> 紅燈 38-45</span>
        <span><span class="bc-dot" style="background:#f97316;"></span> 黃紅燈 32-37</span>
        <span><span class="bc-dot" style="background:#22c55e;"></span> 綠燈 23-31</span>
        <span><span class="bc-dot" style="background:#eab308;"></span> 黃藍燈 17-22</span>
        <span><span class="bc-dot" style="background:#3b82f6;"></span> 藍燈 9-16</span>
      </div>
      <div class="tab-pills">
        <button class="tab-pill active" id="bcRange5y" onclick="switchBcRange('5y')">近 5 年（含彩色燈號點）</button>
        <button class="tab-pill" id="bcRange10y" onclick="switchBcRange('10y')">近 10 年（完整景氣循環）</button>
      </div>
    </div>

    <div id="bcChartWrap" style="width:100%;height:260px;position:relative;"></div>

    <div style="margin-top:14px;font-size:0.84rem;font-weight:800;color:var(--text);">🔍 景氣對策信號 9 項構成子指標最新燈號</div>
    <div id="bcSubGrid" class="bc-sub-grid"></div>
  </section>

  <details class="method-box">
    <summary>ℹ️ 指標計算公式、評分權重與官方資料來源說明（點擊展開）</summary>
    <ul>
      <li><b>月 KD (9, 3, 3)</b>：依台灣券商標準（XQ／三竹），採近 10 年月K OHLC 計算 RSV = (收盤 − 9月最低) ÷ (9月最高 − 9月最低) × 100，K = 2/3×前K + 1/3×RSV，D = 2/3×前D + 1/3×K。美股（^SOX, ^IXIC, ^GSPC, ^DJI）、韓股（^KS11）、台股大盤（^TWII）取自 Yahoo Finance；台股 OTC 櫃買指數取自 FinMind + TPEx 櫃買中心官方 OpenAPI，並自動合併當月最新行情。</li>
      <li><b>上市／上櫃跌破季線(60MA)比例</b>：以證交所（TWSE `STOCK_DAY_ALL`）與櫃買中心（TPEx `tpex_mainboard_quotes`）官方四碼普通股清單（排除 ETF、權證、興櫃），比對 TradingView 即時收盤價與 60 日簡單移動平均線（SMA60）計算跌破家數比例。</li>
      <li><b>台股大盤融資維持率</b>：直接採用臺灣證券交易所官方每日信用交易統計（`MI_MARGN`）與同日全市場收盤價（`MI_INDEX`），依公式 <code>Σ(各檔融資餘額張數 × 1000 × 收盤價) ÷ 大盤融資總餘額金額 × 100%</code> 精算（證交所通常於交易日晚間 20:00～21:00 更新當日融資餘額）。</li>
      <li><b>月K布林通道</b>：以台股加權指數（^TWII）20 個月移動平均線（20MA）為中軌，加減 2 倍母體標準差（2σ）為上軌與下軌；%B = (現價 − 下軌) ÷ (上軌 − 下軌) × 100%。</li>
      <li><b>景氣對策信號（景氣燈號）與高低檔反轉</b>：直接串接國家發展委員會（NDC）景氣指標查詢系統官方 JSON，同步追蹤綜合判斷分數（9-45分）、領先指標（不含趨勢）與 9 項構成子指標；綜合連續紅／藍燈月數、3月與6月均線、領先指標轉折自動判定「高檔反轉警戒／確認」與「低檔築底反轉」。</li>
      <li><b>綜合評分權重（滿分 100 分）</b>：國際 5 大指數月KD（25分）＋ 台股與OTC月KD（25分）＋ 上市櫃站上季線廣度（20分）＋ 融資維持率健康度（15分）＋ 月布林通道位階（15分）。</li>
      <li><b>第二頁（30 大類股排行 ＋ 新概念龍頭 ＋ 美台供應鏈）</b>：點擊上方「🏆 第二頁」切換檢視官方 30 大類股漲跌幅排行、7 大最新概念股龍頭、動能飆股雷達與 6 大美股有基本面新概念×台鏈即時漲跌幅。</li>
    </ul>
  </details>

  </div><!-- END PAGE 1 -->

  <!-- ==================== PAGE 2 ==================== -->
  <div id="page2View" style="display:none;">

  <!-- Taiwan 30-Sector Ranking -> 7 New Concepts -> Leaders + Dynamic Breakout Radar -->
  <section class="card" id="sectorsSection" style="display:none;">
    <div class="card-title">
      <span>🏆 台股 30 大類股漲跌幅即時排行 → 細分最新概念股與龍頭股</span>
      <small id="sectorsMeta">依 TWSE/TPEx 官方產業分類即時統計（市值加權／等權重）</small>
    </div>

    <div class="concept-controls">
      <div class="tab-pills" id="sectorViewTabs">
        <button class="tab-pill active" id="svTabRank" onclick="switchSectorView('rank')">📊 30 大類股漲跌幅排行</button>
        <button class="tab-pill" id="svTabLeaders" onclick="switchSectorView('leaders')">👑 細分 7 大最新概念股與龍頭</button>
        <button class="tab-pill" id="svTabRadar" onclick="switchSectorView('radar')">⚡ 全市場中大型動能飆股雷達</button>
      </div>
      <div class="sort-bar" id="sectorSortControls">
        <label for="sectorSortKey" style="color:var(--text-muted);">類股排序：</label>
        <select id="sectorSortKey" class="sort-select" onchange="renderSectorRankTable()">
          <option value="w_1m">近 1 月(市值加權) ↓</option>
          <option value="w_1w">近 1 週(市值加權) ↓</option>
          <option value="w_3m">近 3 月(市值加權) ↓</option>
          <option value="w_1d">今日 1 日(市值加權) ↓</option>
          <option value="avg_1m">近 1 月(等權均幅) ↓</option>
          <option value="above60_pct">站上季線比例 ↓</option>
        </select>
        <button class="btn" onclick="copySectorLeadersTSV()">📋 複製新概念龍頭(貼Excel)</button>
      </div>
    </div>

    <div id="sectorRankPanel"></div>
    <div id="sectorLeadersPanel" style="display:none;"></div>
    <div id="sectorRadarPanel" style="display:none;"></div>
  </section>

  <!-- H2 2026 Fundamental US New Concept Stocks x Taiwan Supply Chain -->
  <section class="card" id="conceptsSection" style="display:none;">
    <div class="card-title">
      <span>🌐 近半年美股有基本面新概念股 × 台灣關聯供應鏈近期漲跌幅</span>
      <small id="conceptsMeta">嚴選正獲利與高營收成長標的｜即時多週期漲跌幅（紅漲綠跌）與財報基本面</small>
    </div>

    <div id="conceptSummaryGrid" class="concept-summary-grid"></div>
    <div id="conceptRankPair" class="rank-pair"></div>

    <div id="conceptControlsAnchor" class="concept-controls">
      <div id="conceptTabs" class="tab-pills"></div>
      <div class="sort-bar">
        <label for="conceptSort" style="color:var(--text-muted);">排序：</label>
        <select id="conceptSort" class="sort-select" onchange="renderConceptsDetail()">
          <option value="theme">依 6 大主題分組</option>
          <option value="chg_1d">台股近 1 日漲跌幅 ↓</option>
          <option value="chg_1w">台股近 1 週漲跌幅 ↓</option>
          <option value="chg_1m">台股近 1 月漲跌幅 ↓</option>
          <option value="chg_3m">台股近 3 月漲跌幅 ↓</option>
          <option value="chg_6m">台股近 6 月漲跌幅 ↓</option>
          <option value="rev_yoy_m">台股單月年增(YoY) ↓</option>
          <option value="rev_cum_yoy">台股月累計年增 ↓</option>
          <option value="rev_mom">台股月增(MoM) ↓</option>
          <option value="roe_ttm">台股近四季ROE ↓</option>
          <option value="roe_q">台股最新一季ROE ↓</option>
          <option value="div_yield">台股殖利率 ↓</option>
          <option value="pe_ttm">台股本益比 P/E 低→高</option>
        </select>
        <button class="btn" onclick="copyConceptsTSV()">📋 複製台鏈漲跌幅(貼Excel)</button>
      </div>
    </div>

    <div id="conceptsDetailWrap"></div>
  </section>

  </div><!-- END PAGE 2 -->

  <!-- ==================== PAGE 3 ==================== -->
  <div id="page3View" style="display:none;">
    <section class="card" id="financialsSection">
      <div class="card-title">
        <span>💰 金融股三重估價中心：富邦金 (2881) ・ 國泰金 (2882) ・ 中信金 (2891)</span>
        <small id="finMeta">殖利率法 ＋ 股價淨值比 (PBR) 法 ＋ 月K布林通道下緣最佳買進價</small>
      </div>

      <div class="fin-ctrl-bar">
        <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;">
          <span style="font-weight:800;color:var(--text);">股利基準：</span>
          <div class="tab-pills">
            <button class="tab-pill active" id="finBasisLatest" onclick="setFinDivBasis('latest_cash')">最新年度現金股利</button>
            <button class="tab-pill" id="finBasisAvg5" onclick="setFinDivBasis('avg5_cash')">近 5 年平均現金股利</button>
            <button class="tab-pill" id="finBasisTotal5" onclick="setFinDivBasis('avg5_total')">近 5 年合計股利(含股票)</button>
          </div>
        </div>
        <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;">
          <span style="font-weight:800;color:var(--text);">目標殖利率：</span>
          <label>便宜 <input class="fin-input" id="finYCheap" type="number" step="0.25" value="6.0" oninput="renderFinancialsPage()">%</label>
          <label>合理 <input class="fin-input" id="finYFair" type="number" step="0.25" value="5.0" oninput="renderFinancialsPage()">%</label>
          <label>昂貴 <input class="fin-input" id="finYExp" type="number" step="0.25" value="4.0" oninput="renderFinancialsPage()">%</label>
          <button class="btn" style="padding:5px 9px;font-size:0.76rem;" onclick="applyFinYieldPreset(6.0,5.0,4.0)">金融 6/5/4%</button>
          <button class="btn" style="padding:5px 9px;font-size:0.76rem;" onclick="applyFinYieldPreset(6.25,5.0,3.33)">經典 16/20/30倍</button>
          <button class="btn" style="padding:5px 10px;font-size:0.78rem;" onclick="copyFinancialsTSV()">📋 複製估價表(貼Excel)</button>
        </div>
      </div>

      <div class="table-wrap" style="margin-bottom:18px;" id="finSummaryTableWrap"></div>
      <div class="fin-cards-grid" id="finCardsGrid"></div>

      <div style="margin-top:16px;padding:12px 15px;border-radius:10px;background:var(--bg-card-alt);border:1px solid var(--border);font-size:0.8rem;color:var(--text-muted);line-height:1.7;">
        <b>📘 估價公式說明：</b><br>
        • <b>殖利率估價法</b>：<code>便宜價 = 基準股利 ÷ 便宜殖利率(%)</code>、<code>合理價 = 基準股利 ÷ 合理殖利率(%)</code>、<code>昂貴價 = 基準股利 ÷ 昂貴殖利率(%)</code>（金融股實戰預設 6% / 5% / 4%，亦可一鍵切換經典艾蜜莉 16倍=6.25% / 20倍=5% / 30倍=3.33% 或在各股卡片自訂預估明年股利試算）。<br>
        • <b>股價淨值比 (PBR) 估價法</b>：採用證交所官方普通股每股淨值（已扣除特別股權益），乘以該股近 5 年官方日 PBR 歷史分布的 <b>第 15 百分位（便宜倍數）</b>、<b>中位數第 50 百分位（合理倍數）</b>、<b>第 85 百分位（昂貴倍數）</b>。壽險型金控（富邦金、國泰金）獲利受景氣與美債波動大，建議特別重視 PBR 淨值比位階；銀行型金控（中信金）則可雙法並重。<br>
        • <b>月K布林通道下緣法（最佳買進價）</b>：以近 20 個月收盤價計算月K布林通道（<code>中軌=20MA</code>、<code>下緣=20MA-2σ</code>、<code>上緣=20MA+2σ</code>）。當股價跌至 <b>接近月布林下緣（下緣～+5% 或 %B ≤ 15%）</b> 時，代表已處於 2 倍標準差長線極端超賣區，歷史上常為中長線金融存股的最佳買進價位；中下軌 <code>-1σ</code> 則可作為波段分批起買參考。
      </div>
    </section>
  </div><!-- END PAGE 3 -->

  <div class="footer-note">
    本工具僅供客觀量化數據查詢與市場結構分析參考，不構成任何個別有價證券之投資建議。投資請審慎評估自身風險承受能力。
  </div>
</div>

<script>
const INITIAL_REPORT = __INITIAL_REPORT_JSON__;
const IS_SNAPSHOT = __IS_SNAPSHOT_BOOL__;
let currentReport = null;

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({
    "&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"
  }[c]));
}
function fmtNum(n, d=2) {
  if (n === null || n === undefined || isNaN(n)) return "—";
  return Number(n).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
}
function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => el.classList.remove("show"), 3200);
}
function showTip(evt, text) {
  const tip = document.getElementById("chartTip");
  tip.textContent = text;
  tip.style.display = "block";
  const x = Math.min(window.innerWidth - 230, evt.clientX + 14);
  const y = Math.max(12, evt.clientY - 46);
  tip.style.left = x + "px";
  tip.style.top = y + "px";
}
function hideTip() {
  document.getElementById("chartTip").style.display = "none";
}

function toggleTheme() {
  const html = document.documentElement;
  const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
  html.setAttribute("data-theme", next);
  document.getElementById("btnTheme").textContent = next === "dark" ? "☀️ 淺色" : "🌙 深色";
}

function scoreColor(score) {
  if (score >= 62) return "var(--bull)";
  if (score >= 45) return "var(--warn)";
  return "var(--bear)";
}

function renderGauge(score) {
  const pct = Math.max(0, Math.min(100, score));
  const angle = -90 + (pct / 100) * 180;
  const rad = (angle - 90) * Math.PI / 180;
  const cx = 150, cy = 142, r = 104;
  const nx = cx + 82 * Math.cos(rad);
  const ny = cy + 82 * Math.sin(rad);
  const col = scoreColor(score);

  document.getElementById("gaugeSvgWrap").innerHTML = `
  <svg viewBox="0 0 300 172" style="width:100%;height:auto;overflow:visible;">
    <defs>
      <linearGradient id="gaugeGrad" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#059669"/>
        <stop offset="35%" stop-color="#10b981"/>
        <stop offset="52%" stop-color="#f59e0b"/>
        <stop offset="75%" stop-color="#fb7185"/>
        <stop offset="100%" stop-color="#e11d48"/>
      </linearGradient>
    </defs>
    <path d="M ${cx-r} ${cy} A ${r} ${r} 0 0 1 ${cx+r} ${cy}" fill="none" stroke="var(--border)" stroke-width="18" stroke-linecap="round"/>
    <path d="M ${cx-r} ${cy} A ${r} ${r} 0 0 1 ${cx+r} ${cy}" fill="none" stroke="url(#gaugeGrad)" stroke-width="18" stroke-linecap="round" opacity="0.9"/>
    <text x="24" y="162" fill="var(--bear)" font-size="11" font-weight="700">0 強空</text>
    <text x="150" y="22" text-anchor="middle" fill="var(--warn)" font-size="11" font-weight="700">50 中性</text>
    <text x="276" y="162" text-anchor="end" fill="var(--bull)" font-size="11" font-weight="700">100 強多</text>
    <line x1="${cx}" y1="${cy}" x2="${nx.toFixed(1)}" y2="${ny.toFixed(1)}" stroke="var(--text)" stroke-width="4" stroke-linecap="round"/>
    <circle cx="${cx}" cy="${cy}" r="8" fill="${col}" stroke="var(--bg-card)" stroke-width="3"/>
    <text x="${cx}" y="${cy-26}" text-anchor="middle" fill="${col}" font-size="34" font-weight="900" font-family="Consolas, monospace">${score.toFixed(1)}</text>
    <text x="${cx}" y="${cy-8}" text-anchor="middle" fill="var(--text-muted)" font-size="11">多空綜合評分（滿分100）</text>
  </svg>`;
}

function renderKdSvg(kd) {
  const hist = kd.history || [];
  if (!hist.length) return "";
  const W = 280, H = 108, padL = 26, padR = 8, padT = 10, padB = 20;
  const cw = W - padL - padR, ch = H - padT - padB;
  const xAt = i => padL + (hist.length === 1 ? cw / 2 : (i / (hist.length - 1)) * cw);
  const yAt = v => padT + ((100 - Math.max(0, Math.min(100, v))) / 100) * ch;

  const kPts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.K).toFixed(1)}`).join(" ");
  const dPts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.D).toFixed(1)}`).join(" ");

  const y80 = yAt(80).toFixed(1), y50 = yAt(50).toFixed(1), y20 = yAt(20).toFixed(1);
  const firstYm = hist[0].ym.slice(2);
  const midYm = hist[Math.floor(hist.length / 2)].ym.slice(2);
  const lastYm = hist[hist.length - 1].ym.slice(2);

  let hitRects = "";
  const colW = cw / Math.max(1, hist.length);
  hist.forEach((h, i) => {
    const cx = xAt(i);
    const tip = `${kd.name} (${h.ym})\n收盤: ${fmtNum(h.close)}\nK: ${h.K.toFixed(2)}  D: ${h.D.toFixed(2)}\n狀態: ${h.K > h.D ? "金叉 (K>D)" : "死叉 (K<D)"}`;
    hitRects += `<rect x="${(cx - colW/2).toFixed(1)}" y="${padT}" width="${colW.toFixed(1)}" height="${ch}" fill="transparent"
      onmousemove="showTip(event, ${JSON.stringify(tip)})" onmouseleave="hideTip()"/>`;
  });

  const last = hist[hist.length - 1];
  const lx = xAt(hist.length - 1).toFixed(1);

  return `
  <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:100%;">
    <line x1="${padL}" y1="${y80}" x2="${W-padR}" y2="${y80}" stroke="var(--chart-grid)" stroke-dasharray="3,3"/>
    <line x1="${padL}" y1="${y50}" x2="${W-padR}" y2="${y50}" stroke="var(--chart-grid)"/>
    <line x1="${padL}" y1="${y20}" x2="${W-padR}" y2="${y20}" stroke="var(--chart-grid)" stroke-dasharray="3,3"/>
    <text x="${padL-4}" y="${Number(y80)+3}" text-anchor="end" fill="var(--text-dim)" font-size="9">80</text>
    <text x="${padL-4}" y="${Number(y50)+3}" text-anchor="end" fill="var(--text-dim)" font-size="9">50</text>
    <text x="${padL-4}" y="${Number(y20)+3}" text-anchor="end" fill="var(--text-dim)" font-size="9">20</text>
    <polyline fill="none" stroke="var(--chart-d)" stroke-width="1.8" stroke-dasharray="4,2" points="${dPts}"/>
    <polyline fill="none" stroke="var(--chart-k)" stroke-width="2.2" points="${kPts}"/>
    <circle cx="${lx}" cy="${yAt(last.D).toFixed(1)}" r="3" fill="var(--chart-d)"/>
    <circle cx="${lx}" cy="${yAt(last.K).toFixed(1)}" r="3.6" fill="var(--chart-k)"/>
    <text x="${padL}" y="${H-4}" fill="var(--text-dim)" font-size="9">${firstYm}</text>
    <text x="${(padL+cw/2).toFixed(1)}" y="${H-4}" text-anchor="middle" fill="var(--text-dim)" font-size="9">${midYm}</text>
    <text x="${W-padR}" y="${H-4}" text-anchor="end" fill="var(--text-dim)" font-size="9">${lastYm}</text>
    ${hitRects}
  </svg>`;
}

function renderBollingerChart(bb) {
  const hist = bb.history || [];
  if (!hist.length) return;
  const W = 680, H = 280, padL = 56, padR = 16, padT = 16, padB = 28;
  const cw = W - padL - padR, ch = H - padT - padB;

  let minV = Infinity, maxV = -Infinity;
  hist.forEach(h => {
    minV = Math.min(minV, h.lower, h.low);
    maxV = Math.max(maxV, h.upper, h.high);
  });
  const padV = (maxV - minV) * 0.06;
  minV -= padV; maxV += padV;

  const xAt = i => padL + (hist.length === 1 ? cw / 2 : (i / (hist.length - 1)) * cw);
  const yAt = v => padT + ((maxV - v) / (maxV - minV)) * ch;

  const upPts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.upper).toFixed(1)}`);
  const loPts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.lower).toFixed(1)}`);
  const midPts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.mid).toFixed(1)}`).join(" ");
  const closePts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.close).toFixed(1)}`).join(" ");
  const areaPath = `M ${upPts.join(" L ")} L ${loPts.slice().reverse().join(" L ")} Z`;

  // Y grid ticks
  let yGrid = "";
  for (let k = 0; k <= 4; k++) {
    const val = minV + (maxV - minV) * (k / 4);
    const y = yAt(val).toFixed(1);
    yGrid += `<line x1="${padL}" y1="${y}" x2="${W-padR}" y2="${y}" stroke="var(--chart-grid)"/>
              <text x="${padL-6}" y="${Number(y)+3}" text-anchor="end" fill="var(--text-dim)" font-size="10">${Math.round(val).toLocaleString()}</text>`;
  }

  // Monthly high-low wicks + hover hitboxes
  let wicks = "", hits = "", xLabels = "";
  const colW = cw / Math.max(1, hist.length);
  hist.forEach((h, i) => {
    const x = xAt(i);
    const isUp = h.close >= h.open;
    const cCol = isUp ? "var(--bull)" : "var(--bear)";
    wicks += `<line x1="${x.toFixed(1)}" y1="${yAt(h.high).toFixed(1)}" x2="${x.toFixed(1)}" y2="${yAt(h.low).toFixed(1)}" stroke="${cCol}" stroke-width="2" opacity="0.65"/>`;
    if (i === 0 || i === hist.length - 1 || i % 5 === 0) {
      xLabels += `<text x="${x.toFixed(1)}" y="${H-6}" text-anchor="middle" fill="var(--text-dim)" font-size="10">${h.ym.slice(2)}</text>`;
    }
    const tip = `台股大盤 (${h.ym})\n收盤: ${fmtNum(h.close)}\n上軌: ${fmtNum(h.upper)}\n中軌: ${fmtNum(h.mid)}\n下軌: ${fmtNum(h.lower)}\n%B: ${h.pct_b.toFixed(1)}%`;
    hits += `<rect x="${(x - colW/2).toFixed(1)}" y="${padT}" width="${colW.toFixed(1)}" height="${ch}" fill="transparent"
      onmousemove="showTip(event, ${JSON.stringify(tip)})" onmouseleave="hideTip()"/>`;
  });

  const last = hist[hist.length - 1];
  const lx = xAt(hist.length - 1).toFixed(1);

  document.getElementById("bbChartWrap").innerHTML = `
  <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:100%;">
    ${yGrid}
    <path d="${areaPath}" fill="rgba(56, 189, 248, 0.09)"/>
    <polyline fill="none" stroke="var(--bull)" stroke-width="1.5" stroke-dasharray="4,3" opacity="0.8" points="${upPts.join(" ")}"/>
    <polyline fill="none" stroke="var(--warn)" stroke-width="1.8" stroke-dasharray="6,3" points="${midPts}"/>
    <polyline fill="none" stroke="var(--bear)" stroke-width="1.5" stroke-dasharray="4,3" opacity="0.8" points="${loPts.join(" ")}"/>
    ${wicks}
    <polyline fill="none" stroke="var(--accent)" stroke-width="2.4" points="${closePts}"/>
    <circle cx="${lx}" cy="${yAt(last.close).toFixed(1)}" r="5" fill="var(--accent)" stroke="var(--bg-card)" stroke-width="2"/>
    ${xLabels}
    ${hits}
  </svg>`;
}

function renderDonut(b, title) {
  const r = 46, circ = 2 * Math.PI * r;
  const belowLen = (b.below_pct / 100) * circ;
  const aboveLen = circ - belowLen;
  const extra = [];
  if (b.below_ma20_pct !== null) extra.push(`破月線 ${b.below_ma20_pct.toFixed(1)}%`);
  if (b.below_ma200_pct !== null) extra.push(`破年線 ${b.below_ma200_pct.toFixed(1)}%`);
  return `
  <div class="donut-box">
    <div class="donut-title">${esc(title)}</div>
    <svg viewBox="0 0 120 120" style="width:118px;height:118px;">
      <circle cx="60" cy="60" r="${r}" fill="none" stroke="var(--bull)" stroke-width="13" opacity="0.85"/>
      <circle cx="60" cy="60" r="${r}" fill="none" stroke="var(--bear)" stroke-width="13"
        stroke-dasharray="${belowLen.toFixed(1)} ${aboveLen.toFixed(1)}"
        transform="rotate(-90 60 60)"/>
      <text x="60" y="57" text-anchor="middle" fill="var(--bear)" font-size="18" font-weight="900" font-family="Consolas,monospace">${b.below_pct.toFixed(1)}%</text>
      <text x="60" y="73" text-anchor="middle" fill="var(--text-muted)" font-size="10">跌破季線</text>
    </svg>
    <div class="donut-sub">
      <b>${b.below_count}</b> 檔跌破 / <b>${b.above_count}</b> 檔站上（共 ${b.total} 檔）
      ${extra.length ? `<div style="margin-top:3px;font-size:0.74rem;color:var(--text-dim);">${extra.join(" ｜ ")}</div>` : ""}
    </div>
  </div>`;
}

function renderReport(rep) {
  currentReport = rep;
  document.getElementById("metaTime").textContent = `查詢時間：${rep.generated_at}`;
  document.getElementById("metaElapsed").textContent = `耗時 ${rep.elapsed_sec}s`;

  const ov = rep.overall;
  renderGauge(ov.total_score);

  const badge = document.getElementById("regimeBadge");
  badge.textContent = ov.regime;
  badge.className = `regime-badge regime-${ov.regime_level}`;

  document.getElementById("pillarsBox").innerHTML = ov.pillars.map(p => {
    const pct = Math.min(100, Math.max(0, (p.score / p.max) * 100));
    const col = pct >= 60 ? "var(--bull)" : pct >= 40 ? "var(--warn)" : "var(--bear)";
    return `
      <div class="pillar-row">
        <div class="pillar-head"><span>${esc(p.name)}</span><strong>${p.score.toFixed(1)} / ${p.max}</strong></div>
        <div class="pillar-track"><div class="pillar-fill" style="width:${pct.toFixed(1)}%;background:${col};"></div></div>
      </div>`;
  }).join("");

  document.getElementById("actionTitle").textContent = ov.action_title;
  document.getElementById("specialAlerts").innerHTML = (ov.special_alerts || [])
    .map(a => `<div class="alert-banner">${esc(a)}</div>`).join("");

  document.getElementById("insightsGrid").innerHTML = (ov.insights || []).map(ins => `
    <div class="insight-item">
      <div class="insight-tag tone-${esc(ins.tone)}">${esc(ins.tag)}</div>
      <div>${esc(ins.text)}</div>
    </div>`).join("");

  // 12-item table
  document.getElementById("itemsTableBody").innerHTML = rep.items_12.map(it => `
    <tr>
      <td class="col-no">${it.no}</td>
      <td class="col-q">${esc(it.question)}</td>
      <td><span class="pill sig-${esc(it.signal)}">${esc(it.answer)}</span></td>
      <td class="col-metric">${esc(it.key_metric)}</td>
      <td class="col-detail">${esc(it.detail)}</td>
      <td class="col-date">${esc(it.data_date)}</td>
    </tr>`).join("");

  // 7 KD cards
  document.getElementById("kdGrid").innerHTML = rep.kd_indices.map(kd => {
    const momSign = kd.mom_pct >= 0 ? "+" : "";
    const momCol = kd.mom_pct >= 0 ? "var(--bull)" : "var(--bear)";
    return `
    <div class="kd-card">
      <div class="kd-head">
        <div>
          <div class="kd-name">${kd.no}. ${esc(kd.name)}</div>
          <div class="kd-sym">${esc(kd.symbol)} ｜ ${esc(kd.last_date)}</div>
        </div>
        <span class="pill sig-${esc(kd.signal)}">${esc(kd.verdict)}・${esc(kd.state)}</span>
      </div>
      <div class="kd-nums">
        <div>
          <span class="kd-price">${fmtNum(kd.close)}</span>
          <span style="color:${momCol};font-size:0.78rem;margin-left:5px;">月 ${momSign}${kd.mom_pct.toFixed(2)}%</span>
        </div>
        <div class="kd-kv">
          <span class="k-val">K ${kd.K.toFixed(1)}</span>
          <span class="d-val">D ${kd.D.toFixed(1)}</span>
        </div>
      </div>
      <div class="kd-svg-wrap">${renderKdSvg(kd)}</div>
    </div>`;
  }).join("");

  // Bollinger
  const bb = rep.bollinger;
  document.getElementById("bbDateLabel").textContent = `最新交易日 ${bb.last_date}｜%B = ${bb.pct_b.toFixed(1)}%`;
  document.getElementById("bbStats").innerHTML = `
    <div class="stat-tile"><div class="lbl">現價 / 距中軌</div><div class="val" style="color:var(--accent);">${fmtNum(bb.close, 0)}</div><div class="sub">${bb.dist_mid_pct >= 0 ? "+" : ""}${bb.dist_mid_pct.toFixed(2)}%（${bb.above_mid ? "中軌上" : "中軌下"}）</div></div>
    <div class="stat-tile"><div class="lbl">月布林上軌 (+2σ)</div><div class="val" style="color:var(--bull);">${fmtNum(bb.upper, 0)}</div><div class="sub">距上軌 +${bb.dist_upper_pct.toFixed(1)}%</div></div>
    <div class="stat-tile"><div class="lbl">月布林中軌 (20MA)</div><div class="val" style="color:var(--warn);">${fmtNum(bb.mid, 0)}</div><div class="sub">長線多空分界線</div></div>
    <div class="stat-tile"><div class="lbl">月布林下軌 (-2σ)</div><div class="val" style="color:var(--bear);">${fmtNum(bb.lower, 0)}</div><div class="sub">距下軌 -${bb.dist_lower_pct.toFixed(1)}%</div></div>`;
  renderBollingerChart(bb);
  document.getElementById("bbSummaryNote").innerHTML =
    `<b>中軌判定：</b>${esc(bb.mid_verdict)}　｜　<b>上下軌觸及：</b>${esc(bb.band_verdict)}（本月區間 ${fmtNum(bb.low,0)} ～ ${fmtNum(bb.high,0)}）`;

  // Breadth donuts
  document.getElementById("donutsRow").innerHTML =
    renderDonut(rep.breadth.twse, "8. 台股上市 (TWSE)") +
    renderDonut(rep.breadth.tpex, "9. 台股上櫃 (OTC)");

  // Margin maintenance thermometer (120% ~ 185%)
  const m = rep.margin;
  const mPct = Math.max(0, Math.min(100, ((m.ratio - 120) / (185 - 120)) * 100));
  const mCol = m.ratio >= 160 ? "var(--bull)" : m.ratio >= 145 ? "var(--warn)" : "var(--bear)";
  document.getElementById("marginBox").innerHTML = `
    <div class="margin-head">
      <div>
        <div style="font-weight:800;font-size:0.95rem;">10. 台股大盤融資維持率</div>
        <div style="font-size:0.76rem;color:var(--text-dim);">資料日期：${esc(m.date)}（證交所官方統計）</div>
      </div>
      <div class="margin-big" style="color:${mCol};">${m.ratio.toFixed(2)}%</div>
    </div>
    <span class="pill sig-${esc(m.signal)}">${esc(m.state)}</span>
    <div class="thermo-wrap">
      <div class="thermo-bar">
        <div class="thermo-marker" style="left:${mPct.toFixed(1)}%;" title="${m.ratio.toFixed(2)}%"></div>
      </div>
      <div class="thermo-ticks">
        <span>120%</span><span style="color:var(--bear);font-weight:700;">130%追繳</span><span>145%</span><span>160%</span><span>166%初始</span><span>185%</span>
      </div>
    </div>
    <div style="font-size:0.82rem;color:var(--text-muted);">${esc(m.note)}</div>
    <div class="margin-meta">
      <div>融資股票市值<strong>${fmtNum(m.total_mv_yi, 1)} 億</strong></div>
      <div>大盤融資餘額<strong>${fmtNum(m.total_loan_yi, 1)} 億</strong></div>
      <div>融資日增減<strong style="color:${m.loan_change_yi >= 0 ? "var(--bull)" : "var(--bear)"};">${m.loan_change_yi >= 0 ? "+" : ""}${m.loan_change_yi.toFixed(2)} 億</strong></div>
    </div>`;

  if (rep.business_cycle) {
    renderBusinessCycle(rep.business_cycle);
  }
  if (rep.sectors_analysis && rep.sectors_analysis.sectors_rank && rep.sectors_analysis.sectors_rank.length) {
    renderSectorsSection(rep.sectors_analysis);
  }
  if (rep.concepts && rep.concepts.themes && rep.concepts.themes.length) {
    renderConceptsSection(rep.concepts);
  }
  if (rep.financials_val && rep.financials_val.stocks && rep.financials_val.stocks.length) {
    renderFinancialsPage();
  }

  if (IS_SNAPSHOT) {
    document.getElementById("btnRefresh").style.display = "none";
    document.getElementById("btnSnapshot").style.display = "none";
    document.getElementById("btnShutdown").style.display = "none";
    document.getElementById("btnCsv").onclick = downloadClientCSV;
  }
}

let activeConceptTheme = "all";
let activeSectorView = "rank";
let activeRadarPeriod = "1m";
let activeMainPage = 1;
let activeBcRange = "5y";
let finDivBasis = "latest_cash";
let finCustomDivs = {};

function switchMainPage(pageNo) {
  activeMainPage = pageNo;
  document.getElementById("page1View").style.display = pageNo === 1 ? "block" : "none";
  document.getElementById("page2View").style.display = pageNo === 2 ? "block" : "none";
  document.getElementById("page3View").style.display = pageNo === 3 ? "block" : "none";
  document.getElementById("mainTab1").classList.toggle("active", pageNo === 1);
  document.getElementById("mainTab2").classList.toggle("active", pageNo === 2);
  document.getElementById("mainTab3").classList.toggle("active", pageNo === 3);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function setFinDivBasis(basis) {
  finDivBasis = basis;
  document.getElementById("finBasisLatest").classList.toggle("active", basis === "latest_cash");
  document.getElementById("finBasisAvg5").classList.toggle("active", basis === "avg5_cash");
  document.getElementById("finBasisTotal5").classList.toggle("active", basis === "avg5_total");
  renderFinancialsPage();
}

function applyFinYieldPreset(yc, yf, ye) {
  document.getElementById("finYCheap").value = yc;
  document.getElementById("finYFair").value = yf;
  document.getElementById("finYExp").value = ye;
  renderFinancialsPage();
}

function setFinCustomDiv(code, val) {
  const n = parseFloat(val);
  if (!isNaN(n) && n > 0) {
    finCustomDivs[code] = n;
  } else {
    delete finCustomDivs[code];
  }
  renderFinancialsPage();
}

function evalValZoneJS(price, cheap, fair, exp) {
  if (!price || !cheap || !fair || !exp) return { label: "資料不足", signal: "neutral", code: "neutral" };
  if (price <= cheap) return { label: "便宜價以下（超值區）", signal: "bull", code: "cheap" };
  if (price <= fair) return { label: "便宜～合理區（偏低分批）", signal: "bull_warn", code: "fair_low" };
  if (price <= exp) return { label: "合理～昂貴區（偏高觀望）", signal: "neutral", code: "fair_high" };
  return { label: "昂貴價以上（偏貴警訊）", signal: "bear", code: "expensive" };
}

function priceBarPosPct(price, cheap, exp) {
  const lo = cheap * 0.85, hi = exp * 1.15;
  if (hi <= lo) return 50;
  return Math.max(2, Math.min(98, ((price - lo) / (hi - lo)) * 100));
}

function renderPbrHistorySvg(st) {
  const pv = st.pbr_valuation;
  const hist = pv.history_monthly || [];
  if (!hist.length) return "";
  const W = 520, H = 190, padL = 40, padR = 14, padT = 14, padB = 24;
  const cw = W - padL - padR, ch = H - padT - padB;
  let minV = Math.min(pv.cheap_x * 0.85, ...hist.map(h => h.pbr));
  let maxV = Math.max(pv.expensive_x * 1.12, st.live_pbr * 1.05, ...hist.map(h => h.pbr));
  if (maxV <= minV) { minV = 0.5; maxV = 2.0; }

  const xAt = i => padL + (hist.length === 1 ? cw / 2 : (i / (hist.length - 1)) * cw);
  const yAt = v => padT + ((maxV - v) / (maxV - minV)) * ch;

  const pts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.pbr).toFixed(1)}`).join(" ");
  const yCh = yAt(pv.cheap_x).toFixed(1);
  const yFa = yAt(pv.fair_x).toFixed(1);
  const yEx = yAt(pv.expensive_x).toFixed(1);
  const yNow = yAt(st.live_pbr).toFixed(1);

  let xLabels = "", hits = "";
  const colW = cw / Math.max(1, hist.length);
  hist.forEach((h, i) => {
    const x = xAt(i);
    if (i === 0 || i === hist.length - 1 || i % 12 === 0) {
      xLabels += `<text x="${x.toFixed(1)}" y="${H-5}" text-anchor="middle" fill="var(--text-dim)" font-size="9.5">${h.ym}</text>`;
    }
    const tip = `${st.name} (${h.ym})\nPBR：${h.pbr.toFixed(2)}x` + (h.per ? `\nPER：${h.per.toFixed(1)}x` : "") + (h.dy ? `\n官方殖利率：${h.dy.toFixed(2)}%` : "");
    hits += `<rect x="${(x - colW/2).toFixed(1)}" y="${padT}" width="${Math.max(5, colW).toFixed(1)}" height="${ch}" fill="transparent"
      onmousemove="showTip(event, ${JSON.stringify(tip)})" onmouseleave="hideTip()"/>`;
  });

  const lx = xAt(hist.length - 1).toFixed(1);
  return `
  <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:190px;">
    <line x1="${padL}" y1="${yEx}" x2="${W-padR}" y2="${yEx}" stroke="#f43f5e" stroke-dasharray="4,3" stroke-width="1.3"/>
    <text x="${padL-4}" y="${Number(yEx)+3}" text-anchor="end" fill="#f43f5e" font-size="9.5">${pv.expensive_x}x</text>
    <text x="${W-padR-2}" y="${Number(yEx)-3}" text-anchor="end" fill="#f43f5e" font-size="9">昂貴 85% (${pv.expensive_x}x)</text>

    <line x1="${padL}" y1="${yFa}" x2="${W-padR}" y2="${yFa}" stroke="#f59e0b" stroke-dasharray="5,3" stroke-width="1.3"/>
    <text x="${padL-4}" y="${Number(yFa)+3}" text-anchor="end" fill="#f59e0b" font-size="9.5">${pv.fair_x}x</text>
    <text x="${W-padR-2}" y="${Number(yFa)-3}" text-anchor="end" fill="#f59e0b" font-size="9">合理中位 (${pv.fair_x}x)</text>

    <line x1="${padL}" y1="${yCh}" x2="${W-padR}" y2="${yCh}" stroke="#10b981" stroke-dasharray="4,3" stroke-width="1.3"/>
    <text x="${padL-4}" y="${Number(yCh)+3}" text-anchor="end" fill="#10b981" font-size="9.5">${pv.cheap_x}x</text>
    <text x="${W-padR-2}" y="${Number(yCh)-3}" text-anchor="end" fill="#10b981" font-size="9">便宜 15% (${pv.cheap_x}x)</text>

    <polyline fill="none" stroke="var(--accent)" stroke-width="2.2" points="${pts}"/>
    <circle cx="${lx}" cy="${yNow}" r="5" fill="var(--accent)" stroke="#fff" stroke-width="2"/>
    ${xLabels}
    ${hits}
  </svg>`;
}

function renderFinMonthlyBbSvg(st) {
  const mbb = st.monthly_bollinger;
  if (!mbb || !mbb.history_24m || !mbb.history_24m.length) return "";
  const hist = mbb.history_24m;
  const W = 520, H = 205, padL = 44, padR = 14, padT = 16, padB = 24;
  const cw = W - padL - padR, ch = H - padT - padB;

  let minV = Infinity, maxV = -Infinity;
  hist.forEach(h => {
    minV = Math.min(minV, h.lower, h.low);
    maxV = Math.max(maxV, h.upper, h.high);
  });
  const padV = (maxV - minV) * 0.07;
  minV -= padV; maxV += padV;

  const xAt = i => padL + (hist.length === 1 ? cw / 2 : (i / (hist.length - 1)) * cw);
  const yAt = v => padT + ((maxV - v) / (maxV - minV)) * ch;

  const upPts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.upper).toFixed(1)}`);
  const loPts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.lower).toFixed(1)}`);
  const nearLoPts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.lower * 1.05).toFixed(1)}`);
  const midPts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.mid).toFixed(1)}`).join(" ");
  const closePts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.close).toFixed(1)}`).join(" ");

  const channelArea = `M ${upPts.join(" L ")} L ${loPts.slice().reverse().join(" L ")} Z`;
  const buyZoneArea = `M ${nearLoPts.join(" L ")} L ${loPts.slice().reverse().join(" L ")} Z`;

  let yGrid = "";
  for (let k = 0; k <= 4; k++) {
    const val = minV + (maxV - minV) * (k / 4);
    const y = yAt(val).toFixed(1);
    yGrid += `<line x1="${padL}" y1="${y}" x2="${W-padR}" y2="${y}" stroke="var(--chart-grid)"/>
              <text x="${padL-5}" y="${Number(y)+3}" text-anchor="end" fill="var(--text-dim)" font-size="9.5">${val.toFixed(0)}</text>`;
  }

  let wicks = "", hits = "", xLabels = "";
  const colW = cw / Math.max(1, hist.length);
  hist.forEach((h, i) => {
    const x = xAt(i);
    const cCol = h.close >= h.open ? "var(--bull)" : "var(--bear)";
    wicks += `<line x1="${x.toFixed(1)}" y1="${yAt(h.high).toFixed(1)}" x2="${x.toFixed(1)}" y2="${yAt(h.low).toFixed(1)}" stroke="${cCol}" stroke-width="2" opacity="0.7"/>`;
    if (i === 0 || i === hist.length - 1 || i % 6 === 0) {
      xLabels += `<text x="${x.toFixed(1)}" y="${H-5}" text-anchor="middle" fill="var(--text-dim)" font-size="9.5">${h.ym.slice(2)}</text>`;
    }
    const tip = `${st.name} 月K布林 (${h.ym})\n收盤：${fmtNum(h.close,2)}\n上緣(+2σ)：${fmtNum(h.upper,2)}\n中軌(20MA)：${fmtNum(h.mid,2)}\n下緣最佳買價(-2σ)：${fmtNum(h.lower,2)}\n%B：${h.pct_b.toFixed(1)}%`;
    hits += `<rect x="${(x - colW/2).toFixed(1)}" y="${padT}" width="${Math.max(5, colW).toFixed(1)}" height="${ch}" fill="transparent"
      onmousemove="showTip(event, ${JSON.stringify(tip)})" onmouseleave="hideTip()"/>`;
  });

  const last = hist[hist.length - 1];
  const lx = xAt(hist.length - 1).toFixed(1);
  const lyNow = yAt(st.price || last.close).toFixed(1);
  const lyLo = yAt(mbb.lower).toFixed(1);

  return `
  <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:205px;">
    ${yGrid}
    <path d="${channelArea}" fill="rgba(56, 189, 248, 0.08)"/>
    <path d="${buyZoneArea}" fill="rgba(16, 185, 129, 0.25)"/>
    <polyline fill="none" stroke="#f43f5e" stroke-width="1.3" stroke-dasharray="4,3" opacity="0.8" points="${upPts.join(" ")}"/>
    <polyline fill="none" stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="5,3" points="${midPts}"/>
    <polyline fill="none" stroke="#10b981" stroke-width="2.4" points="${loPts.join(" ")}"/>
    ${wicks}
    <polyline fill="none" stroke="var(--accent)" stroke-width="2.1" points="${closePts}"/>
    <circle cx="${lx}" cy="${lyNow}" r="4.8" fill="var(--accent)" stroke="#fff" stroke-width="2"/>
    <text x="${W-padR-2}" y="${Number(lyLo)-4}" text-anchor="end" fill="#10b981" font-size="9.5" font-weight="800">最佳買進下緣 ${fmtNum(mbb.lower,2)}</text>
    ${xLabels}
    ${hits}
  </svg>`;
}

function getFinComputed(st) {
  const yc = Math.max(0.5, parseFloat(document.getElementById("finYCheap")?.value) || 6.0) / 100.0;
  const yf = Math.max(0.5, parseFloat(document.getElementById("finYFair")?.value) || 5.0) / 100.0;
  const ye = Math.max(0.5, parseFloat(document.getElementById("finYExp")?.value) || 4.0) / 100.0;

  let baseDiv = st.dividends.latest_cash;
  let basisLabel = `${st.dividends.latest_year}現金股利`;
  if (finDivBasis === "avg5_cash") {
    baseDiv = st.dividends.avg5_cash;
    basisLabel = "5年均現金股利";
  } else if (finDivBasis === "avg5_total") {
    baseDiv = st.dividends.avg5_total;
    basisLabel = "5年均合計股利";
  }
  if (finCustomDivs[st.code] !== undefined) {
    baseDiv = finCustomDivs[st.code];
    basisLabel = "自訂預估股利";
  }

  const yCheap = baseDiv > 0 ? +(baseDiv / yc).toFixed(2) : 0;
  const yFair = baseDiv > 0 ? +(baseDiv / yf).toFixed(2) : 0;
  const yExp = baseDiv > 0 ? +(baseDiv / ye).toFixed(2) : 0;
  const curDy = (st.price > 0 && baseDiv > 0) ? +(baseDiv / st.price * 100).toFixed(2) : 0;
  const yZone = evalValZoneJS(st.price, yCheap, yFair, yExp);
  const pv = st.pbr_valuation;

  let synth = "合理偏高・等待回檔分批", synthSig = "neutral";
  if ((yZone.code === "cheap" || yZone.code === "fair_low") && (pv.zone.code === "cheap" || pv.zone.code === "fair_low")) {
    synth = "雙法同步偏低・具存股價值"; synthSig = "bull";
  } else if (yZone.code === "expensive" && pv.zone.code === "expensive") {
    synth = "雙法皆偏貴・不宜追高"; synthSig = "bear";
  } else if ((pv.zone.code === "cheap" || pv.zone.code === "fair_low") && (yZone.code === "fair_high" || yZone.code === "expensive")) {
    synth = "淨值比偏低・殖利率偏高價"; synthSig = "bull_warn";
  } else if ((yZone.code === "cheap" || yZone.code === "fair_low") && (pv.zone.code === "fair_high" || pv.zone.code === "expensive")) {
    synth = "殖利率佳・淨值比偏高"; synthSig = "bull_warn";
  }
  return { baseDiv, basisLabel, yc: yc*100, yf: yf*100, ye: ye*100, yCheap, yFair, yExp, curDy, yZone, pv, synth, synthSig };
}

function renderFinancialsPage() {
  if (!currentReport || !currentReport.financials_val) return;
  const fin = currentReport.financials_val;
  const stocks = fin.stocks || [];
  document.getElementById("finMeta").textContent =
    `來源：${fin.source}｜所有價格與殖利率／PBR 均即時連動計算`;

  // 1. Summary comparison table
  const sumRows = stocks.map(st => {
    const c = getFinComputed(st);
    const mbb = st.monthly_bollinger;
    const mbbLowerHtml = mbb
      ? `<span style="color:#10b981;font-weight:900;">${fmtNum(mbb.lower, 2)}</span><div style="font-size:0.69rem;color:var(--text-dim);">區間～${fmtNum(mbb.near_lower_hi,1)}</div>`
      : "—";
    const mbbMidHtml = mbb
      ? `${fmtNum(mbb.mid, 2)}<div style="font-size:0.69rem;color:var(--text-dim);">%B ${mbb.pct_b.toFixed(1)}%</div>`
      : "—";
    const mbbDistHtml = mbb
      ? `<span style="font-weight:800;color:${mbb.dist_lower_pct <= 5 ? '#10b981' : 'var(--text-muted)'};">${mbb.dist_lower_pct >= 0 ? '+' : ''}${mbb.dist_lower_pct.toFixed(1)}%</span>`
      : "—";
    const mbbBadgeHtml = mbb
      ? `<span class="pill sig-${esc(mbb.signal)}" style="font-size:0.72rem;padding:2px 7px;">${esc(mbb.verdict)}</span>`
      : "—";
    return `
      <tr>
        <td style="font-family:Consolas,monospace;font-weight:800;">${esc(st.code)}</td>
        <td style="font-weight:900;white-space:nowrap;">${esc(st.name)}</td>
        <td class="num-cell" style="font-weight:900;font-size:0.94rem;">${fmtNum(st.price, 2)}<div style="font-size:0.72rem;">${fmtPctCell(st.chg_1d)}</div></td>
        <td class="num-cell">${c.baseDiv.toFixed(2)} 元<div style="font-size:0.7rem;color:var(--accent);font-weight:700;">殖利率 ${c.curDy.toFixed(2)}%</div></td>
        <td class="num-cell" style="color:#10b981;font-weight:800;">${fmtNum(c.yCheap, 2)}</td>
        <td class="num-cell" style="color:#f59e0b;font-weight:800;">${fmtNum(c.yFair, 2)}</td>
        <td class="num-cell" style="color:#f43f5e;font-weight:800;">${fmtNum(c.yExp, 2)}</td>
        <td class="num-cell">${fmtNum(st.bvps, 2)}<div style="font-size:0.7rem;color:var(--accent);font-weight:700;">PBR ${st.live_pbr.toFixed(2)}x</div></td>
        <td class="num-cell" style="color:#10b981;font-weight:800;">${fmtNum(c.pv.cheap, 2)}<div style="font-size:0.69rem;color:var(--text-dim);">${c.pv.cheap_x}x</div></td>
        <td class="num-cell" style="color:#f59e0b;font-weight:800;">${fmtNum(c.pv.fair, 2)}<div style="font-size:0.69rem;color:var(--text-dim);">${c.pv.fair_x}x</div></td>
        <td class="num-cell" style="color:#f43f5e;font-weight:800;">${fmtNum(c.pv.expensive, 2)}<div style="font-size:0.69rem;color:var(--text-dim);">${c.pv.expensive_x}x</div></td>
        <td class="num-cell">${mbbLowerHtml}</td>
        <td class="num-cell">${mbbMidHtml}</td>
        <td class="num-cell">${mbbDistHtml}</td>
        <td>${mbbBadgeHtml}</td>
      </tr>`;
  }).join("");

  document.getElementById("finSummaryTableWrap").innerHTML = `
    <table>
      <thead>
        <tr>
          <th>代號</th><th>金控</th><th style="text-align:right;">即時現價</th>
          <th style="text-align:right;">基準股利/殖利率</th>
          <th style="text-align:right;">殖利率-便宜</th><th style="text-align:right;">殖利率-合理</th><th style="text-align:right;">殖利率-昂貴</th>
          <th style="text-align:right;">淨值 / PBR</th>
          <th style="text-align:right;">PBR-便宜</th><th style="text-align:right;">PBR-合理</th><th style="text-align:right;">PBR-昂貴</th>
          <th style="text-align:right;color:#10b981;">月布林下緣(最佳買價)</th>
          <th style="text-align:right;">月中軌(20MA)</th>
          <th style="text-align:right;">距下緣%</th>
          <th>月K布林買點判定</th>
        </tr>
      </thead>
      <tbody>${sumRows}</tbody>
    </table>`;

  // 2. 3 Deep-dive Cards
  document.getElementById("finCardsGrid").innerHTML = stocks.map(st => {
    const c = getFinComputed(st);
    const yPos = priceBarPosPct(st.price, c.yCheap, c.yExp);
    const pPos = priceBarPosPct(st.price, c.pv.cheap, c.pv.expensive);
    const divRows = (st.dividends.annual || []).slice().reverse().map(d => `
      <tr>
        <td>${d.year} 配發</td>
        <td style="font-weight:700;color:var(--accent);">${d.cash.toFixed(2)}</td>
        <td>${d.stock.toFixed(2)}</td>
        <td style="font-weight:700;">${d.total.toFixed(2)}</td>
      </tr>`).join("");
    const customVal = finCustomDivs[st.code] !== undefined ? finCustomDivs[st.code] : "";
    const maHtml = st.above_ma60 === true
      ? `<span class="ma-tag ma-above">站上季線 (${fmtNum(st.sma60,1)})</span>`
      : st.above_ma60 === false
      ? `<span class="ma-tag ma-below">跌破季線 (${fmtNum(st.sma60,1)})</span>` : "";

    return `
      <div class="fin-card">
        <div class="fin-card-head">
          <div>
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
              <span style="font-size:1.25rem;font-weight:900;">${esc(st.code)} ${esc(st.name)}</span>
              <span style="font-size:0.82rem;color:var(--text-muted);">${esc(st.tag)}</span>
              ${maHtml}
            </div>
            <div style="font-size:0.79rem;color:var(--text-dim);margin-top:4px;">${esc(st.note)}</div>
          </div>
          <div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;">
            <div style="text-align:right;">
              <div style="font-size:1.45rem;font-weight:900;font-family:Consolas,monospace;">${fmtNum(st.price, 2)} <span style="font-size:0.85rem;">${fmtPctCell(st.chg_1d)}</span></div>
              <div style="font-size:0.75rem;color:var(--text-muted);font-family:Consolas,monospace;">
                EPS ${st.eps_ttm ?? "—"} ｜ PE ${st.pe_ttm ?? "—"}x ｜ ROE ${st.roe_fq !== null ? st.roe_fq.toFixed(1) + "%" : "—"}
              </div>
            </div>
            <span class="pill sig-${esc(c.synthSig)}" style="font-size:0.84rem;padding:5px 12px;">${esc(c.synth)}</span>
          </div>
        </div>

        <div class="fin-body-grid">
          <div>
            <!-- Yield Valuation Box -->
            <div class="val-box">
              <div class="val-box-head">
                <span>💵 一、殖利率估價法（基準：${c.baseDiv.toFixed(2)} 元／${esc(c.basisLabel)}）</span>
                <span class="pill sig-${esc(c.yZone.signal)}" style="font-size:0.75rem;">${esc(c.yZone.label)}</span>
              </div>
              <div class="val-price-triple">
                <div class="vp-cell"><div class="t">便宜價 (${c.yc.toFixed(2).replace(/\.00$/,'')}%)</div><div class="p" style="color:#10b981;">${fmtNum(c.yCheap, 2)}</div><div class="s">現價差 ${c.yCheap ? ((st.price/c.yCheap - 1)*100).toFixed(1) : "—"}%</div></div>
                <div class="vp-cell"><div class="t">合理價 (${c.yf.toFixed(2).replace(/\.00$/,'')}%)</div><div class="p" style="color:#f59e0b;">${fmtNum(c.yFair, 2)}</div><div class="s">現價差 ${c.yFair ? ((st.price/c.yFair - 1)*100).toFixed(1) : "—"}%</div></div>
                <div class="vp-cell"><div class="t">昂貴價 (${c.ye.toFixed(2).replace(/\.00$/,'')}%)</div><div class="p" style="color:#f43f5e;">${fmtNum(c.yExp, 2)}</div><div class="s">即時殖利率 ${c.curDy.toFixed(2)}%</div></div>
              </div>
              <div class="val-track"><div class="val-needle" style="left:${yPos.toFixed(1)}%;" title="現價 ${st.price}"></div></div>
              <div class="val-tick-labels">
                <span>便宜 ${fmtNum(c.yCheap,1)}</span><span>合理 ${fmtNum(c.yFair,1)}</span><span>昂貴 ${fmtNum(c.yExp,1)}</span>
              </div>
              <div style="margin-top:10px;display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:0.78rem;color:var(--text-muted);">
                <span>🧮 自訂預估明年股利試算：</span>
                <input class="fin-input" type="number" step="0.1" placeholder="${st.dividends.latest_cash}" value="${customVal}" onchange="setFinCustomDiv('${esc(st.code)}', this.value)">
                <span>元（留空則恢復上方基準）</span>
              </div>
            </div>

            <!-- PBR Valuation Box -->
            <div class="val-box">
              <div class="val-box-head">
                <span>📘 二、股價淨值比 (PBR) 法（淨值 ${fmtNum(st.bvps, 2)} 元・目前 ${st.live_pbr.toFixed(2)}x）</span>
                <span class="pill sig-${esc(c.pv.zone.signal)}" style="font-size:0.75rem;">${esc(c.pv.zone.label)}</span>
              </div>
              <div class="val-price-triple">
                <div class="vp-cell"><div class="t">便宜價 (${c.pv.cheap_x}x)</div><div class="p" style="color:#10b981;">${fmtNum(c.pv.cheap, 2)}</div><div class="s">近5年 15% 低檔</div></div>
                <div class="vp-cell"><div class="t">合理價 (${c.pv.fair_x}x)</div><div class="p" style="color:#f59e0b;">${fmtNum(c.pv.fair, 2)}</div><div class="s">近5年 中位數</div></div>
                <div class="vp-cell"><div class="t">昂貴價 (${c.pv.expensive_x}x)</div><div class="p" style="color:#f43f5e;">${fmtNum(c.pv.expensive, 2)}</div><div class="s">近5年 85% 高檔</div></div>
              </div>
              <div class="val-track"><div class="val-needle" style="left:${pPos.toFixed(1)}%;" title="現價 ${st.price}"></div></div>
              <div class="val-tick-labels">
                <span>便宜 ${fmtNum(c.pv.cheap,1)} (${c.pv.cheap_x}x)</span>
                <span>合理 ${fmtNum(c.pv.fair,1)} (${c.pv.fair_x}x)</span>
                <span>昂貴 ${fmtNum(c.pv.expensive,1)} (${c.pv.expensive_x}x)</span>
              </div>
              <div style="margin-top:8px;font-size:0.76rem;color:var(--text-dim);">
                近 5 年 PBR 區間：最低 <b>${c.pv.min_5y}x</b> ～ 最高 <b>${c.pv.max_5y}x</b>（均值 ${c.pv.mean_5y}x）｜目前位居近 5 年第 <b>${c.pv.pct_rank}%</b> 百分位
              </div>
            </div>

            <!-- Monthly Bollinger Lower-Edge Optimal Buy Box -->
            ${st.monthly_bollinger ? (() => {
              const m = st.monthly_bollinger;
              const bbPos = Math.max(2, Math.min(98, m.pct_b));
              return `
              <div class="val-box" style="margin-bottom:0;border-color:rgba(16,185,129,0.4);">
                <div class="val-box-head">
                  <span>📉 三、月K布林通道法（接近下緣＝最佳買進價）</span>
                  <span class="pill sig-${esc(m.signal)}" style="font-size:0.74rem;">${esc(m.verdict)}</span>
                </div>
                <div class="val-price-triple">
                  <div class="vp-cell" style="border-color:rgba(16,185,129,0.5);background:rgba(16,185,129,0.08);">
                    <div class="t" style="color:#10b981;font-weight:800;">🎯 最佳買進價 (下緣 -2σ)</div>
                    <div class="p" style="color:#10b981;">${fmtNum(m.lower, 2)}</div>
                    <div class="s">接近區 ${fmtNum(m.lower,1)}～${fmtNum(m.near_lower_hi,1)}</div>
                  </div>
                  <div class="vp-cell">
                    <div class="t">分批觀察 (-1σ) / 中軌</div>
                    <div class="p" style="color:#f59e0b;">${fmtNum(m.minus1, 1)} / ${fmtNum(m.mid, 1)}</div>
                    <div class="s">距中軌 ${m.dist_mid_pct >= 0 ? "+" : ""}${m.dist_mid_pct}%</div>
                  </div>
                  <div class="vp-cell">
                    <div class="t">月布林上緣 (+2σ)</div>
                    <div class="p" style="color:#f43f5e;">${fmtNum(m.upper, 2)}</div>
                    <div class="s">現價距下緣 ${m.dist_lower_pct >= 0 ? "+" : ""}${m.dist_lower_pct}%</div>
                  </div>
                </div>
                <div class="val-track"><div class="val-needle" style="left:${bbPos.toFixed(1)}%;" title="月布林 %B = ${m.pct_b}%"></div></div>
                <div class="val-tick-labels">
                  <span style="color:#10b981;font-weight:700;">下緣最佳買點 ${fmtNum(m.lower,1)} (0%)</span>
                  <span>中軌 ${fmtNum(m.mid,1)} (50%)</span>
                  <span>上緣 ${fmtNum(m.upper,1)} (100%)</span>
                </div>
                <div style="margin-top:6px;font-size:0.75rem;color:var(--text-dim);">
                  目前月布林 <b>%B = ${m.pct_b.toFixed(1)}%</b>（越接近 0% 代表越貼近月布林下緣最佳長線買點）
                </div>
              </div>`;
            })() : ""}
          </div>

          <div>
            ${st.monthly_bollinger ? `
            <div class="val-box">
              <div class="val-box-head">
                <span>📊 近 24 個月月K布林通道（綠帶＝下緣最佳買進區）</span>
                <small style="font-weight:500;color:var(--text-dim);">20MA ± 2σ</small>
              </div>
              ${renderFinMonthlyBbSvg(st)}
            </div>` : ""}
            <div class="val-box">
              <div class="val-box-head"><span>📈 近 5 年股價淨值比 (PBR) 歷史區間圖</span><small style="font-weight:500;color:var(--text-dim);">滑鼠移上檢視各月 PBR</small></div>
              ${renderPbrHistorySvg(st)}
            </div>
            <div class="val-box" style="margin-bottom:0;">
              <div class="val-box-head">
                <span>📅 近 5 年官方配息紀錄</span>
                <small style="font-weight:600;color:var(--text-muted);">5年均現金 ${st.dividends.avg5_cash.toFixed(2)} 元｜5年均合計 ${st.dividends.avg5_total.toFixed(2)} 元</small>
              </div>
              <table class="div-mini-tbl">
                <thead><tr><th>配發年度</th><th>現金股利</th><th>股票股利</th><th>合計股利</th></tr></thead>
                <tbody>${divRows}</tbody>
              </table>
            </div>
          </div>
        </div>
      </div>`;
  }).join("");
}

function copyFinancialsTSV() {
  if (!currentReport || !currentReport.financials_val) return;
  const header = [
    "代號","名稱","現價","基準股利","即時殖利率",
    "殖利率-便宜價","殖利率-合理價","殖利率-昂貴價","殖利率位階",
    "普通股淨值","目前PBR","PBR-便宜價","PBR-合理價","PBR-昂貴價","PBR位階",
    "月布林下緣(最佳買價)","月中軌(20MA)","月上軌","距下緣%","月布林%B","月K買點判定"
  ].join("\t");
  const lines = [header];
  currentReport.financials_val.stocks.forEach(st => {
    const c = getFinComputed(st);
    const m = st.monthly_bollinger || {};
    lines.push([
      st.code, st.name, st.price, c.baseDiv.toFixed(2), c.curDy.toFixed(2) + "%",
      c.yCheap, c.yFair, c.yExp, c.yZone.label,
      st.bvps, st.live_pbr.toFixed(2) + "x", c.pv.cheap, c.pv.fair, c.pv.expensive, c.pv.zone.label,
      m.lower ?? "", m.mid ?? "", m.upper ?? "",
      m.dist_lower_pct !== undefined && m.dist_lower_pct !== null ? m.dist_lower_pct + "%" : "",
      m.pct_b !== undefined && m.pct_b !== null ? m.pct_b + "%" : "",
      m.verdict ?? ""
    ].join("\t"));
  });
  const text = lines.join("\n");
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => {
      showToast("已複製富邦／國泰／中信金雙重估價表！可直接貼上 Excel");
    }).catch(() => fallbackCopy(text, "已複製金融股估價表！可直接貼上 Excel"));
  } else {
    fallbackCopy(text, "已複製金融股估價表！可直接貼上 Excel");
  }
}

function switchBcRange(rng) {
  activeBcRange = rng;
  document.getElementById("bcRange5y").classList.toggle("active", rng === "5y");
  document.getElementById("bcRange10y").classList.toggle("active", rng === "10y");
  if (currentReport && currentReport.business_cycle) {
    renderBusinessCycleChart(currentReport.business_cycle);
  }
}

function renderBusinessCycle(bc) {
  document.getElementById("businessCycleSection").style.display = "block";
  document.getElementById("bcMeta").textContent =
    `最新月份：${bc.latest_ym}（公告日 ${bc.published_date || "—"}）｜下次國發會公布：${bc.next_release || "—"}`;

  const momStr = bc.mom_diff > 0 ? `+${bc.mom_diff}` : `${bc.mom_diff}`;
  const momCol = bc.mom_diff > 0 ? "var(--bull)" : bc.mom_diff < 0 ? "var(--bear)" : "var(--text-muted)";

  document.getElementById("bcLightCard").innerHTML = `
    <div class="bc-orb" style="background:${esc(bc.light_color)};box-shadow:0 0 22px ${esc(bc.light_color)}66;">
      <span>${bc.score}</span>
      <span style="font-size:0.62rem;font-weight:700;opacity:0.9;">分</span>
    </div>
    <div>
      <div style="font-size:1.18rem;font-weight:900;color:${esc(bc.light_color)};">${esc(bc.light_name)}（${esc(bc.light_desc)}）</div>
      <div style="font-size:0.84rem;color:var(--text);margin-top:3px;">
        最新 <b>${esc(bc.latest_ym)}</b>｜較上月 <b style="color:${momCol};">${momStr} 分</b>
      </div>
      <div style="font-size:0.78rem;color:var(--text-muted);margin-top:2px;">
        已連續 <b>${bc.streak_months} 個月</b> 亮${esc(bc.light_name)}（上月 ${bc.prev_score} 分）
      </div>
    </div>`;

  document.getElementById("bcReversalBox").innerHTML = `
    <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;">
      <span style="font-size:0.82rem;font-weight:700;color:var(--text-muted);">高低檔反轉綜合判定</span>
      <span class="pill sig-${esc(bc.reversal_signal)}" style="font-size:0.88rem;padding:5px 12px;">${esc(bc.reversal_verdict)}</span>
    </div>
    <div style="font-size:0.85rem;color:var(--text);line-height:1.6;">${esc(bc.reversal_detail)}</div>`;

  const ld = bc.leading || {};
  const leadTxt = ld.val !== null && ld.val !== undefined
    ? `${fmtNum(ld.val, 2)}`
    : "—";
  const leadSub = ld.mom !== null && ld.mom !== undefined
    ? `${ld.dir === "up" ? "連升" : ld.dir === "down" ? "連跌" : "持平"} ${ld.streak || 0} 月（月 ${ld.mom >= 0 ? "+" : ""}${ld.mom}）`
    : "不含趨勢指數";

  document.getElementById("bcStatsRow").innerHTML = `
    <div class="stat-tile"><div class="lbl">最新分數 / 3月均線</div><div class="val" style="color:${esc(bc.light_color)};">${bc.score} / ${bc.ma3.toFixed(1)}</div><div class="sub">${bc.score >= bc.ma3 ? "高於 3 月均線" : "低於 3 月均線"}</div></div>
    <div class="stat-tile"><div class="lbl">6 月均線 / 近12月區間</div><div class="val">${bc.ma6.toFixed(1)} 分</div><div class="sub">高點 ${bc.peak_12m} 分 / 低點 ${bc.trough_12m} 分</div></div>
    <div class="stat-tile"><div class="lbl">領先指標(不含趨勢)</div><div class="val" style="color:${ld.dir === "up" ? "var(--bull)" : ld.dir === "down" ? "var(--bear)" : "var(--text)"};">${leadTxt}</div><div class="sub">${esc(leadSub)}</div></div>
    <div class="stat-tile"><div class="lbl">連續同燈號月數</div><div class="val">${bc.streak_months} 個月</div><div class="sub">下次公布：${esc((bc.next_release || "—").slice(0, 10))}</div></div>`;

  renderBusinessCycleChart(bc);

  document.getElementById("bcSubGrid").innerHTML = (bc.sub_indicators || []).map(s => {
    const diffStr = s.diff > 0 ? `▲+${s.diff}` : s.diff < 0 ? `▼${s.diff}` : "—";
    const diffCol = s.diff > 0 ? "var(--bull)" : s.diff < 0 ? "var(--bear)" : "var(--text-dim)";
    return `
      <div class="bc-sub-item">
        <div style="display:flex;align-items:center;gap:7px;min-width:0;">
          <span class="bc-dot" style="background:${esc(s.color)};"></span>
          <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${esc(s.name)}">${esc(s.name)}</span>
        </div>
        <div style="font-family:Consolas,monospace;font-weight:700;white-space:nowrap;font-size:0.76rem;">
          <span style="color:${esc(s.color)};">${esc(s.light)}</span>
          <span style="color:${diffCol};margin-left:4px;">${diffStr}</span>
        </div>
      </div>`;
  }).join("");
}

function renderBusinessCycleChart(bc) {
  const hist = activeBcRange === "10y" ? (bc.history_120m || []) : (bc.history_60m || []);
  if (!hist.length) return;
  const W = 980, H = 250, padL = 44, padR = 20, padT = 16, padB = 28;
  const cw = W - padL - padR, ch = H - padT - padB;
  const minV = 5, maxV = 45;
  const xAt = i => padL + (hist.length === 1 ? cw / 2 : (i / (hist.length - 1)) * cw);
  const yAt = v => padT + ((maxV - Math.max(minV, Math.min(maxV, v))) / (maxV - minV)) * ch;

  // 5-color official score zones
  const bands = [
    { lo: 38, hi: 45, col: "rgba(239, 68, 68, 0.10)" },
    { lo: 32, hi: 38, col: "rgba(249, 115, 22, 0.08)" },
    { lo: 23, hi: 32, col: "rgba(34, 197, 94, 0.06)" },
    { lo: 17, hi: 23, col: "rgba(234, 179, 8, 0.08)" },
    { lo: 9,  hi: 17, col: "rgba(59, 130, 246, 0.10)" },
  ];
  const bandsSvg = bands.map(b => {
    const yTop = yAt(b.hi), yBot = yAt(b.lo);
    return `<rect x="${padL}" y="${yTop.toFixed(1)}" width="${cw}" height="${(yBot - yTop).toFixed(1)}" fill="${b.col}"/>`;
  }).join("");

  const yTicks = [9, 17, 23, 32, 38, 45];
  const yGrid = yTicks.map(v => {
    const y = yAt(v).toFixed(1);
    return `<line x1="${padL}" y1="${y}" x2="${W-padR}" y2="${y}" stroke="var(--chart-grid)" stroke-dasharray="${v===38||v===17 ? '4,3' : '0'}"/>
            <text x="${padL-6}" y="${Number(y)+3}" text-anchor="end" fill="var(--text-dim)" font-size="10">${v}</text>`;
  }).join("");

  const linePts = hist.map((h, i) => `${xAt(i).toFixed(1)},${yAt(h.score).toFixed(1)}`).join(" ");
  const showDots = activeBcRange === "5y";
  let dotsSvg = "", xLabels = "", hits = "";
  const colW = cw / Math.max(1, hist.length);
  const labelStep = activeBcRange === "10y" ? 12 : 6;

  hist.forEach((h, i) => {
    const x = xAt(i), y = yAt(h.score);
    if (showDots) {
      dotsSvg += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.4" fill="${h.color}" stroke="var(--bg-card)" stroke-width="1"/>`;
    }
    if (i === 0 || i === hist.length - 1 || i % labelStep === 0) {
      xLabels += `<text x="${x.toFixed(1)}" y="${H-6}" text-anchor="middle" fill="var(--text-dim)" font-size="10">${h.ym}</text>`;
    }
    const tip = `台灣景氣對策信號 (${h.ym})\n分數：${h.score} 分\n燈號：${h.light}`;
    hits += `<rect x="${(x - colW/2).toFixed(1)}" y="${padT}" width="${Math.max(6, colW).toFixed(1)}" height="${ch}" fill="transparent"
      onmousemove="showTip(event, ${JSON.stringify(tip)})" onmouseleave="hideTip()"/>`;
  });

  const last = hist[hist.length - 1];
  const lx = xAt(hist.length - 1).toFixed(1), ly = yAt(last.score).toFixed(1);

  document.getElementById("bcChartWrap").innerHTML = `
  <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:100%;">
    ${bandsSvg}
    ${yGrid}
    <polyline fill="none" stroke="var(--accent)" stroke-width="2.4" points="${linePts}"/>
    ${dotsSvg}
    <circle cx="${lx}" cy="${ly}" r="6" fill="${last.color}" stroke="#fff" stroke-width="2"/>
    <text x="${Number(lx)-8}" y="${Number(ly)-10}" text-anchor="end" fill="${last.color}" font-size="12" font-weight="900">${last.score}分(${last.light})</text>
    ${xLabels}
    ${hits}
  </svg>`;
}

function switchSectorView(view) {
  activeSectorView = view;
  document.getElementById("svTabRank").classList.toggle("active", view === "rank");
  document.getElementById("svTabLeaders").classList.toggle("active", view === "leaders");
  document.getElementById("svTabRadar").classList.toggle("active", view === "radar");
  document.getElementById("sectorRankPanel").style.display = view === "rank" ? "block" : "none";
  document.getElementById("sectorLeadersPanel").style.display = view === "leaders" ? "block" : "none";
  document.getElementById("sectorRadarPanel").style.display = view === "radar" ? "block" : "none";
  document.getElementById("sectorSortKey").style.display = view === "rank" ? "inline-block" : "none";
}

function renderSectorsSection(sec) {
  document.getElementById("sectorsSection").style.display = "block";
  const ymTxt = sec.rev_ym ? `｜官方月營收：${sec.rev_ym}` : "";
  document.getElementById("sectorsMeta").textContent =
    `共統計 ${sec.sector_count} 大官方類股（${sec.stock_count} 檔上市櫃個股）${ymTxt}｜紅漲綠跌`;
  renderSectorRankTable();
  renderSectorLeadersPanel(sec);
  renderSectorRadarPanel(sec);
  switchSectorView(activeSectorView);
}

function renderSectorRankTable() {
  if (!currentReport || !currentReport.sectors_analysis) return;
  const key = document.getElementById("sectorSortKey").value;
  const list = [...currentReport.sectors_analysis.sectors_rank].sort((a, b) => {
    const av = a[key], bv = b[key];
    if (av === null || av === undefined) return 1;
    if (bv === null || bv === undefined) return -1;
    return bv - av;
  });
  const maxAbs = Math.max(10, ...list.map(x => Math.abs(x[key] || 0)));

  const rowsHtml = list.map((s, idx) => {
    const val = s[key] ?? 0;
    const barW = Math.min(100, Math.abs(val) / maxAbs * 100);
    const barCol = key === "above60_pct"
      ? (val >= 50 ? "var(--bull)" : val >= 25 ? "var(--warn)" : "var(--bear)")
      : (val >= 0 ? "var(--bull)" : "var(--bear)");
    const moversHtml = (s.top_movers || []).map(m =>
      `<span class="mover-chip">${esc(m.name)} <span style="color:var(--text-dim);font-family:monospace;">${esc(m.code)}</span> ${fmtPctCell(m.chg_1m)}</span>`
    ).join("");
    return `
      <tr>
        <td class="col-no">${idx + 1}</td>
        <td style="font-weight:800;white-space:nowrap;">${esc(s.industry)} <span style="font-size:0.74rem;color:var(--text-dim);font-weight:500;">(${s.count})</span></td>
        <td>
          <div class="sector-bar-wrap">
            <div class="sector-bar-track"><div class="sector-bar-fill" style="width:${barW.toFixed(1)}%;background:${barCol};"></div></div>
          </div>
        </td>
        <td class="num-cell">${fmtPctCell(s.w_1d)}</td>
        <td class="num-cell">${fmtPctCell(s.w_1w)}</td>
        <td class="num-cell">${fmtPctCell(s.w_1m)}</td>
        <td class="num-cell">${fmtPctCell(s.w_3m)}</td>
        <td class="num-cell">${fmtPctCell(s.avg_1m)}</td>
        <td class="num-cell" style="font-weight:700;color:${s.above60_pct >= 40 ? "var(--bull)" : s.above60_pct >= 20 ? "var(--warn)" : "var(--bear)"};">${s.above60_pct.toFixed(1)}%</td>
        <td style="min-width:250px;">${moversHtml}</td>
      </tr>`;
  }).join("");

  document.getElementById("sectorRankPanel").innerHTML = `
    <div style="margin-bottom:10px;font-size:0.83rem;color:var(--text-muted);">
      💡 提示：點擊上方「<b>👑 細分 7 大最新概念股與龍頭</b>」可查看強勢類股背後細分出的最新概念股與龍頭名單，或點「<b>⚡ 全市場中大型動能飆股雷達</b>」追蹤市值 ≥ 150 億最新起漲黑馬。
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th class="col-no">#</th>
            <th>官方類股 (檔數)</th>
            <th>強弱視覺條</th>
            <th style="text-align:right;">1日%</th>
            <th style="text-align:right;">近1週%</th>
            <th style="text-align:right;">近1月%</th>
            <th style="text-align:right;">近3月%</th>
            <th style="text-align:right;">1月均幅</th>
            <th style="text-align:right;">站上季線</th>
            <th>類股近 1 月領漲代表（市值≥50億）</th>
          </tr>
        </thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    </div>`;
}

function renderSectorLeadersPanel(sec) {
  const groups = sec.concept_groups || [];
  const revYm = sec.rev_ym ? ` (${sec.rev_ym})` : "";
  const revMonthShort = sec.rev_ym ? sec.rev_ym.slice(5) + "月" : "";
  document.getElementById("sectorLeadersPanel").innerHTML = groups.map((g, gi) => {
    const rows = (g.leaders || []).map(ld => {
      const maHtml = ld.above_ma60 === true
        ? `<span class="ma-tag ma-above">站上</span>`
        : ld.above_ma60 === false
        ? `<span class="ma-tag ma-below">跌破</span>`
        : "—";
      return `
        <tr>
          <td><span class="leader-badge ${ld.is_king ? "leader-king" : "leader-rocket"}">${esc(ld.badge)}</span></td>
          <td style="font-family:Consolas,monospace;font-weight:800;">${esc(ld.code)}</td>
          <td style="font-weight:800;white-space:nowrap;">${esc(ld.name)}</td>
          <td style="font-size:0.8rem;color:var(--text-muted);min-width:170px;">${esc(ld.role)}</td>
          <td class="num-cell">${ld.mc_yi !== null ? fmtNum(ld.mc_yi, 0) + "億" : "—"}</td>
          <td class="num-cell" style="font-weight:700;">${ld.close !== null ? fmtNum(ld.close, ld.close >= 1000 ? 0 : 1) : "—"}</td>
          <td class="num-cell">${fmtPctCell(ld.chg_1w)}</td>
          <td class="num-cell">${fmtPctCell(ld.chg_1m)}</td>
          <td class="num-cell">${fmtPctCell(ld.chg_3m)}</td>
          <td style="text-align:center;">${maHtml}</td>
          <td class="num-cell">${fmtPctCell(ld.rev_mom)}</td>
          <td class="num-cell">${fmtPctCell(ld.rev_yoy_m)}</td>
          <td class="num-cell">${fmtPctCell(ld.rev_cum_yoy)}</td>
          <td class="num-cell">${ld.eps !== null ? ld.eps.toFixed(2) : "—"}</td>
          <td class="num-cell">${ld.pe !== null && ld.pe > 0 ? ld.pe.toFixed(1) + "x" : "—"}</td>
          <td class="num-cell">${ld.roe !== null && ld.roe !== undefined ? `<span class="${ld.roe >= 15 ? 'chg-up' : ld.roe < 0 ? 'chg-dn' : ''}">${ld.roe.toFixed(1)}%</span>` : "—"}</td>
          <td class="num-cell">${ld.roe_q !== null && ld.roe_q !== undefined ? `<span class="${ld.roe_q >= 4 ? 'chg-up' : ld.roe_q < 0 ? 'chg-dn' : ''}">${ld.roe_q.toFixed(1)}%</span>` : "—"}</td>
          <td class="num-cell">${ld.div_yield !== null && ld.div_yield !== undefined ? `<span style="color:${ld.div_yield >= 4 ? 'var(--bull)' : 'var(--accent)'};font-weight:${ld.div_yield >= 4 ? '800' : '600'};">${ld.div_yield.toFixed(2)}%</span>` : "—"}</td>
        </tr>`;
    }).join("");
    return `
      <div class="theme-block">
        <div class="theme-block-head">
          <div class="theme-block-title">${gi + 1}. ${esc(g.icon)} ${esc(g.title)}</div>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
            <span style="font-size:0.78rem;color:var(--text-muted);">所屬類股：${esc(g.sectors)}</span>
            <span class="pill sig-${esc(g.tone)}">${esc(g.status)}｜1週均 ${fmtPctCell(g.avg_1w)} / 1月均 ${fmtPctCell(g.avg_1m)}</span>
          </div>
        </div>
        <div class="theme-thesis">${esc(g.thesis)}</div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>龍頭／指標角色</th><th>代號</th><th>名稱</th><th>核心護城河</th>
                <th style="text-align:right;">市值</th><th style="text-align:right;">收盤</th>
                <th style="text-align:right;">近1週%</th><th style="text-align:right;">近1月%</th>
                <th style="text-align:right;">近3月%</th><th style="text-align:center;">季線</th>
                <th style="text-align:right;" title="官方單月營收月增率${esc(revYm)}">${esc(revMonthShort)}月增(MoM)</th>
                <th style="text-align:right;" title="官方單月營收年增率${esc(revYm)}">單月年增(YoY)</th>
                <th style="text-align:right;" title="官方今年累計營收年增率${esc(revYm)}">月累計年增</th>
                <th style="text-align:right;">EPS</th>
                <th style="text-align:right;">P/E</th>
                <th style="text-align:right;">近四季ROE</th>
                <th style="text-align:right;" title="最新單季 ROE (未年化：單季EPS ÷ 每股淨值)">最新一季ROE</th>
                <th style="text-align:right;">殖利率</th>
              </tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      </div>`;
  }).join("");
}

function switchRadarPeriod(p) {
  activeRadarPeriod = p;
  if (currentReport && currentReport.sectors_analysis) {
    renderSectorRadarPanel(currentReport.sectors_analysis);
  }
}

function renderSectorRadarPanel(sec) {
  const arr = activeRadarPeriod === "1w" ? (sec.top_breakout_1w || []) : (sec.top_breakout_1m || []);
  const revYm = sec.rev_ym ? `｜官方月營收 ${sec.rev_ym}` : "";
  const rows = arr.map((s, idx) => {
    const maHtml = s.above_ma60 === true
      ? `<span class="ma-tag ma-above">站上</span>`
      : `<span class="ma-tag ma-below">跌破</span>`;
    return `
      <tr>
        <td class="col-no">${idx + 1}</td>
        <td style="font-family:Consolas,monospace;font-weight:800;">${esc(s.code)}</td>
        <td style="font-weight:800;white-space:nowrap;">${esc(s.name)}</td>
        <td style="font-size:0.8rem;color:var(--accent);white-space:nowrap;">${esc(s.industry)}</td>
        <td class="num-cell">${s.mc_yi !== null ? fmtNum(s.mc_yi, 0) + "億" : "—"}</td>
        <td class="num-cell" style="font-weight:700;">${s.close !== null ? fmtNum(s.close, s.close >= 1000 ? 0 : 1) : "—"}</td>
        <td class="num-cell">${fmtPctCell(s.chg_1d)}</td>
        <td class="num-cell">${fmtPctCell(s.chg_1w)}</td>
        <td class="num-cell">${fmtPctCell(s.chg_1m)}</td>
        <td class="num-cell">${fmtPctCell(s.chg_3m)}</td>
        <td style="text-align:center;">${maHtml}</td>
        <td class="num-cell">${fmtPctCell(s.rev_mom)}</td>
        <td class="num-cell">${fmtPctCell(s.rev_yoy_m)}</td>
        <td class="num-cell">${fmtPctCell(s.rev_cum_yoy)}</td>
        <td class="num-cell">${s.eps !== null ? s.eps.toFixed(2) : "—"}</td>
        <td class="num-cell">${s.roe !== null && s.roe !== undefined ? `<span class="${s.roe >= 15 ? 'chg-up' : s.roe < 0 ? 'chg-dn' : ''}">${s.roe.toFixed(1)}%</span>` : "—"}</td>
        <td class="num-cell">${s.roe_q !== null && s.roe_q !== undefined ? `<span class="${s.roe_q >= 4 ? 'chg-up' : s.roe_q < 0 ? 'chg-dn' : ''}">${s.roe_q.toFixed(1)}%</span>` : "—"}</td>
        <td class="num-cell">${s.div_yield !== null && s.div_yield !== undefined ? `${s.div_yield.toFixed(2)}%` : "—"}</td>
      </tr>`;
  }).join("");

  document.getElementById("sectorRadarPanel").innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px;">
      <div style="font-size:0.84rem;color:var(--text-muted);">
        自動掃描全市場 <b>市值 ≥ 150 億元</b> 中大型股，動態偵測資金最新湧入的新概念領漲股${esc(revYm)}：
      </div>
      <div class="tab-pills">
        <button class="tab-pill ${activeRadarPeriod === "1m" ? "active" : ""}" onclick="switchRadarPeriod('1m')">近 1 月最強 Top 12</button>
        <button class="tab-pill ${activeRadarPeriod === "1w" ? "active" : ""}" onclick="switchRadarPeriod('1w')">近 1 週急拉 Top 12</button>
      </div>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th class="col-no">#</th><th>代號</th><th>名稱</th><th>官方類股</th>
            <th style="text-align:right;">市值</th><th style="text-align:right;">收盤</th>
            <th style="text-align:right;">1日%</th><th style="text-align:right;">近1週%</th>
            <th style="text-align:right;">近1月%</th><th style="text-align:right;">近3月%</th>
            <th style="text-align:center;">季線</th>
            <th style="text-align:right;">月增(MoM)</th>
            <th style="text-align:right;">單月年增(YoY)</th>
            <th style="text-align:right;">月累計年增</th>
            <th style="text-align:right;">EPS</th>
            <th style="text-align:right;">近四季ROE</th>
            <th style="text-align:right;" title="最新單季 ROE (未年化：單季EPS ÷ 每股淨值)">最新一季ROE</th>
            <th style="text-align:right;">殖利率</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>`;
}

function copySectorLeadersTSV() {
  if (!currentReport || !currentReport.sectors_analysis) return;
  const header = ["新概念主題","所屬類股","角色定位","代號","名稱","市值(億)","收盤","近1週%","近1月%","近3月%","月營收期別","月增(MoM)%","單月年增(YoY)%","月累計年增%","EPS","P/E","近四季ROE%","最新一季ROE%","殖利率%"].join("\t");
  const lines = [header];
  (currentReport.sectors_analysis.concept_groups || []).forEach(g => {
    (g.leaders || []).forEach(ld => {
      lines.push([
        g.title, g.sectors, ld.badge, ld.code, ld.name, ld.mc_yi ?? "", ld.close ?? "",
        ld.chg_1w !== null ? ld.chg_1w + "%" : "",
        ld.chg_1m !== null ? ld.chg_1m + "%" : "",
        ld.chg_3m !== null ? ld.chg_3m + "%" : "",
        ld.rev_ym ?? "",
        ld.rev_mom !== null && ld.rev_mom !== undefined ? ld.rev_mom + "%" : "",
        ld.rev_yoy_m !== null && ld.rev_yoy_m !== undefined ? ld.rev_yoy_m + "%" : "",
        ld.rev_cum_yoy !== null && ld.rev_cum_yoy !== undefined ? ld.rev_cum_yoy + "%" : "",
        ld.eps ?? "", ld.pe ?? "",
        ld.roe !== null && ld.roe !== undefined ? ld.roe + "%" : "",
        ld.roe_q !== null && ld.roe_q !== undefined ? ld.roe_q + "%" : "",
        ld.div_yield !== null && ld.div_yield !== undefined ? ld.div_yield + "%" : ""
      ].join("\t"));
    });
  });
  const text = lines.join("\n");
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => {
      showToast("已複製 7 大新概念龍頭股清單！可直接貼上 Excel");
    }).catch(() => fallbackCopy(text));
  } else {
    fallbackCopy(text);
  }
}

function fmtPctCell(v) {
  if (v === null || v === undefined || isNaN(v)) return `<span class="chg-flat">—</span>`;
  const cls = v > 0 ? "chg-up" : v < 0 ? "chg-dn" : "chg-flat";
  const sign = v > 0 ? "+" : "";
  return `<span class="${cls}">${sign}${Number(v).toFixed(1)}%</span>`;
}

function renderConceptsSection(concepts) {
  document.getElementById("conceptsSection").style.display = "block";
  document.getElementById("conceptsMeta").textContent =
    `${concepts.theme_count} 大主題｜${concepts.us_count} 檔美股有基本面概念股 × ${concepts.tw_count} 檔台股關聯股｜紅漲綠跌`;

  // 1. 6-Theme overview cards
  document.getElementById("conceptSummaryGrid").innerHTML = concepts.themes.map(th => {
    const isAct = activeConceptTheme === th.id;
    return `
    <div class="theme-mini ${isAct ? "active" : ""}" onclick="selectConceptTheme('${esc(th.id)}', true)">
      <div class="theme-mini-head">
        <div class="theme-mini-title">${esc(th.icon)} ${esc(th.title)}</div>
        <span class="pill sig-${esc(th.linkage_tone)}" style="font-size:0.74rem;padding:2px 8px;">${esc(th.linkage)}</span>
      </div>
      <div class="theme-perf-grid">
        <div class="theme-perf-hdr" style="text-align:left;">市場均幅</div>
        <div class="theme-perf-hdr">近1週</div>
        <div class="theme-perf-hdr">近1月</div>
        <div class="theme-perf-hdr">近3月</div>
        <div class="theme-perf-hdr">近6月</div>

        <div style="color:var(--text-muted);font-weight:700;">🇺🇸 美股</div>
        <div class="theme-perf-val">${fmtPctCell(th.us_avg["1w"])}</div>
        <div class="theme-perf-val">${fmtPctCell(th.us_avg["1m"])}</div>
        <div class="theme-perf-val">${fmtPctCell(th.us_avg["3m"])}</div>
        <div class="theme-perf-val">${fmtPctCell(th.us_avg["6m"])}</div>

        <div style="color:var(--accent);font-weight:700;">🇹🇼 台鏈</div>
        <div class="theme-perf-val">${fmtPctCell(th.tw_avg["1w"])}</div>
        <div class="theme-perf-val">${fmtPctCell(th.tw_avg["1m"])}</div>
        <div class="theme-perf-val">${fmtPctCell(th.tw_avg["3m"])}</div>
        <div class="theme-perf-val">${fmtPctCell(th.tw_avg["6m"])}</div>
      </div>
      <div style="margin-top:8px;font-size:0.75rem;color:var(--text-dim);display:flex;justify-content:space-between;align-items:center;gap:6px;">
        <span>台鏈站上季線：<b>${th.tw_avg.above_ma60_count} / ${th.tw_avg.total_count}</b> 檔</span>
        <span class="theme-mini-cta">${isAct ? "✓ 檢視中・跳至明細 ↓" : "點擊檢視明細 ↓"}</span>
      </div>
    </div>`;
  }).join("");

  // 2. Top 5 Strongest & Weakest Taiwan stocks (1M)
  const renderRankList = (arr) => arr.map((s, idx) => `
    <div class="rank-row">
      <div>
        <b>${idx + 1}. ${esc(s.name)}</b> <span style="color:var(--text-dim);font-family:monospace;">${esc(s.symbol)}</span>
        <span style="font-size:0.73rem;color:var(--text-muted);margin-left:4px;">(${esc(s.theme_title.split("／")[0])})</span>
      </div>
      <div style="display:flex;gap:10px;font-family:Consolas,monospace;font-size:0.8rem;align-items:center;">
        <span>1週 ${fmtPctCell(s.chg_1w)}</span>
        <span>1月 ${fmtPctCell(s.chg_1m)}</span>
        <span style="color:var(--text-muted);">YoY ${s.rev_yoy_ttm !== null ? (s.rev_yoy_ttm > 0 ? "+" : "") + s.rev_yoy_ttm.toFixed(0) + "%" : "—"}</span>
        <span style="color:var(--text-dim);">PE ${s.pe_ttm !== null ? s.pe_ttm.toFixed(1) : "—"}</span>
      </div>
    </div>`).join("");

  document.getElementById("conceptRankPair").innerHTML = `
    <div class="rank-box">
      <div class="rank-box-title" style="color:var(--bull);">🔥 台股關聯股：近 1 月最抗跌／強勢 Top 5</div>
      ${renderRankList(concepts.tw_strongest_1m || [])}
    </div>
    <div class="rank-box">
      <div class="rank-box-title" style="color:var(--bear);">📉 台股關聯股：近 1 月回檔最深（基本面超跌觀察）Top 5</div>
      ${renderRankList(concepts.tw_weakest_1m || [])}
    </div>`;

  // 3. Filter tabs
  const tabs = [{ id: "all", label: "全部 6 大主題" }].concat(
    concepts.themes.map(th => ({ id: th.id, label: `${th.icon} ${th.title.split("／")[0]}` }))
  );
  document.getElementById("conceptTabs").innerHTML = tabs.map(t => `
    <button class="tab-pill ${activeConceptTheme === t.id ? "active" : ""}" onclick="selectConceptTheme('${esc(t.id)}', false)">${esc(t.label)}</button>
  `).join("");

  renderConceptsDetail();
}

function scrollToConceptOverview() {
  const sec = document.getElementById("conceptsSection");
  if (sec) sec.scrollIntoView({ behavior: "smooth", block: "start" });
}

function selectConceptTheme(themeId, scrollToDetail = false) {
  activeConceptTheme = themeId;
  if (scrollToDetail) {
    const sortEl = document.getElementById("conceptSort");
    if (sortEl) sortEl.value = "theme";
  }
  if (currentReport && currentReport.concepts) {
    renderConceptsSection(currentReport.concepts);
    if (scrollToDetail) {
      requestAnimationFrame(() => {
        const anchor = document.getElementById("conceptControlsAnchor") || document.getElementById("conceptsDetailWrap");
        if (anchor) {
          anchor.scrollIntoView({ behavior: "smooth", block: "start" });
        }
        const firstBlock = document.querySelector("#conceptsDetailWrap .theme-block");
        if (firstBlock) {
          firstBlock.classList.remove("flash-focus");
          void firstBlock.offsetWidth;
          firstBlock.classList.add("flash-focus");
        }
      });
      const matched = currentReport.concepts.themes.find(t => t.id === themeId);
      if (matched) showToast(`已展開「${matched.icon} ${matched.title}」美股與台鏈明細`);
    }
  }
}

function renderStockRows(stocks, showThemeCol=false, isTaiwan=false) {
  return stocks.map(s => {
    const maHtml = s.above_ma60 === true
      ? `<span class="ma-tag ma-above">站上 (${s.dist_ma60 >= 0 ? "+" : ""}${s.dist_ma60}%)</span>`
      : s.above_ma60 === false
      ? `<span class="ma-tag ma-below">跌破 (${s.dist_ma60}%)</span>`
      : `<span class="chg-flat">—</span>`;
    const yoyHtml = s.rev_yoy_ttm !== null
      ? `<span class="${s.rev_yoy_ttm >= 0 ? "chg-up" : "chg-dn"}">${s.rev_yoy_ttm > 0 ? "+" : ""}${s.rev_yoy_ttm.toFixed(1)}%</span>`
      : "—";
    const gmHtml = s.gross_margin !== null ? `${s.gross_margin.toFixed(1)}%` : "—";
    const epsHtml = s.eps_ttm !== null ? `${s.currency === "USD" ? "$" : ""}${s.eps_ttm.toFixed(2)}` : "—";
    const peHtml = s.pe_ttm !== null ? `${s.pe_ttm.toFixed(1)}x` : "—";
    const roeHtml = s.roe_ttm !== null && s.roe_ttm !== undefined ? `<span class="${s.roe_ttm >= 15 ? 'chg-up' : s.roe_ttm < 0 ? 'chg-dn' : ''}">${s.roe_ttm.toFixed(1)}%</span>` : "—";
    const roeQHtml = s.roe_q !== null && s.roe_q !== undefined ? `<span class="${s.roe_q >= 4 ? 'chg-up' : s.roe_q < 0 ? 'chg-dn' : ''}">${s.roe_q.toFixed(1)}%</span>` : "—";
    const dyHtml = s.div_yield !== null && s.div_yield !== undefined ? `${s.div_yield.toFixed(2)}%` : "—";
    const revCols = isTaiwan
      ? `<td class="num-cell">${fmtPctCell(s.rev_mom)}</td><td class="num-cell">${fmtPctCell(s.rev_yoy_m)}</td><td class="num-cell">${fmtPctCell(s.rev_cum_yoy)}</td>`
      : `<td class="num-cell">${yoyHtml}</td>`;
    return `
      <tr>
        <td style="font-family:Consolas,monospace;font-weight:800;white-space:nowrap;">${esc(s.symbol)}</td>
        <td style="font-weight:700;white-space:nowrap;">${esc(s.name)}</td>
        ${showThemeCol ? `<td style="font-size:0.78rem;color:var(--accent);white-space:nowrap;">${esc(s.theme_title.split("／")[0])}</td>` : ""}
        <td style="font-size:0.8rem;color:var(--text-muted);min-width:160px;">${esc(s.role)}</td>
        <td class="num-cell" style="font-weight:700;">${s.close !== null ? fmtNum(s.close, s.close >= 1000 ? 0 : 2) : "—"}</td>
        <td class="num-cell">${fmtPctCell(s.chg_1d)}</td>
        <td class="num-cell">${fmtPctCell(s.chg_1w)}</td>
        <td class="num-cell">${fmtPctCell(s.chg_1m)}</td>
        <td class="num-cell">${fmtPctCell(s.chg_3m)}</td>
        <td class="num-cell">${fmtPctCell(s.chg_6m)}</td>
        <td style="text-align:center;">${maHtml}</td>
        ${revCols}
        <td class="num-cell">${gmHtml}</td>
        <td class="num-cell">${epsHtml}</td>
        <td class="num-cell">${peHtml}</td>
        <td class="num-cell">${roeHtml}</td>
        <td class="num-cell">${roeQHtml}</td>
        <td class="num-cell">${dyHtml}</td>
      </tr>`;
  }).join("");
}

function renderConceptsDetail() {
  if (!currentReport || !currentReport.concepts) return;
  const sortMode = document.getElementById("conceptSort").value;
  const revYm = currentReport.concepts.rev_ym ? ` (${currentReport.concepts.rev_ym})` : "";
  const themes = currentReport.concepts.themes.filter(
    th => activeConceptTheme === "all" || th.id === activeConceptTheme
  );
  const wrap = document.getElementById("conceptsDetailWrap");

  if (sortMode !== "theme") {
    // Unified Taiwan stock ranking table across selected theme(s)
    let flatTw = [];
    themes.forEach(th => { flatTw = flatTw.concat(th.tw_stocks); });
    const asc = sortMode === "pe_ttm";
    flatTw.sort((a, b) => {
      const av = a[sortMode], bv = b[sortMode];
      if (av === null || av === undefined) return 1;
      if (bv === null || bv === undefined) return -1;
      return asc ? av - bv : bv - av;
    });
    wrap.innerHTML = `
      <div class="theme-block">
        <div class="sub-tbl-title" style="margin-top:0;">🇹🇼 台灣關聯概念股排行榜（共 ${flatTw.length} 檔｜官方月營收${esc(revYm)}）</div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>代號</th><th>名稱</th><th>概念主題</th><th>供應鏈定位</th>
                <th style="text-align:right;">收盤</th>
                <th style="text-align:right;">1日%</th><th style="text-align:right;">近1週%</th>
                <th style="text-align:right;">近1月%</th><th style="text-align:right;">近3月%</th>
                <th style="text-align:right;">近6月%</th><th style="text-align:center;">季線60MA</th>
                <th style="text-align:right;">月增(MoM)</th><th style="text-align:right;">單月年增(YoY)</th><th style="text-align:right;">月累計年增</th>
                <th style="text-align:right;">毛利率</th>
                <th style="text-align:right;">EPS(TTM)</th><th style="text-align:right;">P/E</th>
                <th style="text-align:right;">近四季ROE</th><th style="text-align:right;" title="最新單季 ROE (未年化：單季EPS ÷ 每股淨值)">最新一季ROE</th><th style="text-align:right;">殖利率</th>
              </tr>
            </thead>
            <tbody>${renderStockRows(flatTw, true, true)}</tbody>
          </table>
        </div>
      </div>`;
    return;
  }

  wrap.innerHTML = themes.map(th => `
    <div class="theme-block">
      <div class="theme-block-head">
        <div class="theme-block-title">${esc(th.icon)} ${esc(th.title)}</div>
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <span class="pill sig-${esc(th.linkage_tone)}">${esc(th.linkage)}</span>
          ${activeConceptTheme !== "all" ? `<button class="tab-pill" onclick="selectConceptTheme('all', false)">顯示全部 6 大主題</button>` : ""}
          <button class="tab-pill" onclick="scrollToConceptOverview()">↑ 回到 6 大主題總覽</button>
        </div>
      </div>
      <div class="theme-thesis">${esc(th.thesis)}</div>

      <div class="sub-tbl-title">🇺🇸 美股有基本面代表股（近1週均 ${fmtPctCell(th.us_avg["1w"])} ｜ 近1月均 ${fmtPctCell(th.us_avg["1m"])}）</div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>代號</th><th>名稱</th><th>核心地位</th>
              <th style="text-align:right;">收盤(USD)</th>
              <th style="text-align:right;">1日%</th><th style="text-align:right;">近1週%</th>
              <th style="text-align:right;">近1月%</th><th style="text-align:right;">近3月%</th>
              <th style="text-align:right;">近6月%</th><th style="text-align:center;">季線60MA</th>
              <th style="text-align:right;">季報營收YoY</th><th style="text-align:right;">毛利率</th>
              <th style="text-align:right;">EPS(TTM)</th><th style="text-align:right;">P/E</th>
              <th style="text-align:right;">近四季ROE</th><th style="text-align:right;" title="最新單季 ROE (未年化：單季EPS ÷ 每股淨值)">最新一季ROE</th><th style="text-align:right;">殖利率</th>
            </tr>
          </thead>
          <tbody>${renderStockRows(th.us_stocks, false, false)}</tbody>
        </table>
      </div>

      <div class="sub-tbl-title" style="margin-top:14px;">🇹🇼 台灣關聯受惠股（近1週均 ${fmtPctCell(th.tw_avg["1w"])} ｜ 近1月均 ${fmtPctCell(th.tw_avg["1m"])}｜官方月營收${esc(revYm)}）</div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>代號</th><th>名稱</th><th>台鏈供應定位</th>
              <th style="text-align:right;">收盤(TWD)</th>
              <th style="text-align:right;">1日%</th><th style="text-align:right;">近1週%</th>
              <th style="text-align:right;">近1月%</th><th style="text-align:right;">近3月%</th>
              <th style="text-align:right;">近6月%</th><th style="text-align:center;">季線60MA</th>
              <th style="text-align:right;">月增(MoM)</th><th style="text-align:right;">單月年增(YoY)</th><th style="text-align:right;">月累計年增</th>
              <th style="text-align:right;">毛利率</th>
              <th style="text-align:right;">EPS(TTM)</th><th style="text-align:right;">P/E</th>
              <th style="text-align:right;">近四季ROE</th><th style="text-align:right;" title="最新單季 ROE (未年化：單季EPS ÷ 每股淨值)">最新一季ROE</th><th style="text-align:right;">殖利率</th>
            </tr>
          </thead>
          <tbody>${renderStockRows(th.tw_stocks, false, true)}</tbody>
        </table>
      </div>
    </div>`).join("");
}

function copyConceptsTSV() {
  if (!currentReport || !currentReport.concepts) return;
  const header = ["概念主題","代號","名稱","定位","收盤","1日%","近1週%","近1月%","近3月%","近6月%","月營收期別","月增(MoM)%","單月年增(YoY)%","月累計年增%","毛利率%","EPS","P/E","近四季ROE%","最新一季ROE%","殖利率%"].join("\t");
  const lines = [header];
  currentReport.concepts.themes.forEach(th => {
    th.tw_stocks.forEach(s => {
      lines.push([
        th.title, s.symbol, s.name, s.role, s.close ?? "",
        s.chg_1d !== null ? s.chg_1d + "%" : "",
        s.chg_1w !== null ? s.chg_1w + "%" : "",
        s.chg_1m !== null ? s.chg_1m + "%" : "",
        s.chg_3m !== null ? s.chg_3m + "%" : "",
        s.chg_6m !== null ? s.chg_6m + "%" : "",
        s.rev_ym ?? "",
        s.rev_mom !== null && s.rev_mom !== undefined ? s.rev_mom + "%" : "",
        s.rev_yoy_m !== null && s.rev_yoy_m !== undefined ? s.rev_yoy_m + "%" : "",
        s.rev_cum_yoy !== null && s.rev_cum_yoy !== undefined ? s.rev_cum_yoy + "%" : "",
        s.gross_margin !== null ? s.gross_margin + "%" : "",
        s.eps_ttm ?? "", s.pe_ttm ?? "",
        s.roe_ttm !== null && s.roe_ttm !== undefined ? s.roe_ttm + "%" : "",
        s.roe_q !== null && s.roe_q !== undefined ? s.roe_q + "%" : "",
        s.div_yield !== null && s.div_yield !== undefined ? s.div_yield + "%" : ""
      ].join("\t"));
    });
  });
  const text = lines.join("\n");
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => {
      showToast("已複製台股關聯概念股漲跌幅與基本面！可直接貼上 Excel");
    }).catch(() => fallbackCopy(text));
  } else {
    fallbackCopy(text);
  }
}

async function fetchData(endpoint = "/api/data") {
  const overlay = document.getElementById("loadingOverlay");
  const errBox = document.getElementById("errorBox");
  overlay.classList.remove("hidden");
  errBox.style.display = "none";
  try {
    const res = await fetch(endpoint, { cache: "no-store" });
    const data = await res.json();
    if (!res.ok || data.error) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    renderReport(data);
    if (endpoint === "/api/refresh") showToast("已更新最新即時市場數據！");
  } catch (err) {
    errBox.textContent = "查詢過程發生錯誤：" + err.message + "（請確認網路連線後按「重新查詢」）";
    errBox.style.display = "block";
  } finally {
    overlay.classList.add("hidden");
  }
}

function refreshData() { fetchData("/api/refresh"); }

function copyExcelTSV() {
  if (!currentReport) return;
  const lines = currentReport.items_12.map(it =>
    `${it.question}\t${it.answer}\t${it.key_metric}\t${it.data_date}`
  );
  const text = lines.join("\n");
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => {
      showToast("已複製 12 項結論！可直接貼上 Excel A~D 欄");
    }).catch(() => fallbackCopy(text));
  } else {
    fallbackCopy(text);
  }
}
function fallbackCopy(text, msg = "已複製內容！可直接貼上 Excel") {
  const ta = document.createElement("textarea");
  ta.value = text;
  document.body.appendChild(ta);
  ta.select();
  document.execCommand("copy");
  document.body.removeChild(ta);
  showToast(msg);
}

function downloadCSV() {
  window.location.href = "/api/export/csv";
}
function downloadClientCSV() {
  if (!currentReport) return;
  const rows = [["編號","分析項目","今日結論","關鍵數值","詳細解讀","資料日期"]];
  currentReport.items_12.forEach(it => rows.push([it.no, it.question, it.answer, it.key_metric, it.detail, it.data_date]));
  if (currentReport.concepts && currentReport.concepts.themes) {
    rows.push([]);
    rows.push(["概念主題","市場","代號","名稱","供應鏈定位","收盤","1日%","近1週%","近1月%","近3月%","近6月%","營收YoY%","毛利率%","EPS","P/E","近四季ROE%","最新一季ROE%","殖利率%"]);
    currentReport.concepts.themes.forEach(th => {
      [["美股概念", th.us_stocks], ["台股關聯", th.tw_stocks]].forEach(([lbl, arr]) => {
        arr.forEach(s => rows.push([
          th.title, lbl, s.symbol, s.name, s.role, s.close ?? "",
          s.chg_1d ?? "", s.chg_1w ?? "", s.chg_1m ?? "", s.chg_3m ?? "", s.chg_6m ?? "",
          s.rev_yoy_ttm ?? "", s.gross_margin ?? "", s.eps_ttm ?? "", s.pe_ttm ?? "",
          s.roe_ttm ?? "", s.roe_q ?? "", s.div_yield ?? ""
        ]));
      });
    });
  }
  const csv = "\uFEFF" + rows.map(r => r.map(x => `"${String(x).replace(/"/g,'""')}"`).join(",")).join("\r\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `台股多空分析_${currentReport.generated_at.slice(0,10).replace(/-/g,"")}.csv`;
  a.click();
}

async function saveSnapshot() {
  try {
    const res = await fetch("/api/save-snapshot", { method: "POST" });
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || "儲存失敗");
    showToast("離線報告已儲存：" + data.filename);
  } catch (e) {
    showToast("儲存失敗：" + e.message);
  }
}

async function shutdownApp() {
  if (!confirm("確定要關閉「台股多空自動分析儀」後台程式嗎？")) return;
  try { await fetch("/api/shutdown", { method: "POST" }); } catch (e) {}
  document.body.innerHTML = `<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh;color:var(--text);font-family:Microsoft JhengHei,sans-serif;gap:12px;">
    <div style="font-size:2rem;">✅</div>
    <div style="font-size:1.2rem;font-weight:700;">台股多空自動分析儀已安全關閉</div>
    <div style="color:var(--text-muted);font-size:0.9rem;">您現在可以關閉此瀏覽器分頁。</div>
  </div>`;
}

// Init
if (INITIAL_REPORT) {
  document.getElementById("loadingOverlay").classList.add("hidden");
  renderReport(INITIAL_REPORT);
} else {
  fetchData("/api/data");
}
</script>
</body>
</html>
"""


def build_html(initial_report=None, is_snapshot: bool = False) -> str:
    rep_json = json.dumps(initial_report, ensure_ascii=False) if initial_report is not None else "null"
    # Prevent </script> injection if anything ever contained it
    rep_json = rep_json.replace("</", "<\\/")
    return (
        HTML_TEMPLATE
        .replace("__INITIAL_REPORT_JSON__", rep_json)
        .replace("__IS_SNAPSHOT_BOOL__", "true" if is_snapshot else "false")
    )
