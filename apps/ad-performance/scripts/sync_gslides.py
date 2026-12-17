#!/usr/bin/env python3
"""
讀取 data/processed/ad_performance_2026.json，自動建立或原地更新 Google Drive
「廣告成效dashboard」資料夾內的固定 Google Slides 可編輯簡報（連結不變）。
"""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

APP_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = APP_DIR / "data" / "processed" / "ad_performance_2026.json"
CONFIG_PATH = APP_DIR / "config" / "gslides_config.json"

DRIVE_FOLDER_ID = "1gyy7siBp70wJpeEvKLymUaBdUBMfth1Z"
DECK_TITLE = "2026 全年品牌廣告投放與成效總覽報告"
FONT = "Noto Sans TC"


def run_cmd(cmd):
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"指令執行失敗：{' '.join(cmd)}\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}")
    return res.stdout


def fmt_curr(n):
    return f"${round(n):,}"


def fmt_wan(n):
    if n >= 10000:
        return f"${n / 10000:,.1f}萬"
    return f"${round(n):,}"


def fmt_roas(n):
    return f"{n:.2f}" if n > 0 else "—"


def get_brand(data, name):
    for b in data["by_brand"]:
        if b["brand"] == name:
            return b
    return {
        "brand": name, "spend": 0, "gmv": 0, "roas": 0, "orders": 0,
        "clicks": 0, "impressions": 0, "ctr": 0, "cpc": 0, "cpm": 0, "cvr": 0,
        "spend_share": 0, "gmv_share": 0, "sources": [], "breakdown": [],
    }


def add_header(ops, slide_id, title, tag, dark=False):
    fg = "#FFFFFF" if dark else "#0F172A"
    bar_c = "#3B82F6" if dark else "#1E3A8A"
    tag_bg = "#1E40AF" if dark else "#DBEAFE"
    tag_fg = "#FFFFFF" if dark else "#1D4ED8"
    ops.append({
        "op": "add-textbox", "slide": slide_id, "text": title,
        "x": 30, "y": 14, "width": 470, "height": 34,
        "font_size": 18, "bold": True, "color": fg, "font_family": FONT,
    })
    ops.append({
        "op": "add-textbox", "slide": slide_id, "text": tag,
        "x": 505, "y": 17, "width": 185, "height": 26,
        "font_size": 8.5, "bold": True, "color": tag_fg,
        "background_color": tag_bg, "font_family": FONT,
        "alignment": "center", "content_alignment": "MIDDLE",
    })
    ops.append({
        "op": "add-shape", "slide": slide_id, "shape_type": "RECTANGLE",
        "x": 30, "y": 51, "width": 660, "height": 2, "background_color": bar_c,
    })


def add_footer(ops, slide_id, left_text, page_num, dark=False):
    c = "#94A3B8" if dark else "#64748B"
    ops.append({
        "op": "add-textbox", "slide": slide_id, "text": left_text,
        "x": 30, "y": 382, "width": 560, "height": 18,
        "font_size": 8, "color": c, "font_family": FONT,
    })
    ops.append({
        "op": "add-textbox", "slide": slide_id, "text": f"{page_num} / 9",
        "x": 620, "y": 382, "width": 70, "height": 18,
        "font_size": 8, "color": c, "font_family": FONT, "alignment": "right",
    })


def add_kpi_card(ops, slide_id, x, y, w, h, label, value, sub, accent="#2563EB"):
    ops.append({
        "op": "add-shape", "slide": slide_id, "shape_type": "RECTANGLE",
        "x": x, "y": y, "width": w, "height": h,
        "background_color": "#FFFFFF",
    })
    ops.append({
        "op": "add-shape", "slide": slide_id, "shape_type": "RECTANGLE",
        "x": x, "y": y, "width": w, "height": 4,
        "background_color": accent,
    })
    ops.append({
        "op": "add-textbox", "slide": slide_id, "text": label,
        "x": x + 8, "y": y + 8, "width": w - 16, "height": 18,
        "font_size": 9, "bold": True, "color": "#64748B", "font_family": FONT,
    })
    ops.append({
        "op": "add-textbox", "slide": slide_id, "text": value,
        "x": x + 8, "y": y + 25, "width": w - 16, "height": 28,
        "font_size": 18, "bold": True, "color": "#0F172A", "font_family": FONT,
    })
    ops.append({
        "op": "add-textbox", "slide": slide_id, "text": sub,
        "x": x + 8, "y": y + 52, "width": w - 16, "height": 18,
        "font_size": 8.5, "color": "#475569", "font_family": FONT,
    })


def add_table_ops(ops, slide_id, table_id, headers, rows, x, y, w, h, font_size=9, header_bg="#1E3A8A"):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    ops.append({
        "op": "add-table", "slide": slide_id, "id": table_id,
        "rows": n_rows, "cols": n_cols, "x": x, "y": y, "width": w, "height": h,
    })
    for c, htext in enumerate(headers):
        ops.append({
            "op": "set-table-cell", "table": table_id, "row": 0, "col": c,
            "text": str(htext), "bold": True, "color": "#FFFFFF",
            "background_color": header_bg, "font_size": font_size, "font_family": FONT,
        })
    for r_idx, row in enumerate(rows, start=1):
        bg = "#F1F5F9" if r_idx % 2 == 0 else "#FFFFFF"
        for c, val in enumerate(row):
            ops.append({
                "op": "set-table-cell", "table": table_id, "row": r_idx, "col": c,
                "text": str(val), "color": "#0F172A",
                "background_color": bg, "font_size": font_size, "font_family": FONT,
                "bold": (c == 0),
            })


def build_batch_ops(data, slide_ids):
    """建立 9 頁簡報的完整 batch 操作列表。"""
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

    peak_spend_mo = max(by_month, key=lambda x: x["spend"])
    peak_roas_mo = max(by_month, key=lambda x: x["roas"])

    ops = []

    # ---------------------------------------------------------
    # Slide 1: Cover (dark)
    # ---------------------------------------------------------
    s1 = slide_ids[0]
    ops.append({"op": "set-background", "slide": s1, "color": "#0F172A"})
    ops.append({
        "op": "add-textbox", "slide": s1,
        "text": "EXECUTIVE AD PERFORMANCE REPORT · 2026",
        "x": 45, "y": 48, "width": 320, "height": 24,
        "font_size": 10, "bold": True, "color": "#93C5FD",
        "background_color": "#1E3A8A", "font_family": FONT,
        "alignment": "center", "content_alignment": "MIDDLE",
    })
    ops.append({
        "op": "add-textbox", "slide": s1,
        "text": "2026 全年品牌廣告投放與成效總覽報告",
        "x": 45, "y": 86, "width": 630, "height": 58,
        "font_size": 30, "bold": True, "color": "#FFFFFF", "font_family": FONT,
    })
    ops.append({
        "op": "add-textbox", "slide": s1,
        "text": "依品牌彙整全年投放金額與轉換成效｜區分 momo RMN、廣代 TAmedia、Meta 廣告來源\n優先檢視高投放核心品牌，並對照台灣電商年度主要檔期與促銷節點",
        "x": 45, "y": 150, "width": 620, "height": 48,
        "font_size": 12.5, "color": "#CBD5E1", "font_family": FONT, "line_spacing": 145,
    })
    ops.append({
        "op": "add-shape", "slide": s1, "shape_type": "RECTANGLE",
        "x": 45, "y": 212, "width": 160, "height": 3, "background_color": "#3B82F6",
    })
    cover_stats = [
        ("資料涵蓋期間", data["month_range"]),
        ("全年總花費", fmt_wan(ov["spend"])),
        ("全年總 GMV", fmt_wan(ov["gmv"])),
        ("整體 ROAS", f"{ov['roas']:.2f}"),
    ]
    for i, (k, v) in enumerate(cover_stats):
        cx = 45 + i * 162
        ops.append({
            "op": "add-shape", "slide": s1, "shape_type": "RECTANGLE",
            "x": cx, "y": 240, "width": 150, "height": 78, "background_color": "#1E293B",
        })
        ops.append({
            "op": "add-textbox", "slide": s1, "text": k,
            "x": cx + 10, "y": 250, "width": 130, "height": 20,
            "font_size": 10, "color": "#93C5FD", "font_family": FONT,
        })
        ops.append({
            "op": "add-textbox", "slide": s1, "text": v,
            "x": cx + 8, "y": 272, "width": 134, "height": 34,
            "font_size": 13.5 if len(v) > 10 else 18, "bold": True, "color": "#FFFFFF",
            "font_family": FONT, "content_alignment": "MIDDLE",
        })
    add_footer(ops, s1, f"彙整：Vivian｜自動同步自 Google Drive「廣告成效dashboard」｜更新時間：{data['generated_at']}", 1, dark=True)
    ops.append({"op": "set-notes", "slide": s1, "text": "2026 全年品牌廣告投放與成效總覽封面，由自動化腳本同步自 Google Drive 最新資料。"})

    # ---------------------------------------------------------
    # Slide 2: Overall KPI & Source Split
    # ---------------------------------------------------------
    s2 = slide_ids[1]
    ops.append({"op": "set-background", "slide": s2, "color": "#F8FAFC"})
    add_header(ops, s2, "全年核心總覽與投放來源結構", "總覽 KPI × 來源拆解")
    add_kpi_card(ops, s2, 30, 68, 155, 74, "全年總投放花費", fmt_wan(ov["spend"]), fmt_curr(ov["spend"]), "#2563EB")
    add_kpi_card(ops, s2, 198, 68, 155, 74, "全年廣告營收 GMV", fmt_wan(ov["gmv"]), fmt_curr(ov["gmv"]), "#059669")
    add_kpi_card(ops, s2, 366, 68, 155, 74, "整體 ROAS", f"{ov['roas']:.2f}", f"有歸因 ROAS：{ov['tracked_roas']:.2f}", "#0891B2")
    add_kpi_card(ops, s2, 534, 68, 156, 74, "總訂單數", f"{ov['orders']:,} 筆", f"CTR {ov['ctr']:.2f}%｜CPC ${ov['cpc']:.1f}", "#F59E0B")

    src_notes = {
        "momo RMN": "主力營收引擎，站內高轉換收割",
        "廣代 TAmedia": "THREE/AESTURA CPAS + 3COINS 曝光",
        "Meta 廣告": "雙11 特福代操 + SNOWS 快閃曝光",
    }
    src_rows = [
        [s["source_group"], fmt_curr(s["spend"]), f"{s['spend_share']:.1f}%", fmt_curr(s["gmv"]),
         f"{s['gmv_share']:.1f}%", fmt_roas(s["roas"]), src_notes.get(s["source_group"], "")]
        for s in by_source
    ]
    add_table_ops(
        ops, s2, "TBL_SRC",
        ["廣告來源", "總花費", "花費占比", "營收 GMV", "GMV 占比", "ROAS", "管道定位"],
        src_rows, x=30, y=148, w=660, h=122, font_size=8.5,
    )
    ops.append({
        "op": "add-textbox", "slide": s2,
        "text": f"📌 重點摘要：momo RMN 佔全年總花費 {by_source[0]['spend_share']:.1f}%，貢獻 {by_source[0]['gmv_share']:.1f}% 營收（ROAS {by_source[0]['roas']:.2f}）；廣代 TAmedia（{by_source[1]['spend_share']:.1f}%）與 Meta 廣告（{by_source[2]['spend_share']:.1f}%）以站外導流、拉新與大檔曝光為主。",
        "x": 30, "y": 322, "width": 660, "height": 50,
        "font_size": 9.5, "color": "#1E293B", "background_color": "#EFF6FF",
        "font_family": FONT, "content_alignment": "MIDDLE", "line_spacing": 125,
    })
    add_footer(ops, s2, "2026 品牌廣告投放與成效總覽", 2)

    # ---------------------------------------------------------
    # Slide 3: Brand Ranking
    # ---------------------------------------------------------
    s3 = slide_ids[2]
    ops.append({"op": "set-background", "slide": s3, "color": "#F8FAFC"})
    add_header(ops, s3, "品牌全年投放排行（優先檢視高投放品牌）", f"Top 4 佔花費 {top4_share:.1f}%")
    op_suffix = {
        "法國皇家": " [指定廣代]",
        "飛利浦": " [品牌自操]",
    }
    brand_rows = [
        [f"#{i} {b['brand']}{op_suffix.get(b['brand'], '')}", " / ".join(b["sources"]).replace("廣代 TAmedia", "TAmedia").replace("momo RMN", "RMN"), fmt_curr(b["spend"]),
         f"{b['spend_share']:.1f}%", fmt_curr(b["gmv"]), f"{b['orders']:,}", fmt_roas(b["roas"])]
        for i, b in enumerate(by_brand, 1)
    ]
    add_table_ops(
        ops, s3, "TBL_BRAND",
        ["品牌排名", "來源", "總花費", "占比", "營收 GMV", "訂單數", "ROAS"],
        brand_rows, x=30, y=58, w=660, h=225, font_size=7.5,
    )
    ops.append({
        "op": "add-textbox", "slide": s3,
        "text": f"📌 高投放聚焦：Top 4（法國皇家、特福、飛利浦、THREE）佔總花費 {top4_share:.1f}%。法國皇家（品牌指定廣告代理商操作，ROAS {rc['roas']:.2f}）與飛利浦（品牌自操，ROAS {philips['roas']:.2f}）為主力引擎；特福（{tefal['roas']:.2f}）與 THREE（{three['roas']:.2f}）優先優化。",
        "x": 30, "y": 328, "width": 660, "height": 48,
        "font_size": 9, "color": "#1E293B", "background_color": "#EFF6FF",
        "font_family": FONT, "content_alignment": "MIDDLE", "line_spacing": 125,
    })
    add_footer(ops, s3, "同品牌寄倉與買斷已合併計算，細分拆解詳見第 6–7 頁", 3)

    # ---------------------------------------------------------
    # Slide 4: Monthly Trend vs Campaigns
    # ---------------------------------------------------------
    s4 = slide_ids[3]
    ops.append({"op": "set-background", "slide": s4, "color": "#F8FAFC"})
    add_header(ops, s4, "全年月份投放趨勢 × 電商檔期與促銷對照", "月度總表 × 大檔檢視")
    mo_rows = [
        [m["month"], m["campaign_short"][:6],
         fmt_wan(m["spend_by_source"].get("momo RMN", 0)),
         fmt_wan(m["spend_by_source"].get("廣代 TAmedia", 0)),
         fmt_wan(m["spend_by_source"].get("Meta 廣告", 0)),
         fmt_wan(m["spend"]), fmt_wan(m["gmv"]), fmt_roas(m["roas"])]
        for m in by_month
    ]
    add_table_ops(
        ops, s4, "TBL_MONTH",
        ["月份", "檔期", "RMN", "廣代", "Meta", "月總花費", "月 GMV", "ROAS"],
        mo_rows, x=30, y=56, w=660, h=242, font_size=7.5,
    )
    ops.append({
        "op": "add-textbox", "slide": s4,
        "text": f"📌 檔期洞察：單月花費高峰為 {peak_spend_mo['month']}（{peak_spend_mo['campaign_short']}，{fmt_wan(peak_spend_mo['spend'])}）；ROAS 高峰為 {peak_roas_mo['month']}（{peak_roas_mo['campaign_short']}，ROAS {peak_roas_mo['roas']:.2f}）。5 月母親節、6 月 618 與 11 月雙11 顯著放大營收。",
        "x": 30, "y": 334, "width": 660, "height": 42,
        "font_size": 9, "color": "#1E293B", "background_color": "#EFF6FF",
        "font_family": FONT, "content_alignment": "MIDDLE", "line_spacing": 120,
    })
    add_footer(ops, s4, "檔期設定可於 config/campaigns.json 隨時增補品牌專屬活動", 4)

    # ---------------------------------------------------------
    # Slide 5: Deep Dive - Royal Canin
    # ---------------------------------------------------------
    s5 = slide_ids[4]
    ops.append({"op": "set-background", "slide": s5, "color": "#F8FAFC"})
    add_header(ops, s5, "高投放品牌深潛（一）：法國皇家（momo RMN）", f"花費 #1｜品牌指定廣代操作")
    add_kpi_card(ops, s5, 30, 66, 155, 72, "全年總花費", fmt_wan(rc["spend"]), "品牌指定廣告代理商操作", "#2563EB")
    add_kpi_card(ops, s5, 198, 66, 155, 72, "全年總 GMV", fmt_wan(rc["gmv"]), f"佔公司 GMV {rc['gmv_share']:.1f}%", "#059669")
    add_kpi_card(ops, s5, 366, 66, 155, 72, "全年平均 ROAS", f"{rc['roas']:.2f}", "雙11 單月最高 49.75", "#0891B2")
    add_kpi_card(ops, s5, 534, 66, 156, 72, "成交訂單 / CVR", f"{rc['orders']:,} 筆", f"平均 CVR {rc['cvr']:.1f}%", "#F59E0B")

    rc_recs = sorted([r for r in data["records"] if r["brand"] == "法國皇家"], key=lambda x: x["month"])
    # 挑選 6 個關鍵檔期月份呈現，保持表格清爽好讀
    key_months = {"2026-01", "2026-03", "2026-05", "2026-06", "2026-08", "2026-11"}
    rc_rows = [
        [r["month"], r["campaign_short"], fmt_curr(r["budget"]), fmt_curr(r["spend"]),
         fmt_wan(r["gmv"]), f"{r['orders']:,}", f"{r['cvr']:.1f}%", f"{r['roas']:.2f}"]
        for r in rc_recs if r["month"] in key_months
    ]
    add_table_ops(
        ops, s5, "TBL_RC",
        ["關鍵月份", "對應檔期", "月預算", "實際花費", "營收 GMV", "訂單數", "CVR", "ROAS"],
        rc_rows, x=30, y=144, w=660, h=148, font_size=8.5,
    )
    ops.append({
        "op": "add-textbox", "slide": s5,
        "text": "📌 洞察：5 月母親節創單月花費高峰（$39.2萬，GMV $702萬）；7–10 月收斂預算仍維持 ROAS 18–25；11 月雙11 僅花 $16.4萬即創造 $817.6萬 GMV（ROAS 49.75、CVR 50.2%），寵物囤貨大檔爆發力極強。",
        "x": 30, "y": 324, "width": 660, "height": 50,
        "font_size": 9.5, "color": "#1E293B", "background_color": "#EFF6FF",
        "font_family": FONT, "content_alignment": "MIDDLE", "line_spacing": 130,
    })
    add_footer(ops, s5, "高投放品牌深潛：法國皇家（完整 11 個月數據詳見互動式 Dashboard）", 5)

    # ---------------------------------------------------------
    # Slide 6: Deep Dive - Tefal & Philips
    # ---------------------------------------------------------
    s6 = slide_ids[5]
    ops.append({"op": "set-background", "slide": s6, "color": "#F8FAFC"})
    add_header(ops, s6, "高投放品牌深潛（二）：特福 & 飛利浦", "寄倉 vs 買斷 × Meta 代操")

    # Left: Tefal
    ops.append({
        "op": "add-textbox", "slide": s6,
        "text": f"🍳 特福（花費 #2｜總花費 {fmt_wan(tefal['spend'])}｜ROAS {tefal['roas']:.2f}）",
        "x": 30, "y": 66, "width": 320, "height": 26,
        "font_size": 12, "bold": True, "color": "#1E3A8A", "font_family": FONT,
    })
    tefal_rows = [
        [bd["source_detail"].replace("momo RMN", "RMN").replace("Meta 廣告", "Meta"),
         fmt_wan(bd["spend"]), fmt_wan(bd["gmv"]), fmt_roas(bd["roas"])]
        for bd in tefal["breakdown"]
    ]
    add_table_ops(
        ops, s6, "TBL_TEFAL",
        ["細分管道", "花費", "GMV", "ROAS"],
        tefal_rows, x=30, y=94, w=320, h=110, font_size=8.5,
    )
    ops.append({
        "op": "add-textbox", "slide": s6,
        "text": "• 寄倉與買斷 RMN ROAS 約 4.8–5.3，618（$11萬）與雙11（$13.8萬）為兩大高峰。\n• 雙11 另投入 $9.8萬 Meta 代操導流（氣炸鍋／火氧機，CPC 僅 $1.6），因無站內歸因拉低帳面 ROAS。",
        "x": 30, "y": 248, "width": 320, "height": 122,
        "font_size": 9.5, "color": "#334155", "background_color": "#FFFFFF",
        "font_family": FONT, "line_spacing": 135,
    })

    # Right: Philips
    ops.append({
        "op": "add-textbox", "slide": s6,
        "text": f"⚡ 飛利浦（花費 #3｜品牌自操｜ROAS {philips['roas']:.2f}）",
        "x": 370, "y": 64, "width": 320, "height": 26,
        "font_size": 11, "bold": True, "color": "#059669", "font_family": FONT,
    })
    philips_rows = [
        [bd["source_detail"].replace("momo RMN", "RMN"),
         fmt_wan(bd["spend"]), fmt_wan(bd["gmv"]), fmt_roas(bd["roas"])]
        for bd in philips["breakdown"]
    ]
    add_table_ops(
        ops, s6, "TBL_PHILIPS",
        ["細分管道", "花費", "GMV", "ROAS"],
        philips_rows, x=370, y=94, w=320, h=110, font_size=8.5, header_bg="#047857",
    )
    ops.append({
        "op": "add-textbox", "slide": s6,
        "text": "• 操作權責：飛利浦廣告由品牌自操。\n• 寄倉表現極度亮眼：全年 ROAS 近 30，11 月雙11 單月更創下 ROAS 51.89、GMV $603.5萬。\n• 買斷帳戶 ROAS 亦達 9.5+（11 月衝上 25.28），建議後續大檔優先加碼寄倉主力品預算。",
        "x": 370, "y": 248, "width": 320, "height": 122,
        "font_size": 9.5, "color": "#334155", "background_color": "#FFFFFF",
        "font_family": FONT, "line_spacing": 135,
    })
    add_footer(ops, s6, "高投放品牌深潛：特福 & 飛利浦", 6)

    # ---------------------------------------------------------
    # Slide 7: Cross-Source Comparison - THREE & AESTURA
    # ---------------------------------------------------------
    s7 = slide_ids[6]
    ops.append({"op": "set-background", "slide": s7, "color": "#F8FAFC"})
    add_header(ops, s7, "跨來源成效對照：momo RMN vs 廣代 TAmedia", "美妝保養跨管道實測")

    ops.append({
        "op": "add-textbox", "slide": s7,
        "text": f"🌿 THREE（花費 #4｜總花費 {fmt_wan(three['spend'])}｜ROAS {three['roas']:.2f}）",
        "x": 30, "y": 66, "width": 320, "height": 26,
        "font_size": 12, "bold": True, "color": "#1E3A8A", "font_family": FONT,
    })
    three_rows = [
        [bd["source_detail"].replace("廣代 TAmedia", "TAmedia").replace("momo RMN", "RMN"),
         fmt_wan(bd["spend"]), fmt_wan(bd["gmv"]), f"{bd['orders']}", fmt_roas(bd["roas"])]
        for bd in three["breakdown"]
    ]
    add_table_ops(
        ops, s7, "TBL_THREE",
        ["管道", "花費", "GMV", "訂單", "ROAS"],
        three_rows, x=30, y=94, w=320, h=104, font_size=8.5,
    )
    ops.append({
        "op": "add-textbox", "slide": s7,
        "text": "• momo RMN ROAS 達 6.32，為廣代 TAmedia CPAS（1.23）的 5 倍以上。\n• 5–9 月曾暫停 RMN，10–11 月重啟後立即回穩 ROAS 6.4；建議維持 RMN 常態盤，CPAS 則精簡低效新客受眾。",
        "x": 30, "y": 248, "width": 320, "height": 122,
        "font_size": 9.5, "color": "#334155", "background_color": "#FFFFFF",
        "font_family": FONT, "line_spacing": 135,
    })

    ops.append({
        "op": "add-textbox", "slide": s7,
        "text": f"💧 AESTURA 璦絲特蘭（總花費 {fmt_wan(aestura['spend'])}｜ROAS {aestura['roas']:.2f}）",
        "x": 370, "y": 64, "width": 320, "height": 26,
        "font_size": 11.5, "bold": True, "color": "#1E3A8A", "font_family": FONT,
    })
    aest_rows = [
        [bd["source_detail"].replace("廣代 TAmedia", "TAmedia").replace("momo RMN", "RMN"),
         fmt_wan(bd["spend"]), fmt_wan(bd["gmv"]), f"{bd['orders']}", fmt_roas(bd["roas"])]
        for bd in aestura["breakdown"]
    ]
    add_table_ops(
        ops, s7, "TBL_AEST",
        ["管道", "花費", "GMV", "訂單", "ROAS"],
        aest_rows, x=370, y=94, w=320, h=110, font_size=8.5,
    )
    ops.append({
        "op": "add-textbox", "slide": s7,
        "text": "• 1–4 月同期操作實測：momo RMN ROAS 8.86 ＞ TAmedia 1P 3.16 ＞ TAmedia 3P 0.95。\n• 3P 館轉換偏弱（2 月、4 月均為 0 筆訂單），後續若重啟廣代建議集中 1P 旗艦館與舊客／競品受眾。",
        "x": 370, "y": 248, "width": 320, "height": 122,
        "font_size": 9.5, "color": "#334155", "background_color": "#FFFFFF",
        "font_family": FONT, "line_spacing": 135,
    })
    add_footer(ops, s7, "跨來源比較：RMN 主攻站內收割，TAmedia CPAS 需嚴控受眾與 CPC", 7)

    # ---------------------------------------------------------
    # Slide 8: Potential & Project Brands
    # ---------------------------------------------------------
    s8 = slide_ids[7]
    ops.append({"op": "set-background", "slide": s8, "color": "#F8FAFC"})
    add_header(ops, s8, "潛力成長與曝光型專案品牌總覽", "國際牌 · 春風 · SNOWS · 3COINS")

    ops.append({
        "op": "add-textbox", "slide": s8, "text": "🚀 高效潛力 RMN 品牌（建議評估加碼）",
        "x": 30, "y": 66, "width": 320, "height": 24,
        "font_size": 12, "bold": True, "color": "#059669", "font_family": FONT,
    })
    add_table_ops(
        ops, s8, "TBL_POT",
        ["品牌", "來源", "花費", "GMV", "ROAS"],
        [
            ["國際牌", "momo代操", fmt_wan(panasonic["spend"]), fmt_wan(panasonic["gmv"]), fmt_roas(panasonic["roas"])],
            ["春風", "momo寄倉", fmt_wan(andante["spend"]), fmt_wan(andante["gmv"]), fmt_roas(andante["roas"])],
        ],
        x=30, y=94, w=320, h=100, font_size=9, header_bg="#047857",
    )
    ops.append({
        "op": "add-textbox", "slide": s8,
        "text": "• 國際牌：上半年投放 CPC 僅 $3.1、整體 ROAS 18.12，下半年尚未投放，放量空間大。\n• 春風：9 月起量，11 月雙11 ROAS 達 15.76（CVR 16.2%），消耗品轉換穩健。",
        "x": 30, "y": 208, "width": 320, "height": 152,
        "font_size": 10, "color": "#334155", "background_color": "#FFFFFF",
        "font_family": FONT, "line_spacing": 145,
    })

    ops.append({
        "op": "add-textbox", "slide": s8, "text": "📣 品牌快閃與社群曝光專案（觸及／互動 KPI）",
        "x": 370, "y": 66, "width": 320, "height": 24,
        "font_size": 12, "bold": True, "color": "#6D28D9", "font_family": FONT,
    })
    add_table_ops(
        ops, s8, "TBL_PROJ",
        ["品牌", "來源", "花費", "曝光數", "CPM"],
        [
            ["SNOWS", "Meta自操", fmt_wan(snows["spend"]), f"{snows['impressions']:,}", f"${snows['cpm']:.1f}"],
            ["3COINS", "TAmedia", fmt_wan(coins3["spend"]), f"{coins3['impressions']:,}", f"${coins3['cpm']:.1f}"],
        ],
        x=370, y=94, w=320, h=100, font_size=9, header_bg="#6D28D9",
    )
    ops.append({
        "op": "add-textbox", "slide": s8,
        "text": "• SNOWS：1–4 月配合台南／台北南西快閃店，累積 232 萬曝光（CPM $22），有效帶動線下人流。\n• 3COINS：11 月 TAmedia 社群曝光（FB/IG/Threads），4 天觸及 35.4 萬人。",
        "x": 370, "y": 208, "width": 320, "height": 152,
        "font_size": 10, "color": "#334155", "background_color": "#FFFFFF",
        "font_family": FONT, "line_spacing": 145,
    })
    add_footer(ops, s8, "潛力成長與專案品牌總覽", 8)

    # ---------------------------------------------------------
    # Slide 9: Strategic Recommendations (dark)
    # ---------------------------------------------------------
    s9 = slide_ids[8]
    ops.append({"op": "set-background", "slide": s9, "color": "#0F172A"})
    add_header(ops, s9, "關鍵洞察與次期預算／檔期優化建議", "Action Plan", dark=True)

    actions = [
        ("1. 穩固雙核心引擎，大檔提前蓄水",
         "法國皇家（ROAS 24.5）與飛利浦寄倉（ROAS 29.7+）在雙11 雙雙突破 ROAS 49–51。建議母親節、618、雙11 提前 7–10 天鎖定高轉換字與加購受眾，放大大檔爆發力。"),
        ("2. 重配 THREE／AESTURA 站內外預算比",
         "momo RMN ROAS 為廣代 CPAS 的 4–5 倍。建議維持 RMN 常態基礎盤勿中斷，TAmedia 聚焦 1P 館舊客／競品與新品拉新，暫緩低轉換 3P 投放。"),
        ("3. 補齊特福站外歸因並加碼潛力品牌",
         "特福雙11 Meta 代操 CPC 僅 $1.6，後續建議搭配 UTM／站外追蹤碼衡量實際帶動業績；並針對高 ROAS 的春風（12.5）與國際牌（18.1）評估擴編預算。"),
        ("4. 週／月自動化更新機制已就緒",
         "Google Drive 原始報表更新後，執行一鍵更新腳本即可同步產出最新互動式 Dashboard、HTML 簡報與本份 Google 可編輯簡報，隨時支援週會／月會報告。"),
    ]
    for i, (heading, body) in enumerate(actions):
        col = i % 2
        row = i // 2
        ax = 30 + col * 340
        ay = 72 + row * 148
        ops.append({
            "op": "add-shape", "slide": s9, "shape_type": "RECTANGLE",
            "x": ax, "y": ay, "width": 320, "height": 134, "background_color": "#1E293B",
        })
        ops.append({
            "op": "add-textbox", "slide": s9, "text": heading,
            "x": ax + 14, "y": ay + 12, "width": 292, "height": 26,
            "font_size": 12.5, "bold": True, "color": "#93C5FD", "font_family": FONT,
        })
        ops.append({
            "op": "add-textbox", "slide": s9, "text": body,
            "x": ax + 14, "y": ay + 42, "width": 292, "height": 84,
            "font_size": 10, "color": "#E2E8F0", "font_family": FONT, "line_spacing": 140,
        })
    add_footer(ops, s9, f"感謝聆聽｜數據更新時間：{data['generated_at']}", 9, dark=True)

    return ops


def create_or_update_presentation():
    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)

    pres_id = None
    is_new = False
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        pres_id = cfg.get("presentation_id")

    if not pres_id:
        print(f"🆕 正在建立固定 Google Slides 簡報：{DECK_TITLE}...")
        out = run_cmd(["gslides", "mutate", "create", "--title", DECK_TITLE])
        m = re.search(r"([a-zA-Z0-9_-]{25,})", out)
        if not m:
            raise RuntimeError(f"無法從輸出解析 presentation ID：\n{out}")
        pres_id = m.group(1)
        is_new = True
        print(f"   ✓ 已建立簡報 ID：{pres_id}")

        # 移動至「廣告成效dashboard」資料夾
        print(f"📁 正在將簡報移至「廣告成效dashboard」資料夾...")
        run_cmd(["gdrive", "mutate", "mv", pres_id, DRIVE_FOLDER_ID])
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(
            json.dumps({
                "presentation_id": pres_id,
                "title": DECK_TITLE,
                "folder_id": DRIVE_FOLDER_ID,
                "url": f"https://docs.google.com/presentation/d/{pres_id}/edit",
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # 準備 batch JSON
    batch_ops = []
    old_slide_ids = []

    if is_new:
        # 新建簡報預設只有 1 頁 ID='p'，清除預設 placeholder i0/i1 後再新增 8 頁
        batch_ops.append({"op": "delete-element", "element": "i0"})
        batch_ops.append({"op": "delete-element", "element": "i1"})
        slide_ids = ["p"] + [f"SLIDE_{i}" for i in range(2, 10)]
        for sid in slide_ids[1:]:
            batch_ops.append({"op": "add-slide", "layout": "BLANK", "id": sid})
    else:
        print(f"🔄 正在原地更新既有 Google Slides 簡報（ID：{pres_id}）...")
        existing = json.loads(run_cmd(["gslides", "readonly", "list-slides", pres_id, "--json"]))
        old_slide_ids = [s.get("objectId") or s.get("id") for s in existing if (s.get("objectId") or s.get("id"))]
        slide_ids = [f"NEW_SLIDE_{i}" for i in range(1, 10)]
        for sid in slide_ids:
            batch_ops.append({"op": "add-slide", "layout": "BLANK", "id": sid})

    batch_ops.extend(build_batch_ops(data, slide_ids))

    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as tf:
        json.dump(batch_ops, tf, ensure_ascii=False, indent=2)
        tmp_path = tf.name

    try:
        print(f"📤 正在寫入 9 頁簡報內容（共 {len(batch_ops)} 項批次操作）...")
        res = run_cmd(["gslides", "mutate", "batch", pres_id, "-f", tmp_path, "--json"])
        print("   ✓ 批次寫入成功")
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    # 若為更新模式，刪除舊投影片（確保新投影片已安全寫入後才清除舊版）
    if old_slide_ids:
        for old_id in old_slide_ids:
            run_cmd(["gslides", "mutate", "delete-slide", pres_id, old_id])
        print(f"   ✓ 已清除 {len(old_slide_ids)} 頁舊版投影片（簡報連結維持不變）")

    url = f"https://docs.google.com/presentation/d/{pres_id}/edit"
    print(f"✅ Google 可編輯簡報同步完成：{url}")
    return pres_id, url


if __name__ == "__main__":
    create_or_update_presentation()
