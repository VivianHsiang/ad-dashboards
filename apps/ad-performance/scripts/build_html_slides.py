#!/usr/bin/env python3
"""
讀取 data/processed/ad_performance_2026.json，產出主管報告用 16:9 HTML 簡報（src/presentation.html）。
支援鍵盤左右鍵翻頁、進度條、全螢幕與瀏覽器直接列印為 16:9 PDF。
"""

import json
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = APP_DIR / "data" / "processed" / "ad_performance_2026.json"
OUT_PATH = APP_DIR / "src" / "presentation.html"


def fmt_curr(n):
    return f"NT$ {round(n):,}"


def fmt_wan(n):
    if n >= 10000:
        return f"NT$ {n / 10000:,.1f} 萬"
    return f"NT$ {round(n):,}"


def fmt_roas(n):
    return f"{n:.2f}" if n > 0 else "—"


def get_brand(data, name):
    for b in data["by_brand"]:
        if b["brand"] == name:
            return b
    return {
        "brand": name, "spend": 0, "gmv": 0, "roas": 0, "orders": 0,
        "clicks": 0, "impressions": 0, "ctr": 0, "cpc": 0, "cvr": 0,
        "spend_share": 0, "gmv_share": 0, "sources": [], "breakdown": [],
    }


def build_presentation():
    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)

    ov = data["overall"]
    by_brand = data["by_brand"]
    by_source = data["by_source"]
    by_month = data["by_month"]

    top4_share = sum(b["spend_share"] for b in by_brand[:4])
    rc = get_brand(data, "法國皇家")
    tefal = get_brand(data, "特福")
    philips = get_brand(data, "飛利浦")
    three = get_brand(data, "THREE")
    aestura = get_brand(data, "AESTURA 璦絲特蘭")
    panasonic = get_brand(data, "國際牌")
    andante = get_brand(data, "春風")
    snows = get_brand(data, "SNOWS")
    coins3 = get_brand(data, "3COINS")

    # 找出最高花費月與最高 ROAS 月
    peak_spend_mo = max(by_month, key=lambda x: x["spend"]) if by_month else {"month": "", "spend": 0, "campaign_short": ""}
    peak_roas_mo = max(by_month, key=lambda x: x["roas"]) if by_month else {"month": "", "roas": 0, "campaign_short": ""}

    # 法國皇家月度序列
    rc_monthly = []
    for mo in data["months"]:
        rows = [r for r in data["records"] if r["brand"] == "法國皇家" and r["month"] == mo]
        sp = sum(r["spend"] for r in rows)
        gmv = sum(r["gmv"] for r in rows)
        roas = round(gmv / sp, 2) if sp > 0 else 0
        camp = next((m["campaign_short"] for m in by_month if m["month"] == mo), "")
        rc_monthly.append({"month": mo, "camp": camp, "spend": round(sp), "gmv": round(gmv), "roas": roas})

    # 來源表列 HTML
    source_rows_html = ""
    for s in by_source:
        note = {
            "momo RMN": "主力營收引擎，站內高轉換收割",
            "廣代 TAmedia": "CPAS 導流（THREE / AESTURA）+ 3COINS 曝光",
            "Meta 廣告": "雙11 特福代操導流 + SNOWS 快閃品牌曝光",
        }.get(s["source_group"], "")
        source_rows_html += f"""
          <tr>
            <td><b>{s['source_group']}</b></td>
            <td class="num"><b>{fmt_curr(s['spend'])}</b></td>
            <td class="num">{s['spend_share']:.1f}%</td>
            <td class="num">{fmt_curr(s['gmv'])}</td>
            <td class="num">{s['gmv_share']:.1f}%</td>
            <td class="num"><b>{fmt_roas(s['roas'])}</b></td>
            <td class="num">{s['ctr']:.2f}%</td>
            <td style="font-size:12px;color:#475569;">{note}</td>
          </tr>"""

    # 品牌排行表列 HTML
    op_tags = {
        "法國皇家": '<span class="pill-op pill-op-agency">品牌指定廣告代理商操作</span>',
        "飛利浦": '<span class="pill-op pill-op-self">品牌自操</span>',
    }
    brand_rows_html = ""
    for idx, b in enumerate(by_brand, 1):
        hl = ' style="background:#eff6ff;"' if idx <= 4 else ""
        tag = '<span class="pill-top">高投放</span>' if idx <= 4 else ""
        op_tag = op_tags.get(b["brand"], "")
        roas_cls = "text-green" if b["roas"] >= 10 else ("text-amber" if b["roas"] >= 3 else "text-muted")
        brand_rows_html += f"""
          <tr{hl}>
            <td><b>#{idx} {b['brand']}</b> {tag}{op_tag}</td>
            <td style="font-size:12px;">{' / '.join(b['sources'])}</td>
            <td class="num"><b>{fmt_curr(b['spend'])}</b></td>
            <td class="num">{b['spend_share']:.1f}%</td>
            <td class="num">{fmt_curr(b['gmv'])}</td>
            <td class="num">{b['orders']:,}</td>
            <td class="num {roas_cls}"><b>{fmt_roas(b['roas'])}</b></td>
          </tr>"""

    def breakdown_rows(b_obj):
        html = ""
        for bd in b_obj.get("breakdown", []):
            html += f"""
              <tr>
                <td>{bd['source_detail']}</td>
                <td class="num">{fmt_curr(bd['spend'])}</td>
                <td class="num">{fmt_curr(bd['gmv'])}</td>
                <td class="num">{bd['orders']:,}</td>
                <td class="num"><b>{fmt_roas(bd['roas'])}</b></td>
              </tr>"""
        return html

    chart_payload = json.dumps({
        "months": [f"{m['month'][5:]}月" for m in by_month],
        "camps": [m["campaign_short"] for m in by_month],
        "rmn": [round(m["spend_by_source"].get("momo RMN", 0)) for m in by_month],
        "tamedia": [round(m["spend_by_source"].get("廣代 TAmedia", 0)) for m in by_month],
        "meta": [round(m["spend_by_source"].get("Meta 廣告", 0)) for m in by_month],
        "roas": [m["roas"] for m in by_month],
        "rc_months": [f"{x['month'][5:]}月" for x in rc_monthly],
        "rc_spend": [x["spend"] for x in rc_monthly],
        "rc_roas": [x["roas"] for x in rc_monthly],
    }, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>2026 全年品牌廣告投放與成效簡報</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&family=Noto+Sans+TC:wght@400;500;700;900&display=swap" rel="stylesheet" />
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Noto Sans TC', 'Inter', sans-serif;
      background: #0f172a;
      color: #0f172a;
      overflow: hidden;
      height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
    }}
    .deck-viewport {{
      width: 100vw;
      height: calc(100vh - 54px);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 16px;
    }}
    .slide {{
      display: none;
      width: min(1240px, 95vw);
      aspect-ratio: 16 / 9;
      max-height: calc(100vh - 82px);
      background: #ffffff;
      border-radius: 16px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
      padding: 38px 46px 30px;
      position: relative;
      overflow: hidden;
      flex-direction: column;
    }}
    .slide.active {{ display: flex; }}
    .slide-dark {{
      background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #1d4ed8 100%);
      color: #ffffff;
    }}
    .slide-header {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      border-bottom: 2px solid #e2e8f0;
      padding-bottom: 10px;
      margin-bottom: 18px;
    }}
    .slide-title {{
      font-size: 25px;
      font-weight: 800;
      color: #0f172a;
      letter-spacing: -0.3px;
    }}
    .slide-tag {{
      font-size: 12px;
      font-weight: 700;
      color: #2563eb;
      background: #dbeafe;
      padding: 4px 12px;
      border-radius: 999px;
    }}
    .slide-footer {{
      margin-top: auto;
      padding-top: 10px;
      display: flex;
      justify-content: space-between;
      font-size: 11px;
      color: #94a3b8;
    }}
    .slide-dark .slide-footer {{ color: rgba(255,255,255,0.6); }}

    /* Cover */
    .cover-center {{
      margin: auto 0;
      max-width: 860px;
    }}
    .cover-kicker {{
      display: inline-block;
      background: rgba(255,255,255,0.16);
      color: #bfdbfe;
      font-size: 13px;
      font-weight: 700;
      padding: 6px 14px;
      border-radius: 999px;
      margin-bottom: 18px;
      letter-spacing: 0.8px;
    }}
    .cover-h1 {{
      font-size: 44px;
      font-weight: 900;
      line-height: 1.22;
      margin-bottom: 16px;
    }}
    .cover-sub {{
      font-size: 18px;
      color: #cbd5e1;
      line-height: 1.6;
      margin-bottom: 30px;
    }}
    .cover-pills {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .cover-pill {{
      background: rgba(255,255,255,0.12);
      border: 1px solid rgba(255,255,255,0.22);
      padding: 10px 18px;
      border-radius: 10px;
      font-size: 14px;
      color: #f8fafc;
    }}

    /* Cards & Grids */
    .kpi-row {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 14px;
      margin-bottom: 18px;
    }}
    .kpi {{
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-top: 4px solid #2563eb;
      border-radius: 12px;
      padding: 14px 16px;
    }}
    .kpi-l {{ font-size: 12px; color: #64748b; font-weight: 600; }}
    .kpi-v {{ font-size: 26px; font-weight: 800; color: #0f172a; margin: 4px 0; }}
    .kpi-s {{ font-size: 12px; color: #475569; }}

    .cols-2 {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
      flex: 1;
      min-height: 0;
    }}
    .box {{
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
    }}
    .box-title {{
      font-size: 15px;
      font-weight: 800;
      color: #1e3a8a;
      margin-bottom: 10px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}

    /* Tables */
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    th {{
      background: #1e3a8a;
      color: #fff;
      font-weight: 600;
      padding: 8px 10px;
      text-align: left;
      font-size: 12px;
    }}
    th.num, td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    td {{
      padding: 7px 10px;
      border-bottom: 1px solid #e2e8f0;
    }}
    .pill-top {{
      font-size: 10px;
      font-weight: 700;
      background: #2563eb;
      color: #fff;
      padding: 2px 6px;
      border-radius: 4px;
      margin-left: 4px;
    }}
    .pill-op {{
      font-size: 10px;
      font-weight: 600;
      padding: 2px 6px;
      border-radius: 4px;
      margin-left: 4px;
      display: inline-block;
    }}
    .pill-op-agency {{ background: #e0e7ff; color: #3730a3; }}
    .pill-op-self {{ background: #d1fae5; color: #065f46; }}
    .text-green {{ color: #059669; }}
    .text-amber {{ color: #d97706; }}
    .text-muted {{ color: #64748b; }}

    .insight-bar {{
      background: #eff6ff;
      border-left: 4px solid #2563eb;
      border-radius: 8px;
      padding: 11px 16px;
      font-size: 13px;
      color: #1e293b;
      margin-top: 12px;
      line-height: 1.55;
    }}

    .chart-wrap {{
      position: relative;
      flex: 1;
      min-height: 240px;
    }}

    .action-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-top: 8px;
    }}
    .action-card {{
      background: rgba(255,255,255,0.1);
      border: 1px solid rgba(255,255,255,0.2);
      border-radius: 12px;
      padding: 18px 20px;
    }}
    .action-card h3 {{
      font-size: 16px;
      color: #93c5fd;
      margin-bottom: 8px;
    }}
    .action-card p {{
      font-size: 13.5px;
      color: #e2e8f0;
      line-height: 1.6;
    }}

    /* Bottom Controls */
    .controls {{
      height: 54px;
      width: 100%;
      background: #020617;
      border-top: 1px solid #1e293b;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 24px;
      color: #cbd5e1;
      font-size: 13px;
    }}
    .nav-btns {{ display: flex; gap: 8px; align-items: center; }}
    .nav-btn {{
      background: #1e293b;
      color: #fff;
      border: 1px solid #334155;
      padding: 6px 14px;
      border-radius: 7px;
      cursor: pointer;
      font-size: 13px;
      font-family: inherit;
    }}
    .nav-btn:hover {{ background: #334155; }}
    .progress-bar {{
      width: 240px;
      height: 6px;
      background: #1e293b;
      border-radius: 999px;
      overflow: hidden;
    }}
    .progress-fill {{
      height: 100%;
      background: #3b82f6;
      transition: width 0.2s;
    }}

    @media print {{
      body {{ background: #fff; overflow: visible; height: auto; display: block; }}
      .controls {{ display: none !important; }}
      .deck-viewport {{ display: block; height: auto; padding: 0; }}
      .slide {{
        display: flex !important;
        width: 100% !important;
        max-height: none !important;
        border-radius: 0 !important;
        box-shadow: none !important;
        page-break-after: always;
        break-after: page;
      }}
    }}
  </style>
</head>
<body>
  <div class="deck-viewport">

    <!-- Slide 1: Cover -->
    <section class="slide slide-dark active">
      <div class="cover-center">
        <div class="cover-kicker">EXECUTIVE AD PERFORMANCE REPORT · 2026</div>
        <h1 class="cover-h1">2026 全年品牌廣告投放<br/>與成效總覽報告</h1>
        <p class="cover-sub">
          依品牌彙整全年投放金額與轉換成效，區分 <b>momo RMN</b>、<b>廣代 TAmedia</b> 與 <b>Meta 廣告</b> 來源，<br/>
          優先檢視高投放核心品牌，並對照台灣電商年度主要檔期與促銷節點。
        </p>
        <div class="cover-pills">
          <div class="cover-pill">📅 資料期間：<b>{data['month_range']}</b></div>
          <div class="cover-pill">💰 全年總花費：<b>{fmt_wan(ov['spend'])}</b></div>
          <div class="cover-pill">📈 全年總 GMV：<b>{fmt_wan(ov['gmv'])}</b></div>
          <div class="cover-pill">🎯 整體 ROAS：<b>{ov['roas']:.2f}</b></div>
        </div>
      </div>
      <div class="slide-footer">
        <span>彙整：Vivian｜自動同步自 Google Drive「廣告成效dashboard」</span>
        <span>更新時間：{data['generated_at']}｜1 / 9</span>
      </div>
    </section>

    <!-- Slide 2: Executive Overview & Source Split -->
    <section class="slide">
      <div class="slide-header">
        <div class="slide-title">全年核心總覽與投放來源結構</div>
        <div class="slide-tag">總覽 KPI × 來源拆解</div>
      </div>
      <div class="kpi-row">
        <div class="kpi" style="border-top-color:#2563eb;">
          <div class="kpi-l">全年總投放花費</div>
          <div class="kpi-v">{fmt_wan(ov['spend'])}</div>
          <div class="kpi-s">{fmt_curr(ov['spend'])}</div>
        </div>
        <div class="kpi" style="border-top-color:#059669;">
          <div class="kpi-l">全年廣告營收 GMV</div>
          <div class="kpi-v">{fmt_wan(ov['gmv'])}</div>
          <div class="kpi-s">{fmt_curr(ov['gmv'])}</div>
        </div>
        <div class="kpi" style="border-top-color:#0891b2;">
          <div class="kpi-l">整體 ROAS</div>
          <div class="kpi-v">{ov['roas']:.2f}</div>
          <div class="kpi-s">有歸因花費 ROAS：{ov['tracked_roas']:.2f}</div>
        </div>
        <div class="kpi" style="border-top-color:#f59e0b;">
          <div class="kpi-l">總訂單數 / 點擊數</div>
          <div class="kpi-v">{ov['orders']:,} 筆</div>
          <div class="kpi-s">點擊 {ov['clicks']:,}｜CTR {ov['ctr']:.2f}%</div>
        </div>
      </div>

      <table>
        <thead>
          <tr>
            <th>廣告來源</th>
            <th class="num">總花費</th>
            <th class="num">花費占比</th>
            <th class="num">營收 GMV</th>
            <th class="num">GMV 占比</th>
            <th class="num">ROAS</th>
            <th class="num">CTR</th>
            <th>管道定位與備註</th>
          </tr>
        </thead>
        <tbody>{source_rows_html}</tbody>
      </table>

      <div class="insight-bar">
        <b>📌 重點摘要：</b>
        momo RMN 佔全年總花費 <b>{by_source[0]['spend_share']:.1f}%</b>，貢獻高達 <b>{by_source[0]['gmv_share']:.1f}%</b> 的可追蹤營收（ROAS <b>{by_source[0]['roas']:.2f}</b>），是絕對核心轉單引擎；
        廣代 TAmedia（{by_source[1]['spend_share']:.1f}%）與 Meta 廣告（{by_source[2]['spend_share']:.1f}%）主要扮演站外導流、新客拉新與大檔曝光角色。
      </div>
      <div class="slide-footer">
        <span>2026 品牌廣告投放與成效總覽</span>
        <span>2 / 9</span>
      </div>
    </section>

    <!-- Slide 3: Brand Ranking -->
    <section class="slide">
      <div class="slide-header">
        <div class="slide-title">品牌全年投放排行（優先檢視高投放品牌）</div>
        <div class="slide-tag">Top 4 佔總花費 {top4_share:.1f}%</div>
      </div>
      <table>
        <thead>
          <tr>
            <th>品牌排名</th>
            <th>投放來源</th>
            <th class="num">總花費</th>
            <th class="num">花費占比</th>
            <th class="num">營收 GMV</th>
            <th class="num">訂單數</th>
            <th class="num">整體 ROAS</th>
          </tr>
        </thead>
        <tbody>{brand_rows_html}</tbody>
      </table>
      <div class="insight-bar">
        <b>📌 高投放集中度觀察：</b>
        前四大品牌（<b>法國皇家、特福、飛利浦、THREE</b>）合計佔全年花費 <b>{top4_share:.1f}%</b>。
        其中<b>法國皇家</b>（ROAS {rc['roas']:.2f}）與<b>飛利浦</b>（ROAS {philips['roas']:.2f}）屬於「高投放 × 高回報」雙引擎；
        <b>特福</b>（ROAS {tefal['roas']:.2f}）與<b>THREE</b>（ROAS {three['roas']:.2f}）則因商品特性或站外導流占比高，建議列為次期優先優化對象。
      </div>
      <div class="slide-footer">
        <span>註：同品牌寄倉與買斷已合併計算，細分拆解詳見第 6–7 頁</span>
        <span>3 / 9</span>
      </div>
    </section>

    <!-- Slide 4: Monthly Trend vs Campaigns -->
    <section class="slide">
      <div class="slide-header">
        <div class="slide-title">全年月份投放趨勢 × 電商檔期與促銷對照</div>
        <div class="slide-tag">月花費（左軸）vs ROAS（右軸）</div>
      </div>
      <div class="chart-wrap">
        <canvas id="slideMonthlyChart"></canvas>
      </div>
      <div class="insight-bar">
        <b>📌 檔期對照洞察：</b>
        全年單月花費高峰落在 <b>{peak_spend_mo['month']}（{peak_spend_mo['campaign_short']}）</b>，達 <b>{fmt_wan(peak_spend_mo['spend'])}</b>；
        整體效率高峰亦落在 <b>{peak_roas_mo['month']}（{peak_roas_mo['campaign_short']}）</b>，ROAS 衝上 <b>{peak_roas_mo['roas']:.2f}</b>。
        <b>5 月母親節</b>、<b>6 月 618</b> 與 <b>11 月雙11</b> 三大節點明顯放大投報，大檔重壓策略奏效。
      </div>
      <div class="slide-footer">
        <span>檔期定義可於 config/campaigns.json 隨時增補品牌專屬活動</span>
        <span>4 / 9</span>
      </div>
    </section>

    <!-- Slide 5: Deep Dive - Royal Canin -->
    <section class="slide">
      <div class="slide-header">
        <div class="slide-title">高投放品牌深潛（一）：法國皇家（momo RMN）</div>
        <div class="slide-tag">花費 #1｜佔比 {rc['spend_share']:.1f}%｜品牌指定廣告代理商操作</div>
      </div>
      <div class="kpi-row">
        <div class="kpi"><div class="kpi-l">全年總花費</div><div class="kpi-v">{fmt_wan(rc['spend'])}</div><div class="kpi-s">品牌指定廣告代理商操作｜100% RMN</div></div>
        <div class="kpi" style="border-top-color:#059669;"><div class="kpi-l">全年總 GMV</div><div class="kpi-v">{fmt_wan(rc['gmv'])}</div><div class="kpi-s">佔全公司 GMV {rc['gmv_share']:.1f}%</div></div>
        <div class="kpi" style="border-top-color:#0891b2;"><div class="kpi-l">全年平均 ROAS</div><div class="kpi-v">{rc['roas']:.2f}</div><div class="kpi-s">雙11 單月最高 49.75</div></div>
        <div class="kpi" style="border-top-color:#f59e0b;"><div class="kpi-l">成交訂單 / CVR</div><div class="kpi-v">{rc['orders']:,} 筆</div><div class="kpi-s">平均 CVR {rc['cvr']:.1f}%（高回購剛需）</div></div>
      </div>
      <div class="chart-wrap">
        <canvas id="slideRcChart"></canvas>
      </div>
      <div class="insight-bar">
        <b>📌 檔期與效率觀察：</b>
        上半年 3–5 月（38 節～母親節）擴大投放，5 月單月花費達 39.2 萬（GMV 702 萬）；7–10 月收斂預算仍穩守 ROAS 18–25；
        <b>11 月雙11</b> 僅以 16.4 萬花費撬動 <b>817.6 萬 GMV（ROAS 49.75、CVR 50.2%）</b>，顯示大檔蓄水與囤貨爆發力極強。
      </div>
      <div class="slide-footer">
        <span>高投放品牌深潛：法國皇家</span>
        <span>5 / 9</span>
      </div>
    </section>

    <!-- Slide 6: Deep Dive - Tefal & Philips -->
    <section class="slide">
      <div class="slide-header">
        <div class="slide-title">高投放品牌深潛（二）：特福 & 飛利浦（寄倉 vs 買斷）</div>
        <div class="slide-tag">家電主力雙品牌｜合計佔花費 {tefal['spend_share'] + philips['spend_share']:.1f}%</div>
      </div>
      <div class="cols-2">
        <div class="box">
          <div class="box-title">
            <span>🍳 特福（花費 #2）</span>
            <span style="font-size:13px;color:#475569;">總花費 {fmt_wan(tefal['spend'])}｜ROAS {tefal['roas']:.2f}</span>
          </div>
          <table>
            <thead><tr><th>細分來源</th><th class="num">花費</th><th class="num">GMV</th><th class="num">訂單</th><th class="num">ROAS</th></tr></thead>
            <tbody>{breakdown_rows(tefal)}</tbody>
          </table>
          <div class="insight-bar" style="margin-top:auto;">
            • 寄倉與買斷 RMN ROAS 約 4.8–5.3，618（11 萬）與雙11（13.8 萬）為兩大投放高峰。<br/>
            • 雙11 另投入 <b>9.8 萬 Meta 代操導流</b>（氣炸鍋／火氧機，進站瀏覽 5.76 萬次，CPC 僅 NT$ 1.6），屬站外引流故無直接 GMV 歸因，拉低整體帳面 ROAS。
          </div>
        </div>
        <div class="box">
          <div class="box-title">
            <span>⚡ 飛利浦（花費 #3）<span class="pill-op pill-op-self">品牌自操</span></span>
            <span style="font-size:13px;color:#059669;">總花費 {fmt_wan(philips['spend'])}｜ROAS {philips['roas']:.2f}</span>
          </div>
          <table>
            <thead><tr><th>細分來源</th><th class="num">花費</th><th class="num">GMV</th><th class="num">訂單</th><th class="num">ROAS</th></tr></thead>
            <tbody>{breakdown_rows(philips)}</tbody>
          </table>
          <div class="insight-bar" style="margin-top:auto;">
            • <b>寄倉表現極度亮眼</b>：全年 ROAS 達 <b>29.7+</b>，11 月雙11 單月更創下 <b>ROAS 51.89、GMV 603.5 萬</b>佳績。<br/>
            • 買斷帳戶 ROAS 亦達 9.5+（11 月躍升至 25.28），建議後續大檔優先擴編寄倉主力品預算。
          </div>
        </div>
      </div>
      <div class="slide-footer">
        <span>高投放品牌深潛：特福 & 飛利浦</span>
        <span>6 / 9</span>
      </div>
    </section>

    <!-- Slide 7: Cross-Source Comparison - THREE & AESTURA -->
    <section class="slide">
      <div class="slide-header">
        <div class="slide-title">跨來源成效對照：momo RMN vs 廣代 TAmedia（CPAS）</div>
        <div class="slide-tag">美妝保養品牌實測比較</div>
      </div>
      <div class="cols-2">
        <div class="box">
          <div class="box-title">
            <span>🌿 THREE（花費 #4）</span>
            <span style="font-size:13px;color:#475569;">總花費 {fmt_wan(three['spend'])}｜ROAS {three['roas']:.2f}</span>
          </div>
          <table>
            <thead><tr><th>細分來源</th><th class="num">花費</th><th class="num">GMV</th><th class="num">訂單</th><th class="num">ROAS</th></tr></thead>
            <tbody>{breakdown_rows(three)}</tbody>
          </table>
          <div class="insight-bar" style="margin-top:auto;">
            • <b>RMN vs TAmedia 差距顯著</b>：momo RMN 僅花 8.1 萬即創 51.1 萬 GMV（<b>ROAS 6.32</b>）；TAmedia CPAS 1–10 月共花 28.9 萬（<b>ROAS 1.23</b>）。<br/>
            • 5–9 月曾暫停 RMN，10–11 月重啟後 ROAS 立即回穩 6.4，建議恢復 RMN 常態投放，並收斂 CPAS 低效受眾。
          </div>
        </div>
        <div class="box">
          <div class="box-title">
            <span>💧 AESTURA 璦絲特蘭（花費 #6）</span>
            <span style="font-size:13px;color:#475569;">總花費 {fmt_wan(aestura['spend'])}｜ROAS {aestura['roas']:.2f}</span>
          </div>
          <table>
            <thead><tr><th>細分來源</th><th class="num">花費</th><th class="num">GMV</th><th class="num">訂單</th><th class="num">ROAS</th></tr></thead>
            <tbody>{breakdown_rows(aestura)}</tbody>
          </table>
          <div class="insight-bar" style="margin-top:auto;">
            • 1–4 月同期操作：<b>momo RMN ROAS 8.86</b> ＞ <b>TAmedia 1P ROAS 3.16</b> ＞ <b>TAmedia 3P ROAS 0.95</b>。<br/>
            • 3P 館轉換明顯偏弱（2 月、4 月均為 0 筆購買），後續若重啟廣代建議集中 1P 旗艦館與舊客／競品受眾。
          </div>
        </div>
      </div>
      <div class="slide-footer">
        <span>跨來源效率比較：RMN 適合收割轉單，TAmedia CPAS 需嚴控受眾與 CPC</span>
        <span>7 / 9</span>
      </div>
    </section>

    <!-- Slide 8: Other & Project Brands -->
    <section class="slide">
      <div class="slide-header">
        <div class="slide-title">潛力成長與專案型品牌成效總覽</div>
        <div class="slide-tag">國際牌 · 春風 · SNOWS · 3COINS</div>
      </div>
      <div class="cols-2">
        <div class="box">
          <div class="box-title"><span>🚀 高效潛力 RMN 品牌</span><span class="slide-tag">可考慮加碼</span></div>
          <table>
            <thead><tr><th>品牌</th><th>來源</th><th class="num">花費</th><th class="num">GMV</th><th class="num">ROAS</th></tr></thead>
            <tbody>
              <tr>
                <td><b>國際牌</b></td><td>momo 代操</td>
                <td class="num">{fmt_curr(panasonic['spend'])}</td>
                <td class="num">{fmt_curr(panasonic['gmv'])}</td>
                <td class="num text-green"><b>{fmt_roas(panasonic['roas'])}</b></td>
              </tr>
              <tr>
                <td><b>春風</b></td><td>momo 寄倉</td>
                <td class="num">{fmt_curr(andante['spend'])}</td>
                <td class="num">{fmt_curr(andante['gmv'])}</td>
                <td class="num text-green"><b>{fmt_roas(andante['roas'])}</b></td>
              </tr>
            </tbody>
          </table>
          <div class="insight-bar" style="margin-top:auto;">
            • <b>國際牌</b>：1–4 月與 6 月投放，平均 CPC 僅 NT$ 3.1、整體 ROAS 高達 <b>18.12</b>，下半年尚未投放，具顯著放量空間。<br/>
            • <b>春風</b>：9 月起量、11 月雙11 ROAS 達 <b>15.76（CVR 16.2%）</b>，民生消耗品轉換極穩健。
          </div>
        </div>
        <div class="box">
          <div class="box-title"><span>📣 品牌快閃與曝光型專案</span><span class="slide-tag" style="background:#ede9fe;color:#6d28d9;">以觸及／互動為 KPI</span></div>
          <table>
            <thead><tr><th>品牌</th><th>來源</th><th class="num">花費</th><th class="num">曝光數</th><th class="num">CPM</th></tr></thead>
            <tbody>
              <tr>
                <td><b>SNOWS</b></td><td>Meta 品牌自操</td>
                <td class="num">{fmt_curr(snows['spend'])}</td>
                <td class="num">{snows['impressions']:,}</td>
                <td class="num">NT$ {snows['cpm']:.1f}</td>
              </tr>
              <tr>
                <td><b>3COINS</b></td><td>廣代 TAmedia</td>
                <td class="num">{fmt_curr(coins3['spend'])}</td>
                <td class="num">{coins3['impressions']:,}</td>
                <td class="num">NT$ {coins3['cpm']:.1f}</td>
              </tr>
            </tbody>
          </table>
          <div class="insight-bar" style="margin-top:auto;">
            • <b>SNOWS</b>：2026/01–04 配合台南／台北南西快閃店，累積曝光 <b>232 萬次</b>，CPM 僅 NT$ 22，有效支撐線下快閃人流。<br/>
            • <b>3COINS</b>：11 月 TAmedia 社群曝光（FB/IG/Threads），4 天達成 <b>42.5 萬曝光、35.4 萬觸及</b>（CPM NT$ 47）。
          </div>
        </div>
      </div>
      <div class="slide-footer">
        <span>潛力成長品牌與曝光專案總覽</span>
        <span>8 / 9</span>
      </div>
    </section>

    <!-- Slide 9: Strategic Recommendations -->
    <section class="slide slide-dark">
      <div class="slide-header" style="border-bottom-color:rgba(255,255,255,0.2);">
        <div class="slide-title" style="color:#fff;">關鍵洞察與次期預算／檔期優化建議</div>
        <div class="slide-tag" style="background:rgba(255,255,255,0.18);color:#fff;">Action Plan</div>
      </div>
      <div class="action-grid">
        <div class="action-card">
          <h3>1. 穩固高投報雙引擎，大檔提前蓄水</h3>
          <p>法國皇家（ROAS 24.5）與飛利浦寄倉（ROAS 29.7+）在雙11 雙雙突破 ROAS 49–51。建議 2027 大檔（母親節、618、雙11）提前 7–10 天鎖定高轉換關鍵字與加購受眾，進一步放大 GMV。</p>
        </div>
        <div class="action-card">
          <h3>2. 重配 THREE／AESTURA 站內外預算比</h3>
          <p>實測 momo RMN ROAS 為廣代 CPAS 的 4–5 倍。建議維持 RMN 常態基礎盤（勿中斷），廣代 TAmedia 則聚焦 1P 館舊客／競品受眾與大檔新品拉新，暫緩低轉換的 3P 投放。</p>
        </div>
        <div class="action-card">
          <h3>3. 補齊特福站外導流歸因與加碼潛力品牌</h3>
          <p>特福雙11 Meta 代操導流成本極低（CPC NT$ 1.6），後續建議搭配 UTM／momo 站外追蹤碼衡量實際帶動業績；同時針對高 ROAS 的<b>春風（12.5）與國際牌（18.1）</b>評估擴大月預算。</p>
        </div>
        <div class="action-card">
          <h3>4. 週／月自動化更新機制已就緒</h3>
          <p>Google Drive 原始報表更新後，只需執行單一腳本即可自動同步更新<b>互動式 Dashboard</b>、<b>HTML 簡報</b>與<b>Google 可編輯簡報</b>，後續可隨時增補各品牌專屬促銷檔期進行追蹤。</p>
        </div>
      </div>
      <div class="slide-footer">
        <span>感謝聆聽｜簡報數據更新時間：{data['generated_at']}</span>
        <span>9 / 9</span>
      </div>
    </section>

  </div>

  <div class="controls">
    <div class="nav-btns">
      <button class="nav-btn" id="btnPrev">← 上一頁</button>
      <button class="nav-btn" id="btnNext">下一頁 →</button>
      <span id="slideCounter" style="margin-left:8px;font-weight:600;">1 / 9</span>
    </div>
    <div class="progress-bar"><div class="progress-fill" id="progressFill" style="width:11.1%"></div></div>
    <div class="nav-btns">
      <a class="nav-btn" href="dashboard.html" style="text-decoration:none;">📊 返回 Dashboard</a>
      <button class="nav-btn" onclick="window.print()">🖨️ 列印 / 匯出 PDF</button>
    </div>
  </div>

  <script>
    const CHART_DATA = {chart_payload};
    const slides = Array.from(document.querySelectorAll('.slide'));
    let current = 0;

    function showSlide(idx) {{
      current = Math.max(0, Math.min(slides.length - 1, idx));
      slides.forEach((s, i) => s.classList.toggle('active', i === current));
      document.getElementById('slideCounter').textContent = `${{current + 1}} / ${{slides.length}}`;
      document.getElementById('progressFill').style.width = `${{((current + 1) / slides.length) * 100}}%`;
    }}

    document.getElementById('btnPrev').addEventListener('click', () => showSlide(current - 1));
    document.getElementById('btnNext').addEventListener('click', () => showSlide(current + 1));
    document.addEventListener('keydown', (e) => {{
      if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') showSlide(current + 1);
      if (e.key === 'ArrowLeft' || e.key === 'PageUp') showSlide(current - 1);
      if (e.key === 'Home') showSlide(0);
      if (e.key === 'End') showSlide(slides.length - 1);
    }});

    // Slide 4: Monthly Trend Chart
    new Chart(document.getElementById('slideMonthlyChart').getContext('2d'), {{
      data: {{
        labels: CHART_DATA.months.map((m, i) => [m, CHART_DATA.camps[i]]),
        datasets: [
          {{ type: 'bar', label: 'momo RMN', data: CHART_DATA.rmn, backgroundColor: '#2563eb', stack: 's', yAxisID: 'y', borderRadius: 3 }},
          {{ type: 'bar', label: '廣代 TAmedia', data: CHART_DATA.tamedia, backgroundColor: '#f59e0b', stack: 's', yAxisID: 'y', borderRadius: 3 }},
          {{ type: 'bar', label: 'Meta 廣告', data: CHART_DATA.meta, backgroundColor: '#8b5cf6', stack: 's', yAxisID: 'y', borderRadius: 3 }},
          {{ type: 'line', label: '整體 ROAS', data: CHART_DATA.roas, borderColor: '#059669', backgroundColor: '#059669', borderWidth: 2.5, pointRadius: 4, tension: 0.25, yAxisID: 'y1' }},
        ],
      }},
      options: {{
        responsive: true, maintainAspectRatio: false,
        scales: {{
          x: {{ stacked: true, grid: {{ display: false }} }},
          y: {{ stacked: true, position: 'left', ticks: {{ callback: v => (v/10000)+'萬' }}, grid: {{ color: '#f1f5f9' }} }},
          y1: {{ position: 'right', grid: {{ drawOnChartArea: false }}, beginAtZero: true }},
        }},
      }},
    }});

    // Slide 5: Royal Canin Chart
    new Chart(document.getElementById('slideRcChart').getContext('2d'), {{
      data: {{
        labels: CHART_DATA.rc_months.map((m, i) => [m, CHART_DATA.camps[i] || '']),
        datasets: [
          {{ type: 'bar', label: '法國皇家月花費', data: CHART_DATA.rc_spend, backgroundColor: '#3b82f6', yAxisID: 'y', borderRadius: 4 }},
          {{ type: 'line', label: '月 ROAS', data: CHART_DATA.rc_roas, borderColor: '#059669', backgroundColor: '#059669', borderWidth: 2.5, pointRadius: 4, tension: 0.25, yAxisID: 'y1' }},
        ],
      }},
      options: {{
        responsive: true, maintainAspectRatio: false,
        scales: {{
          x: {{ grid: {{ display: false }} }},
          y: {{ position: 'left', ticks: {{ callback: v => (v/10000)+'萬' }}, grid: {{ color: '#f1f5f9' }} }},
          y1: {{ position: 'right', grid: {{ drawOnChartArea: false }}, beginAtZero: true }},
        }},
      }},
    }});
  </script>
</body>
</html>
"""

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✅ 已產出 HTML 簡報：{OUT_PATH}（{OUT_PATH.stat().st_size:,} bytes）")


if __name__ == "__main__":
    build_presentation()
