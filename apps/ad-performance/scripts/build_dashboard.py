#!/usr/bin/env python3
"""
讀取 data/processed/ad_performance_2026.json，產出獨立可執行的互動式廣告 Dashboard（src/dashboard.html）。
"""

import json
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = APP_DIR / "data" / "processed" / "ad_performance_2026.json"
OUT_PATH = APP_DIR / "src" / "dashboard.html"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>2026 品牌廣告投放與成效 Dashboard</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+TC:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
  <style>
    :root {
      --bg: #f8fafc;
      --surface: #ffffff;
      --surface-muted: #f1f5f9;
      --border: #e2e8f0;
      --text: #0f172a;
      --text-secondary: #475569;
      --text-muted: #64748b;
      --primary: #1e40af;
      --rmn: #2563eb;
      --tamedia: #f59e0b;
      --meta: #8b5cf6;
      --green: #059669;
      --green-bg: #ecfdf5;
      --amber-bg: #fffbeb;
      --red: #dc2626;
      --red-bg: #fef2f2;
      --radius: 14px;
      --shadow: 0 1px 3px rgba(15, 23, 42, 0.06), 0 4px 12px rgba(15, 23, 42, 0.04);
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Noto Sans TC', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      padding-bottom: 48px;
    }
    .topbar {
      background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
      color: #fff;
      padding: 22px 28px;
      position: sticky;
      top: 0;
      z-index: 50;
      box-shadow: 0 4px 18px rgba(15, 23, 42, 0.18);
    }
    .topbar-inner {
      max-width: 1440px;
      margin: 0 auto;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }
    .title-block h1 {
      font-size: 21px;
      font-weight: 700;
      letter-spacing: 0.3px;
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .title-badge {
      font-size: 11px;
      font-weight: 600;
      background: rgba(255,255,255,0.16);
      padding: 3px 10px;
      border-radius: 999px;
      letter-spacing: 0.5px;
    }
    .subtitle {
      font-size: 13px;
      color: #cbd5e1;
      margin-top: 4px;
    }
    .topbar-actions {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }
    .btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 8px 14px;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 600;
      border: 1px solid rgba(255,255,255,0.22);
      background: rgba(255,255,255,0.12);
      color: #fff;
      cursor: pointer;
      text-decoration: none;
      transition: all 0.15s;
    }
    .btn:hover { background: rgba(255,255,255,0.22); }
    .btn-light {
      background: #fff;
      color: #0f172a;
      border-color: #fff;
    }
    .btn-light:hover { background: #f1f5f9; }

    .container {
      max-width: 1440px;
      margin: 22px auto 0;
      padding: 0 24px;
    }

    /* Filter Bar */
    .filter-bar {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 14px 18px;
      box-shadow: var(--shadow);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 14px;
      margin-bottom: 20px;
    }
    .filter-group {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .filter-label {
      font-size: 12px;
      font-weight: 600;
      color: var(--text-muted);
      text-transform: uppercase;
    }
    .pill-group {
      display: inline-flex;
      background: var(--surface-muted);
      padding: 3px;
      border-radius: 9px;
      gap: 2px;
    }
    .pill {
      border: none;
      background: transparent;
      color: var(--text-secondary);
      font-size: 13px;
      font-weight: 500;
      padding: 6px 12px;
      border-radius: 7px;
      cursor: pointer;
      transition: all 0.15s;
      font-family: inherit;
    }
    .pill.active {
      background: #fff;
      color: var(--primary);
      font-weight: 600;
      box-shadow: 0 1px 2px rgba(0,0,0,0.08);
    }
    select, input[type="search"] {
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 6px 11px;
      font-size: 13px;
      font-family: inherit;
      color: var(--text);
      background: #fff;
    }
    .filter-reset {
      margin-left: auto;
      border: 1px solid var(--border);
      background: #fff;
      color: var(--text-secondary);
      padding: 6px 12px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }
    .filter-reset:hover { background: var(--surface-muted); }

    /* KPI Grid */
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(6, 1fr);
      gap: 14px;
      margin-bottom: 20px;
    }
    @media (max-width: 1200px) { .kpi-grid { grid-template-columns: repeat(3, 1fr); } }
    @media (max-width: 640px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }
    .kpi-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 18px;
      box-shadow: var(--shadow);
      position: relative;
      overflow: hidden;
    }
    .kpi-card::before {
      content: '';
      position: absolute;
      top: 0; left: 0; right: 0;
      height: 3px;
      background: var(--accent, var(--rmn));
    }
    .kpi-title {
      font-size: 12px;
      font-weight: 600;
      color: var(--text-muted);
      margin-bottom: 6px;
    }
    .kpi-value {
      font-size: 24px;
      font-weight: 700;
      letter-spacing: -0.5px;
      color: var(--text);
      font-variant-numeric: tabular-nums;
    }
    .kpi-sub {
      font-size: 12px;
      color: var(--text-secondary);
      margin-top: 6px;
    }

    /* Section & Cards */
    .grid-2 {
      display: grid;
      grid-template-columns: 1.25fr 1fr;
      gap: 18px;
      margin-bottom: 20px;
    }
    .grid-2-equal {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
      margin-bottom: 20px;
    }
    @media (max-width: 1024px) {
      .grid-2, .grid-2-equal { grid-template-columns: 1fr; }
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px 22px;
      box-shadow: var(--shadow);
      margin-bottom: 20px;
    }
    .grid-2 .card, .grid-2-equal .card { margin-bottom: 0; }
    .card-header {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 14px;
    }
    .card-title {
      font-size: 16px;
      font-weight: 700;
      color: var(--text);
    }
    .card-desc {
      font-size: 12px;
      color: var(--text-muted);
      margin-top: 2px;
    }
    .chart-box {
      position: relative;
      height: 320px;
      width: 100%;
    }
    .chart-box-tall {
      position: relative;
      height: 350px;
      width: 100%;
    }

    /* Badges */
    .badge {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
      white-space: nowrap;
    }
    .badge-rmn { background: #dbeafe; color: #1d4ed8; }
    .badge-tamedia { background: #fef3c7; color: #b45309; }
    .badge-meta { background: #ede9fe; color: #6d28d9; }
    .badge-mega { background: #fee2e2; color: #b91c1c; }
    .badge-major { background: #fef3c7; color: #92400e; }
    .badge-normal { background: #f1f5f9; color: #475569; }
    .badge-op-agency { background: #e0e7ff; color: #3730a3; margin-left: 6px; font-weight: 600; }
    .badge-op-self { background: #d1fae5; color: #065f46; margin-left: 6px; font-weight: 600; }
    .roas-high { color: var(--green); font-weight: 700; }
    .roas-mid { color: #b45309; font-weight: 700; }
    .roas-low { color: var(--red); font-weight: 600; }

    /* Promo Chips */
    .promo-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
      gap: 10px;
      margin-top: 14px;
    }
    .promo-item {
      background: #f8fafc;
      border: 1px solid var(--border);
      border-left: 3px solid var(--rmn);
      border-radius: 8px;
      padding: 10px 12px;
      font-size: 12.5px;
    }
    .promo-item-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-weight: 700;
      margin-bottom: 4px;
      color: var(--text);
    }
    .promo-item-body { color: var(--text-secondary); }

    /* Tables */
    .table-wrap {
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 10px;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }
    th {
      background: #f8fafc;
      color: var(--text-secondary);
      font-weight: 600;
      font-size: 12px;
      text-align: left;
      padding: 10px 12px;
      border-bottom: 1px solid var(--border);
      white-space: nowrap;
      user-select: none;
    }
    th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; }
    th.sortable { cursor: pointer; }
    th.sortable:hover { color: var(--primary); }
    td {
      padding: 10px 12px;
      border-bottom: 1px solid #f1f5f9;
      vertical-align: middle;
    }
    tr.brand-row {
      cursor: pointer;
      transition: background 0.12s;
    }
    tr.brand-row:hover { background: #f8fafc; }
    tr.sub-row {
      background: #f8fafc;
      font-size: 12.5px;
      color: var(--text-secondary);
    }
    tr.sub-row td:first-child { padding-left: 34px; }
    .expand-icon {
      display: inline-block;
      width: 16px;
      font-size: 11px;
      color: var(--text-muted);
      transition: transform 0.15s;
    }
    .expand-icon.open { transform: rotate(90deg); }
    .share-bar {
      width: 64px;
      height: 6px;
      background: #e2e8f0;
      border-radius: 999px;
      display: inline-block;
      vertical-align: middle;
      margin-right: 6px;
      overflow: hidden;
    }
    .share-bar > span {
      display: block;
      height: 100%;
      background: var(--rmn);
      border-radius: 999px;
    }
    .legend-row {
      display: flex;
      gap: 14px;
      font-size: 12px;
      color: var(--text-secondary);
      align-items: center;
    }
    .legend-dot {
      width: 10px; height: 10px;
      border-radius: 3px;
      display: inline-block;
      margin-right: 5px;
    }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="title-block">
        <h1>
          📊 2026 全年品牌廣告投放與成效 Dashboard
          <span class="title-badge" id="periodBadge">2026-01 ~ 2026-11</span>
        </h1>
        <div class="subtitle" id="metaSubtitle">資料來源：Google Drive（momo RMN、廣代 TAmedia、Meta 廣告）｜依高投放品牌優先檢視並對照檔期促銷</div>
      </div>
      <div class="topbar-actions">
        <a class="btn btn-light" href="presentation.html" target="_blank">🖥️ 開啟 HTML 版簡報</a>
        <a class="btn" id="btnDownloadPptx" href="2026_品牌廣告投放與成效總覽報告.pptx" download="2026_品牌廣告投放與成效總覽報告.pptx">📥 下載可編輯 PPT</a>
      </div>
    </div>
  </header>

  <main class="container">
    <!-- Filter Bar -->
    <section class="filter-bar">
      <div class="filter-group">
        <span class="filter-label">來源</span>
        <div class="pill-group" id="sourcePills">
          <button class="pill active" data-source="ALL">全部來源</button>
          <button class="pill" data-source="momo RMN">momo RMN</button>
          <button class="pill" data-source="廣代 TAmedia">廣代 TAmedia</button>
          <button class="pill" data-source="Meta 廣告">Meta 廣告</button>
        </div>
      </div>

      <div class="filter-group">
        <span class="filter-label">品牌</span>
        <select id="brandSelect">
          <option value="ALL">全部品牌（高投放排序）</option>
        </select>
      </div>

      <div class="filter-group">
        <span class="filter-label">月份區間</span>
        <select id="monthStart"></select>
        <span style="color:var(--text-muted);font-size:12px;">至</span>
        <select id="monthEnd"></select>
      </div>

      <button class="filter-reset" id="btnReset">重設篩選</button>
    </section>

    <!-- KPI Cards -->
    <section class="kpi-grid" id="kpiGrid"></section>

    <!-- Row 2: High Spend Brands & Source Split -->
    <section class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">🏆 高投放品牌花費排行（區分來源）</div>
            <div class="card-desc">依總花費金額由高到低排序，拆解 momo RMN、廣代 TAmedia、Meta 廣告占比</div>
          </div>
          <div class="legend-row">
            <span><i class="legend-dot" style="background:var(--rmn)"></i>RMN</span>
            <span><i class="legend-dot" style="background:var(--tamedia)"></i>TAmedia</span>
            <span><i class="legend-dot" style="background:var(--meta)"></i>Meta</span>
          </div>
        </div>
        <div class="chart-box">
          <canvas id="brandSpendChart"></canvas>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">🎯 來源結構與投放效率比較</div>
            <div class="card-desc">各媒體來源之花費占比、GMV 貢獻與 ROAS 表現</div>
          </div>
        </div>
        <div class="chart-box" style="height:220px;">
          <canvas id="sourceDonutChart"></canvas>
        </div>
        <div id="sourceSummaryList" style="margin-top:12px;"></div>
      </div>
    </section>

    <!-- Row 3: Monthly Trend + Campaigns -->
    <section class="card" style="margin-top:20px;">
      <div class="card-header">
        <div>
          <div class="card-title">📅 全年月份投放趨勢 × 檔期與促銷對照</div>
          <div class="card-desc">柱狀圖為各來源月花費（左軸），折線圖為整體 ROAS（右軸）；X 軸標註台灣電商／momo 主要大檔</div>
        </div>
      </div>
      <div class="chart-box-tall">
        <canvas id="monthlyTrendChart"></canvas>
      </div>
      <div style="margin-top:16px;font-size:13px;font-weight:700;color:var(--text);">🔥 重點檔期與品牌促銷記事（可於 config/campaigns.json 隨時增補）</div>
      <div class="promo-grid" id="promoGrid"></div>
    </section>

    <!-- Row 4: Brand Summary Table with Expandable Breakdown -->
    <section class="card">
      <div class="card-header">
        <div>
          <div class="card-title">📋 品牌全年投放與成效彙整表（點擊品牌列可展開「寄倉／買斷／廣代／Meta」明細）</div>
          <div class="card-desc">優先檢視高投放品牌，預設合併同品牌寄倉與買斷，點擊展開即可檢視子管道差異</div>
        </div>
        <button class="filter-reset" id="btnToggleAllExpand">全部展開 / 收合</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>品牌 / 細分來源</th>
              <th>投放來源</th>
              <th class="num">總花費 (TWD)</th>
              <th class="num">花費占比</th>
              <th class="num">曝光數 IMP</th>
              <th class="num">點擊數 Clicks</th>
              <th class="num">CTR</th>
              <th class="num">CPC</th>
              <th class="num">訂單數</th>
              <th class="num">CVR</th>
              <th class="num">營收 GMV</th>
              <th class="num">ROAS</th>
            </tr>
          </thead>
          <tbody id="brandTableBody"></tbody>
        </table>
      </div>
    </section>

    <!-- Row 5: Detailed Monthly Records -->
    <section class="card">
      <div class="card-header">
        <div>
          <div class="card-title">🔎 完整月度投放明細</div>
          <div class="card-desc" id="detailCountDesc">顯示所有符合篩選條件的單月紀錄</div>
        </div>
        <input type="search" id="detailSearch" placeholder="搜尋品牌、檔期、來源或備註..." style="width:260px;" />
      </div>
      <div class="table-wrap" style="max-height:460px;overflow-y:auto;">
        <table>
          <thead style="position:sticky;top:0;z-index:2;">
            <tr>
              <th class="sortable" data-sort="month">月份 ↕</th>
              <th>檔期</th>
              <th class="sortable" data-sort="brand">品牌 ↕</th>
              <th>細分來源</th>
              <th class="num sortable" data-sort="spend">花費 ↕</th>
              <th class="num sortable" data-sort="impressions">曝光 ↕</th>
              <th class="num sortable" data-sort="clicks">點擊 ↕</th>
              <th class="num">CTR</th>
              <th class="num">CPC</th>
              <th class="num sortable" data-sort="orders">訂單 ↕</th>
              <th class="num sortable" data-sort="gmv">GMV ↕</th>
              <th class="num sortable" data-sort="roas">ROAS ↕</th>
              <th>備註 / 走期</th>
            </tr>
          </thead>
          <tbody id="detailTableBody"></tbody>
        </table>
      </div>
    </section>
  </main>

  <script>
    const RAW_DATA = __AD_DATA_JSON__;

    const state = {
      source: 'ALL',
      brand: 'ALL',
      monthStart: RAW_DATA.months[0] || '2026-01',
      monthEnd: RAW_DATA.months[RAW_DATA.months.length - 1] || '2026-11',
      search: '',
      sortKey: 'spend',
      sortDir: -1,
      expandedBrands: new Set(),
    };

    const fmtNum = (n) => Math.round(n || 0).toLocaleString('zh-TW');
    const fmtCurrency = (n) => 'NT$ ' + Math.round(n || 0).toLocaleString('zh-TW');
    const fmtWan = (n) => {
      if (!n) return 'NT$ 0';
      if (Math.abs(n) >= 100000000) return 'NT$ ' + (n / 100000000).toFixed(2) + ' 億';
      if (Math.abs(n) >= 10000) return 'NT$ ' + (n / 10000).toFixed(1) + ' 萬';
      return fmtCurrency(n);
    };
    const fmtPct = (n) => (n || 0).toFixed(2) + '%';
    const fmtRoas = (n) => (n > 0 ? n.toFixed(2) : '—');
    const roasClass = (r) => (r >= 10 ? 'roas-high' : r >= 3 ? 'roas-mid' : r > 0 ? 'roas-low' : '');
    const sourceBadge = (src) => {
      if (src === 'momo RMN') return '<span class="badge badge-rmn">momo RMN</span>';
      if (src === '廣代 TAmedia') return '<span class="badge badge-tamedia">廣代 TAmedia</span>';
      return '<span class="badge badge-meta">Meta 廣告</span>';
    };

    let brandSpendChart = null;
    let sourceDonutChart = null;
    let monthlyTrendChart = null;

    function initControls() {
      document.getElementById('periodBadge').textContent = RAW_DATA.month_range;
      document.getElementById('metaSubtitle').textContent =
        `資料來源：Google Drive（momo RMN、廣代 TAmedia、Meta 廣告）｜最後同步更新：${RAW_DATA.generated_at}`;

      const brandSel = document.getElementById('brandSelect');
      RAW_DATA.by_brand.forEach((b) => {
        const opt = document.createElement('option');
        opt.value = b.brand;
        opt.textContent = `${b.brand}（${fmtWan(b.spend)}）`;
        brandSel.appendChild(opt);
      });

      const ms = document.getElementById('monthStart');
      const me = document.getElementById('monthEnd');
      RAW_DATA.months.forEach((m) => {
        const moObj = RAW_DATA.by_month.find((x) => x.month === m);
        const label = moObj && moObj.campaign_short ? `${m}（${moObj.campaign_short}）` : m;
        ms.add(new Option(label, m));
        me.add(new Option(label, m));
      });
      ms.value = state.monthStart;
      me.value = state.monthEnd;

      document.querySelectorAll('#sourcePills .pill').forEach((btn) => {
        btn.addEventListener('click', () => {
          document.querySelectorAll('#sourcePills .pill').forEach((b) => b.classList.remove('active'));
          btn.classList.add('active');
          state.source = btn.dataset.source;
          render();
        });
      });

      brandSel.addEventListener('change', (e) => { state.brand = e.target.value; render(); });
      ms.addEventListener('change', (e) => {
        state.monthStart = e.target.value;
        if (state.monthStart > state.monthEnd) { state.monthEnd = state.monthStart; me.value = state.monthEnd; }
        render();
      });
      me.addEventListener('change', (e) => {
        state.monthEnd = e.target.value;
        if (state.monthEnd < state.monthStart) { state.monthStart = state.monthEnd; ms.value = state.monthStart; }
        render();
      });
      document.getElementById('detailSearch').addEventListener('input', (e) => {
        state.search = e.target.value.trim().toLowerCase();
        renderDetailTable(getFilteredRecords());
      });
      document.getElementById('btnReset').addEventListener('click', () => {
        state.source = 'ALL';
        state.brand = 'ALL';
        state.monthStart = RAW_DATA.months[0];
        state.monthEnd = RAW_DATA.months[RAW_DATA.months.length - 1];
        state.search = '';
        document.querySelectorAll('#sourcePills .pill').forEach((b) => b.classList.toggle('active', b.dataset.source === 'ALL'));
        brandSel.value = 'ALL';
        ms.value = state.monthStart;
        me.value = state.monthEnd;
        document.getElementById('detailSearch').value = '';
        render();
      });
      document.getElementById('btnToggleAllExpand').addEventListener('click', () => {
        const allBrands = RAW_DATA.by_brand.map((b) => b.brand);
        if (state.expandedBrands.size >= allBrands.length / 2) {
          state.expandedBrands.clear();
        } else {
          allBrands.forEach((b) => state.expandedBrands.add(b));
        }
        renderBrandTable(getFilteredRecords());
      });
      document.querySelectorAll('th.sortable').forEach((th) => {
        th.addEventListener('click', () => {
          const k = th.dataset.sort;
          if (state.sortKey === k) state.sortDir *= -1;
          else { state.sortKey = k; state.sortDir = -1; }
          renderDetailTable(getFilteredRecords());
        });
      });
    }

    const BRAND_OP_META = {
      '法國皇家': { label: '品牌指定廣告代理商操作', cls: 'badge-op-agency' },
      '飛利浦': { label: '品牌自操', cls: 'badge-op-self' }
    };
    function brandOpBadge(brand) {
      const m = BRAND_OP_META[brand];
      return m ? `<span class="badge ${m.cls}">${m.label}</span>` : '';
    }

    function getFilteredRecords() {
      return RAW_DATA.records.filter((r) => {
        if (state.source !== 'ALL' && r.source_group !== state.source) return false;
        if (state.brand !== 'ALL' && r.brand !== state.brand) return false;
        if (r.month < state.monthStart || r.month > state.monthEnd) return false;
        return true;
      });
    }

    function agg(rows) {
      const spend = rows.reduce((s, r) => s + r.spend, 0);
      const imp = rows.reduce((s, r) => s + r.impressions, 0);
      const clk = rows.reduce((s, r) => s + r.clicks, 0);
      const ord = rows.reduce((s, r) => s + r.orders, 0);
      const gmv = rows.reduce((s, r) => s + r.gmv, 0);
      const gmvSpend = rows.filter((r) => r.gmv > 0).reduce((s, r) => s + r.spend, 0);
      return {
        spend, imp, clk, ord, gmv,
        ctr: imp > 0 ? (clk / imp) * 100 : 0,
        cpc: clk > 0 ? spend / clk : 0,
        cvr: clk > 0 ? (ord / clk) * 100 : 0,
        roas: spend > 0 ? gmv / spend : 0,
        trackedRoas: gmvSpend > 0 ? gmv / gmvSpend : 0,
      };
    }

    function renderKpis(rows) {
      const m = agg(rows);
      const cards = [
        { title: '總投放花費', value: fmtCurrency(m.spend), sub: `共 ${rows.length} 筆月度投放紀錄`, accent: '#2563eb' },
        { title: '總廣告營收 GMV', value: fmtCurrency(m.gmv), sub: `換算約 ${fmtWan(m.gmv)}`, accent: '#059669' },
        { title: '整體 ROAS', value: fmtRoas(m.roas), sub: `有歸因花費 ROAS：${fmtRoas(m.trackedRoas)}`, accent: '#0891b2' },
        { title: '總曝光數 IMP', value: fmtNum(m.imp), sub: `平均 CPM：NT$ ${(m.imp > 0 ? m.spend / m.imp * 1000 : 0).toFixed(1)}`, accent: '#6366f1' },
        { title: '總點擊數 Clicks', value: fmtNum(m.clk), sub: `CTR ${fmtPct(m.ctr)} ｜ CPC NT$ ${m.cpc.toFixed(1)}`, accent: '#f59e0b' },
        { title: '總訂單數 Orders', value: fmtNum(m.ord), sub: `點擊成交率 CVR：${fmtPct(m.cvr)}`, accent: '#ec4899' },
      ];
      document.getElementById('kpiGrid').innerHTML = cards.map((c) => `
        <div class="kpi-card" style="--accent:${c.accent}">
          <div class="kpi-title">${c.title}</div>
          <div class="kpi-value">${c.value}</div>
          <div class="kpi-sub">${c.sub}</div>
        </div>
      `).join('');
    }

    function renderBrandSpendChart(rows) {
      const map = {};
      rows.forEach((r) => {
        if (!map[r.brand]) map[r.brand] = { brand: r.brand, rmn: 0, tamedia: 0, meta: 0, total: 0 };
        if (r.source_group === 'momo RMN') map[r.brand].rmn += r.spend;
        else if (r.source_group === '廣代 TAmedia') map[r.brand].tamedia += r.spend;
        else map[r.brand].meta += r.spend;
        map[r.brand].total += r.spend;
      });
      const list = Object.values(map).sort((a, b) => b.total - a.total);
      const ctx = document.getElementById('brandSpendChart').getContext('2d');
      if (brandSpendChart) brandSpendChart.destroy();
      brandSpendChart = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: list.map((x) => x.brand),
          datasets: [
            { label: 'momo RMN', data: list.map((x) => Math.round(x.rmn)), backgroundColor: '#2563eb', borderRadius: 4 },
            { label: '廣代 TAmedia', data: list.map((x) => Math.round(x.tamedia)), backgroundColor: '#f59e0b', borderRadius: 4 },
            { label: 'Meta 廣告', data: list.map((x) => Math.round(x.meta)), backgroundColor: '#8b5cf6', borderRadius: 4 },
          ],
        },
        options: {
          indexAxis: 'y',
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: (c) => `${c.dataset.label}：NT$ ${c.raw.toLocaleString('zh-TW')}`,
              },
            },
          },
          scales: {
            x: {
              stacked: true,
              ticks: { callback: (v) => (v >= 10000 ? (v / 10000) + '萬' : v) },
              grid: { color: '#f1f5f9' },
            },
            y: { stacked: true, grid: { display: false } },
          },
        },
      });
    }

    function renderSourceChart(rows) {
      const sources = ['momo RMN', '廣代 TAmedia', 'Meta 廣告'];
      const colors = ['#2563eb', '#f59e0b', '#8b5cf6'];
      const stats = sources.map((s) => {
        const sub = rows.filter((r) => r.source_group === s);
        return { name: s, ...agg(sub) };
      });
      const totalSpend = stats.reduce((s, x) => s + x.spend, 0) || 1;

      const ctx = document.getElementById('sourceDonutChart').getContext('2d');
      if (sourceDonutChart) sourceDonutChart.destroy();
      sourceDonutChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
          labels: stats.map((x) => x.name),
          datasets: [{
            data: stats.map((x) => Math.round(x.spend)),
            backgroundColor: colors,
            borderWidth: 2,
            borderColor: '#fff',
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: '64%',
          plugins: {
            legend: { position: 'right', labels: { font: { family: 'Noto Sans TC' } } },
            tooltip: {
              callbacks: {
                label: (c) => `${c.label}：NT$ ${c.raw.toLocaleString('zh-TW')} (${(c.raw / totalSpend * 100).toFixed(1)}%)`,
              },
            },
          },
        },
      });

      document.getElementById('sourceSummaryList').innerHTML = stats.map((x, idx) => `
        <div style="display:flex;justify-content:space-between;align-items:center;padding:7px 10px;border-radius:8px;background:#f8fafc;margin-bottom:6px;font-size:12.5px;">
          <span style="font-weight:600;display:flex;align-items:center;gap:6px;">
            <i class="legend-dot" style="background:${colors[idx]}"></i>${x.name}
          </span>
          <span style="color:var(--text-secondary);">
            花費 <b>${fmtWan(x.spend)}</b> (${(x.spend / totalSpend * 100).toFixed(1)}%) ｜ GMV <b>${fmtWan(x.gmv)}</b> ｜ ROAS <b class="${roasClass(x.roas)}">${fmtRoas(x.roas)}</b>
          </span>
        </div>
      `).join('');
    }

    function renderMonthlyChart(rows) {
      const months = RAW_DATA.months.filter((m) => m >= state.monthStart && m <= state.monthEnd);
      const rmn = [], ta = [], meta = [], roas = [], labels = [];
      months.forEach((m) => {
        const sub = rows.filter((r) => r.month === m);
        const moMeta = RAW_DATA.by_month.find((x) => x.month === m);
        const camp = moMeta ? moMeta.campaign_short : '';
        labels.push([m.slice(5) + '月', camp]);
        rmn.push(Math.round(sub.filter((r) => r.source_group === 'momo RMN').reduce((s, r) => s + r.spend, 0)));
        ta.push(Math.round(sub.filter((r) => r.source_group === '廣代 TAmedia').reduce((s, r) => s + r.spend, 0)));
        meta.push(Math.round(sub.filter((r) => r.source_group === 'Meta 廣告').reduce((s, r) => s + r.spend, 0)));
        const a = agg(sub);
        roas.push(Number(a.roas.toFixed(2)));
      });

      const ctx = document.getElementById('monthlyTrendChart').getContext('2d');
      if (monthlyTrendChart) monthlyTrendChart.destroy();
      monthlyTrendChart = new Chart(ctx, {
        data: {
          labels,
          datasets: [
            { type: 'bar', label: 'momo RMN', data: rmn, backgroundColor: '#2563eb', stack: 'spend', yAxisID: 'y', borderRadius: 3 },
            { type: 'bar', label: '廣代 TAmedia', data: ta, backgroundColor: '#f59e0b', stack: 'spend', yAxisID: 'y', borderRadius: 3 },
            { type: 'bar', label: 'Meta 廣告', data: meta, backgroundColor: '#8b5cf6', stack: 'spend', yAxisID: 'y', borderRadius: 3 },
            {
              type: 'line', label: '整體 ROAS', data: roas,
              borderColor: '#059669', backgroundColor: '#059669',
              borderWidth: 2.5, pointRadius: 4, tension: 0.25, yAxisID: 'y1',
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          interaction: { mode: 'index', intersect: false },
          plugins: {
            tooltip: {
              callbacks: {
                label: (c) => c.dataset.yAxisID === 'y1'
                  ? `${c.dataset.label}：${c.raw}`
                  : `${c.dataset.label}：NT$ ${c.raw.toLocaleString('zh-TW')}`,
              },
            },
          },
          scales: {
            x: { stacked: true, grid: { display: false } },
            y: {
              stacked: true,
              position: 'left',
              title: { display: true, text: '花費金額 (TWD)' },
              ticks: { callback: (v) => (v >= 10000 ? (v / 10000) + '萬' : v) },
              grid: { color: '#f1f5f9' },
            },
            y1: {
              position: 'right',
              title: { display: true, text: 'ROAS' },
              grid: { drawOnChartArea: false },
              beginAtZero: true,
            },
          },
        },
      });

      // Render Promos filtered by selected range & brand
      const promos = (RAW_DATA.brand_promos || []).filter((p) => {
        if (p.month < state.monthStart || p.month > state.monthEnd) return false;
        if (state.brand !== 'ALL' && p.brand !== state.brand) return false;
        return true;
      });
      document.getElementById('promoGrid').innerHTML = promos.length
        ? promos.map((p) => `
            <div class="promo-item">
              <div class="promo-item-head">
                <span>${p.brand}</span>
                <span class="badge badge-major">${p.month}</span>
              </div>
              <div class="promo-item-body">${p.promo}</div>
            </div>
          `).join('')
        : '<div style="font-size:12.5px;color:var(--text-muted);">目前篩選區間無特定品牌促銷記事。</div>';
    }

    function renderBrandTable(rows) {
      const totalSpend = rows.reduce((s, r) => s + r.spend, 0) || 1;
      const byBrand = {};
      rows.forEach((r) => {
        if (!byBrand[r.brand]) byBrand[r.brand] = [];
        byBrand[r.brand].push(r);
      });
      const brandList = Object.entries(byBrand)
        .map(([brand, list]) => ({ brand, rows: list, ...agg(list) }))
        .sort((a, b) => b.spend - a.spend);

      const tbody = document.getElementById('brandTableBody');
      const html = [];

      brandList.forEach((b) => {
        const share = (b.spend / totalSpend) * 100;
        const sources = [...new Set(b.rows.map((x) => x.source_group))];
        const isOpen = state.expandedBrands.has(b.brand);

        html.push(`
          <tr class="brand-row" data-brand="${b.brand}">
            <td style="font-weight:700;">
              <span class="expand-icon ${isOpen ? 'open' : ''}">▶</span>${b.brand}${brandOpBadge(b.brand)}
            </td>
            <td>${sources.map(sourceBadge).join(' ')}</td>
            <td class="num" style="font-weight:700;">${fmtCurrency(b.spend)}</td>
            <td class="num">
              <span class="share-bar"><span style="width:${Math.min(100, share)}%"></span></span>${share.toFixed(1)}%
            </td>
            <td class="num">${fmtNum(b.imp)}</td>
            <td class="num">${fmtNum(b.clk)}</td>
            <td class="num">${fmtPct(b.ctr)}</td>
            <td class="num">${b.cpc > 0 ? 'NT$ ' + b.cpc.toFixed(1) : '—'}</td>
            <td class="num">${fmtNum(b.ord)}</td>
            <td class="num">${fmtPct(b.cvr)}</td>
            <td class="num" style="font-weight:600;">${fmtCurrency(b.gmv)}</td>
            <td class="num ${roasClass(b.roas)}">${fmtRoas(b.roas)}</td>
          </tr>
        `);

        if (isOpen) {
          const subMap = {};
          b.rows.forEach((r) => {
            if (!subMap[r.source_detail]) subMap[r.source_detail] = [];
            subMap[r.source_detail].push(r);
          });
          Object.entries(subMap)
            .map(([sd, slist]) => ({ sd, sg: slist[0].source_group, ...agg(slist) }))
            .sort((a, b) => b.spend - a.spend)
            .forEach((s) => {
              const sShare = (s.spend / totalSpend) * 100;
              html.push(`
                <tr class="sub-row">
                  <td>↳ ${s.sd}</td>
                  <td>${sourceBadge(s.sg)}</td>
                  <td class="num">${fmtCurrency(s.spend)}</td>
                  <td class="num">${sShare.toFixed(1)}%</td>
                  <td class="num">${fmtNum(s.imp)}</td>
                  <td class="num">${fmtNum(s.clk)}</td>
                  <td class="num">${fmtPct(s.ctr)}</td>
                  <td class="num">${s.cpc > 0 ? 'NT$ ' + s.cpc.toFixed(1) : '—'}</td>
                  <td class="num">${fmtNum(s.ord)}</td>
                  <td class="num">${fmtPct(s.cvr)}</td>
                  <td class="num">${fmtCurrency(s.gmv)}</td>
                  <td class="num ${roasClass(s.roas)}">${fmtRoas(s.roas)}</td>
                </tr>
              `);
            });
        }
      });

      tbody.innerHTML = html.join('') || '<tr><td colspan="12" style="text-align:center;color:var(--text-muted);padding:24px;">查無符合條件的資料</td></tr>';
      tbody.querySelectorAll('tr.brand-row').forEach((tr) => {
        tr.addEventListener('click', () => {
          const br = tr.dataset.brand;
          if (state.expandedBrands.has(br)) state.expandedBrands.delete(br);
          else state.expandedBrands.add(br);
          renderBrandTable(getFilteredRecords());
        });
      });
    }

    function renderDetailTable(rows) {
      let filtered = rows;
      if (state.search) {
        filtered = rows.filter((r) =>
          [r.month, r.campaign_label, r.brand, r.source_detail, r.period, r.notes]
            .join(' ')
            .toLowerCase()
            .includes(state.search)
        );
      }
      filtered = [...filtered].sort((a, b) => {
        const av = a[state.sortKey];
        const bv = b[state.sortKey];
        if (typeof av === 'string') return av.localeCompare(bv) * state.sortDir;
        return ((av || 0) - (bv || 0)) * state.sortDir;
      });

      document.getElementById('detailCountDesc').textContent = `目前顯示 ${filtered.length} 筆明細（點擊表頭可排序）`;
      document.getElementById('detailTableBody').innerHTML = filtered.map((r) => `
        <tr>
          <td style="white-space:nowrap;font-weight:600;">${r.month}</td>
          <td><span class="badge badge-${r.campaign_tier || 'normal'}">${r.campaign_short || '—'}</span></td>
          <td style="font-weight:600;">${r.brand}${brandOpBadge(r.brand)}</td>
          <td>${sourceBadge(r.source_group)} <span style="font-size:11.5px;color:var(--text-muted);">${r.source_detail.replace(r.source_group, '')}</span></td>
          <td class="num">${fmtCurrency(r.spend)}</td>
          <td class="num">${fmtNum(r.impressions)}</td>
          <td class="num">${fmtNum(r.clicks)}</td>
          <td class="num">${fmtPct(r.ctr)}</td>
          <td class="num">${r.cpc > 0 ? 'NT$ ' + r.cpc.toFixed(1) : '—'}</td>
          <td class="num">${fmtNum(r.orders)}</td>
          <td class="num">${fmtCurrency(r.gmv)}</td>
          <td class="num ${roasClass(r.roas)}">${fmtRoas(r.roas)}</td>
          <td style="font-size:12px;color:var(--text-muted);max-width:240px;">${r.period || ''}</td>
        </tr>
      `).join('');
    }

    function render() {
      const rows = getFilteredRecords();
      renderKpis(rows);
      renderBrandSpendChart(rows);
      renderSourceChart(rows);
      renderMonthlyChart(rows);
      renderBrandTable(rows);
      renderDetailTable(rows);
    }

    initControls();
    render();
  </script>
</body>
</html>
"""


def build_dashboard():
    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    html = HTML_TEMPLATE.replace("__AD_DATA_JSON__", json.dumps(data, ensure_ascii=False))
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✅ 已產出互動式 Dashboard：{OUT_PATH}（{OUT_PATH.stat().st_size:,} bytes）")


if __name__ == "__main__":
    build_dashboard()
