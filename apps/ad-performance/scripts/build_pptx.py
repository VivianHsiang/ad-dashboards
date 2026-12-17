#!/usr/bin/env python3
"""
讀取 data/processed/ad_performance_2026.json，使用 python-pptx 原生精準產出
16:9 寬螢幕可編輯 PowerPoint 簡報（src/2026_品牌廣告投放與成效總覽報告.pptx）。

設計原則：
- 採用 Windows/PowerPoint 內建字型「微軟正黑體 (Microsoft JhengHei)」，避免跨機字型缺失導致跑版。
- 精準計算每頁表格欄寬、列高、邊距與字級，確保所有文字不溢框、不重疊。
"""

import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

APP_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = APP_DIR / "data" / "processed" / "ad_performance_2026.json"
OUT_PATH = APP_DIR / "src" / "2026_品牌廣告投放與成效總覽報告.pptx"

FONT_NAME = "Microsoft JhengHei"

# 色票定義
C_DARK_BG = RGBColor(0x0F, 0x17, 0x2A)
C_DARK_CARD = RGBColor(0x1E, 0x29, 0x3B)
C_LIGHT_BG = RGBColor(0xF8, 0xFA, 0xFC)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_NAVY = RGBColor(0x1E, 0x3A, 0x8A)
C_BLUE = RGBColor(0x25, 0x63, 0xEB)
C_BLUE_LIGHT = RGBColor(0xDB, 0xEA, 0xFE)
C_BLUE_TINT = RGBColor(0xEF, 0xF6, 0xFF)
C_BLUE_SOFT = RGBColor(0x93, 0xC5, 0xFD)
C_GREEN = RGBColor(0x05, 0x96, 0x69)
C_GREEN_DARK = RGBColor(0x04, 0x78, 0x57)
C_CYAN = RGBColor(0x08, 0x91, 0xB2)
C_AMBER = RGBColor(0xF5, 0x9E, 0x0B)
C_PURPLE = RGBColor(0x6D, 0x28, 0xD9)
C_TEXT = RGBColor(0x0F, 0x17, 0x2A)
C_TEXT_SEC = RGBColor(0x33, 0x41, 0x55)
C_TEXT_MUTED = RGBColor(0x64, 0x74, 0x8B)
C_SLATE_LIGHT = RGBColor(0xE2, 0xE8, 0xF0)
C_ROW_ALT = RGBColor(0xF1, 0xF5, 0xF9)
C_BORDER = RGBColor(0xCB, 0xD5, 0xE1)


def fmt_curr(n):
    return f"NT$ {round(n):,}"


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


def set_slide_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def set_run_font(run, size_pt, bold=False, color=C_TEXT):
    run.font.name = FONT_NAME
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = color
    # 明確指定東亞字型，確保中文在 Windows / macOS PowerPoint 均不跑版
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rPr.append(el)
        el.set("typeface", FONT_NAME)


def add_rect(slide, x, y, w, h, fill_color, border_color=None, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        shp.adjustments[0] = 0.06
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if border_color:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(0.75)
    else:
        shp.line.fill.background()
    return shp


def add_textbox(
    slide, x, y, w, h, text, size_pt=12, bold=False, color=C_TEXT,
    align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, fill_color=None,
    border_color=None, pad_x=0.08, pad_y=0.05, line_spacing=1.25
):
    if fill_color is not None or border_color is not None:
        shp = add_rect(slide, x, y, w, h, fill_color or C_WHITE, border_color=border_color)
    else:
        shp = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shp.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(pad_x)
    tf.margin_right = Inches(pad_x)
    tf.margin_top = Inches(pad_y)
    tf.margin_bottom = Inches(pad_y)

    lines = text.split("\n")
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(2) if idx < len(lines) - 1 else Pt(0)
        run = p.add_run()
        run.text = line
        set_run_font(run, size_pt, bold=bold, color=color)
    return shp


def add_header(slide, title, tag, dark=False):
    fg = C_WHITE if dark else C_TEXT
    bar_c = C_BLUE if dark else C_NAVY
    tag_bg = RGBColor(0x1E, 0x40, 0xAF) if dark else C_BLUE_LIGHT
    tag_fg = C_WHITE if dark else C_BLUE

    add_textbox(slide, 0.55, 0.28, 9.2, 0.52, title, size_pt=22, bold=True, color=fg, pad_x=0, pad_y=0)
    add_textbox(
        slide, 9.85, 0.32, 2.93, 0.40, tag,
        size_pt=10.5, bold=True, color=tag_fg,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        fill_color=tag_bg, pad_x=0.06, pad_y=0.02
    )
    add_rect(slide, 0.55, 0.88, 12.23, 0.035, bar_c)


def add_footer(slide, left_text, page_num, dark=False):
    c = RGBColor(0x94, 0xA3, 0xB8) if dark else C_TEXT_MUTED
    add_textbox(slide, 0.55, 7.05, 10.5, 0.30, left_text, size_pt=9.5, color=c, pad_x=0, pad_y=0)
    add_textbox(slide, 11.4, 7.05, 1.38, 0.30, f"{page_num} / 9", size_pt=9.5, color=c, align=PP_ALIGN.RIGHT, pad_x=0, pad_y=0)


def add_kpi_card(slide, x, y, w, h, label, value, sub, accent=C_BLUE, dark=False):
    bg = C_DARK_CARD if dark else C_WHITE
    lbl_c = C_BLUE_SOFT if dark else C_TEXT_MUTED
    val_c = C_WHITE if dark else C_TEXT
    sub_c = C_SLATE_LIGHT if dark else C_TEXT_SEC

    add_rect(slide, x, y, w, h, bg, border_color=None if dark else C_SLATE_LIGHT)
    add_rect(slide, x, y, w, 0.07, accent)
    add_textbox(slide, x + 0.14, y + 0.14, w - 0.28, 0.26, label, size_pt=10.5, bold=True, color=lbl_c, pad_x=0, pad_y=0)
    add_textbox(slide, x + 0.14, y + 0.42, w - 0.28, 0.46, value, size_pt=21, bold=True, color=val_c, pad_x=0, pad_y=0)
    add_textbox(slide, x + 0.14, y + 0.90, w - 0.28, 0.30, sub, size_pt=9.5, color=sub_c, pad_x=0, pad_y=0)


def set_cell_border(cell, color_hex="CBD5E1", width_pt="6350"):
    tcPr = cell._tc.get_or_add_tcPr()
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        ln = tcPr.find(qn(f"a:{edge}"))
        if ln is not None:
            tcPr.remove(ln)
        ln = OxmlElement(f"a:{edge}")
        ln.set("w", width_pt)
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        solidFill = OxmlElement("a:solidFill")
        srgbClr = OxmlElement("a:srgbClr")
        srgbClr.set("val", color_hex)
        solidFill.append(srgbClr)
        ln.append(solidFill)
        tcPr.append(ln)


def add_styled_table(
    slide, x, y, col_widths, headers, rows,
    row_height=0.38, header_height=0.40, font_size=10.5,
    header_bg=C_NAVY, num_cols=None, highlight_rows=None
):
    num_cols = set(num_cols or [])
    highlight_rows = set(highlight_rows or [])
    n_rows = len(rows) + 1
    n_cols = len(headers)
    total_w = sum(col_widths)
    total_h = header_height + row_height * len(rows)

    tbl_shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(total_w), Inches(total_h))
    tbl = tbl_shape.table

    for ci, cw in enumerate(col_widths):
        tbl.columns[ci].width = Inches(cw)

    # Header row
    tbl.rows[0].height = Inches(header_height)
    for ci, h_text in enumerate(headers):
        cell = tbl.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = header_bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.03)
        cell.margin_bottom = Inches(0.03)
        set_cell_border(cell, "1E3A8A", "6350")
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.RIGHT if ci in num_cols else PP_ALIGN.LEFT
        run = p.add_run()
        run.text = str(h_text)
        set_run_font(run, font_size, bold=True, color=C_WHITE)

    # Data rows
    for ri, r_data in enumerate(rows, start=1):
        tbl.rows[ri].height = Inches(row_height)
        is_hl = (ri - 1) in highlight_rows
        bg_c = C_BLUE_TINT if is_hl else (C_WHITE if ri % 2 == 1 else C_ROW_ALT)
        for ci, val in enumerate(r_data):
            cell = tbl.cell(ri, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_c
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            set_cell_border(cell, "E2E8F0", "6350")
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.RIGHT if ci in num_cols else PP_ALIGN.LEFT
            run = p.add_run()
            run.text = str(val)
            is_bold = ci == 0 or (ci == n_cols - 1 and ci in num_cols)
            set_run_font(run, font_size, bold=is_bold, color=C_TEXT)

    return tbl_shape


def add_insight_bar(slide, x, y, w, h, text, size_pt=11):
    add_rect(slide, x, y, w, h, C_BLUE_TINT, border_color=C_BLUE_LIGHT)
    add_rect(slide, x, y, 0.08, h, C_BLUE)
    add_textbox(
        slide, x + 0.16, y + 0.06, w - 0.24, h - 0.12,
        text, size_pt=size_pt, color=C_TEXT, anchor=MSO_ANCHOR.MIDDLE,
        pad_x=0.04, pad_y=0.02, line_spacing=1.3
    )


def build_pptx():
    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)

    ov = data["overall"]
    by_source = data["by_source"]
    by_brand = data["by_brand"]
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

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # =========================================================================
    # Slide 1: Cover
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1, C_DARK_BG)
    add_rect(s1, 0, 0, 13.333, 0.10, C_BLUE)
    add_textbox(
        s1, 0.75, 0.95, 4.4, 0.42,
        "2026 ANNUAL AD PERFORMANCE REPORT",
        size_pt=11, bold=True, color=C_BLUE_SOFT,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        fill_color=RGBColor(0x1E, 0x3A, 0x8A)
    )
    add_textbox(
        s1, 0.75, 1.65, 11.8, 1.45,
        "2026 全年品牌廣告投放與成效總覽報告",
        size_pt=38, bold=True, color=C_WHITE, pad_x=0, pad_y=0
    )
    add_textbox(
        s1, 0.75, 2.65, 11.5, 0.85,
        "依品牌彙整全年廣告花費與投報表現，區分 momo RMN、廣代 TAmedia 與 Meta 廣告來源，\n優先檢視高投放核心品牌並對照台灣電商檔期與促銷節點。",
        size_pt=15, color=C_SLATE_LIGHT, pad_x=0, pad_y=0, line_spacing=1.45
    )

    add_kpi_card(s1, 0.75, 4.35, 2.78, 1.42, "全年總投放花費", fmt_wan(ov["spend"]), f"涵蓋 {data['month_range']}", C_BLUE, dark=True)
    add_kpi_card(s1, 3.77, 4.35, 2.78, 1.42, "歸因總營收 GMV", fmt_wan(ov["gmv"]), f"成交 {ov['orders']:,} 筆訂單", C_GREEN, dark=True)
    add_kpi_card(s1, 6.79, 4.35, 2.78, 1.42, "全年度整體 ROAS", f"{ov['roas']:.2f}", f"有歸因花費 ROAS {ov['tracked_roas']:.2f}", C_CYAN, dark=True)
    add_kpi_card(s1, 9.81, 4.35, 2.78, 1.42, "涵蓋品牌 / 來源", f"{len(by_brand)} 品牌 / {len(by_source)} 來源", f"共 {ov['records']} 筆月度明細", C_AMBER, dark=True)

    add_footer(s1, f"資料來源：Google Drive「廣告成效dashboard」｜最後更新：{data['generated_at']}", 1, dark=True)

    # =========================================================================
    # Slide 2: Executive Overview & Source Split
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s2, C_LIGHT_BG)
    add_header(s2, "全年度執行總覽與廣告來源結構拆解", f"涵蓋期間：{data['month_range']}")

    add_kpi_card(s2, 0.55, 1.12, 2.90, 1.28, "全年總花費（Spend）", fmt_curr(ov["spend"]), f"共 {ov['records']} 筆月度明細", C_BLUE)
    add_kpi_card(s2, 3.66, 1.12, 2.90, 1.28, "歸因總營收（GMV）", fmt_curr(ov["gmv"]), f"訂單 {ov['orders']:,} 筆｜CVR {ov['cvr']:.2f}%", C_GREEN)
    add_kpi_card(s2, 6.77, 1.12, 2.90, 1.28, "整體 ROAS", f"{ov['roas']:.2f}", f"有效追蹤 ROAS {ov['tracked_roas']:.2f}", C_CYAN)
    add_kpi_card(s2, 9.88, 1.12, 2.90, 1.28, "總曝光 / 點擊", f"{ov['impressions'] / 1e6:.2f}M / {ov['clicks'] / 1e4:.1f}萬", f"CTR {ov['ctr']:.2f}%｜CPC ${ov['cpc']:.1f}", C_AMBER)

    src_notes = {
        "momo RMN": "主力營收引擎，站內高轉換收割",
        "廣代 TAmedia": "CPAS 導流（THREE / AESTURA）+ 3COINS 曝光",
        "Meta 廣告": "雙11 特福代操導流 + SNOWS 快閃品牌曝光",
    }
    src_rows = [
        [
            s["source_group"], fmt_curr(s["spend"]), f"{s['spend_share']:.1f}%",
            fmt_curr(s["gmv"]), f"{s['gmv_share']:.1f}%", fmt_roas(s["roas"]),
            f"{s['ctr']:.2f}%", src_notes.get(s["source_group"], "")
        ]
        for s in by_source
    ]
    add_styled_table(
        s2, 0.55, 2.68,
        [1.75, 1.55, 0.95, 1.65, 0.95, 0.85, 0.85, 3.68],
        ["廣告來源", "總花費", "花費占比", "營收 GMV", "GMV 占比", "ROAS", "CTR", "管道定位"],
        src_rows, row_height=0.55, header_height=0.45, font_size=11,
        num_cols={1, 2, 3, 4, 5, 6}
    )

    add_insight_bar(
        s2, 0.55, 5.45, 12.23, 1.20,
        f"📌 重點摘要：momo RMN 佔全年總花費 {by_source[0]['spend_share']:.1f}%，貢獻高達 {by_source[0]['gmv_share']:.1f}% 歸因營收（ROAS {by_source[0]['roas']:.2f}）；"
        f"廣代 TAmedia（{by_source[1]['spend_share']:.1f}%）與 Meta 廣告（{by_source[2]['spend_share']:.1f}%）以站外導流、拉新與大檔快閃曝光為主，考核應兼顧 CPC、觸及與站內外整體帶動。",
        size_pt=12
    )
    add_footer(s2, "2026 品牌廣告投放與成效總覽", 2)

    # =========================================================================
    # Slide 3: Brand Ranking
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s3, C_LIGHT_BG)
    add_header(s3, "品牌全年投放排行（優先檢視高投放品牌）", f"Top 4 佔總花費 {top4_share:.1f}%")

    op_suffix = {
        "法國皇家": "（品牌指定廣告代理商操作）",
        "飛利浦": "（品牌自操）",
    }
    brand_rows = [
        [
            f"#{i} {b['brand']}{op_suffix.get(b['brand'], '')}",
            " / ".join(b["sources"]),
            fmt_curr(b["spend"]),
            f"{b['spend_share']:.1f}%",
            fmt_curr(b["gmv"]),
            f"{b['orders']:,}",
            fmt_roas(b["roas"]),
        ]
        for i, b in enumerate(by_brand, 1)
    ]
    add_styled_table(
        s3, 0.55, 1.08,
        [3.65, 2.38, 1.55, 0.90, 1.65, 1.10, 1.00],
        ["品牌排名（含操作標註）", "投放來源", "總花費", "花費占比", "營收 GMV", "訂單數", "整體 ROAS"],
        brand_rows, row_height=0.44, header_height=0.42, font_size=10.5,
        num_cols={2, 3, 4, 5, 6}, highlight_rows={0, 1, 2, 3}
    )

    add_insight_bar(
        s3, 0.55, 5.72, 12.23, 1.08,
        f"📌 高投放聚焦：前四大品牌（法國皇家、特福、飛利浦、THREE）合計佔全年花費 {top4_share:.1f}%。"
        f"法國皇家（品牌指定廣告代理商操作，ROAS {rc['roas']:.2f}）與飛利浦（品牌自操，ROAS {philips['roas']:.2f}）為高投報雙引擎；"
        f"特福（{tefal['roas']:.2f}）與 THREE（{three['roas']:.2f}）列為優先優化項目。",
        size_pt=11.5
    )
    add_footer(s3, "註：同品牌寄倉與買斷已合併計算，細分拆解詳見第 6–7 頁", 3)

    # =========================================================================
    # Slide 4: Monthly Trend vs Campaigns
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s4, C_LIGHT_BG)
    add_header(s4, "全年月份投放趨勢 × 電商檔期與促銷對照", "月度總表 × 大檔檢視")

    mo_rows = [
        [
            m["month"], m["campaign_short"],
            fmt_wan(m["spend_by_source"].get("momo RMN", 0)),
            fmt_wan(m["spend_by_source"].get("廣代 TAmedia", 0)),
            fmt_wan(m["spend_by_source"].get("Meta 廣告", 0)),
            fmt_wan(m["spend"]), fmt_wan(m["gmv"]), fmt_roas(m["roas"]),
        ]
        for m in by_month
    ]
    major_idx = {i for i, m in enumerate(by_month) if m["month"] in {"2026-05", "2026-06", "2026-11"}}
    add_styled_table(
        s4, 0.55, 1.06,
        [1.20, 2.38, 1.45, 1.45, 1.35, 1.45, 1.65, 1.30],
        ["月份", "主要檔期", "RMN 花費", "廣代花費", "Meta 花費", "月總花費", "月營收 GMV", "月 ROAS"],
        mo_rows, row_height=0.38, header_height=0.40, font_size=10.5,
        num_cols={2, 3, 4, 5, 6, 7}, highlight_rows=major_idx
    )

    add_insight_bar(
        s4, 0.55, 5.82, 12.23, 1.02,
        f"📌 檔期對照洞察：全年單月花費高峰為 {peak_spend_mo['month']}（{peak_spend_mo['campaign_short']}，{fmt_wan(peak_spend_mo['spend'])}）；"
        f"ROAS 高峰為 {peak_roas_mo['month']}（{peak_roas_mo['campaign_short']}，ROAS {peak_roas_mo['roas']:.2f}）。"
        "5 月母親節、6 月 618 與 11 月雙11 三大節點明顯放大投報，大檔重壓策略奏效。",
        size_pt=11.5
    )
    add_footer(s4, "檔期設定可於 config/campaigns.json 隨時增補品牌專屬活動", 4)

    # =========================================================================
    # Slide 5: Deep Dive - Royal Canin
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s5, C_LIGHT_BG)
    add_header(s5, "高投放品牌深潛（一）：法國皇家（momo RMN）", "花費 #1｜品牌指定廣告代理商操作")

    add_kpi_card(s5, 0.55, 1.10, 2.90, 1.28, "全年總花費", fmt_wan(rc["spend"]), "品牌指定廣告代理商操作", C_BLUE)
    add_kpi_card(s5, 3.66, 1.10, 2.90, 1.28, "全年總 GMV", fmt_wan(rc["gmv"]), f"佔公司總 GMV {rc['gmv_share']:.1f}%", C_GREEN)
    add_kpi_card(s5, 6.77, 1.10, 2.90, 1.28, "全年平均 ROAS", f"{rc['roas']:.2f}", "雙11 單月最高 49.75", C_CYAN)
    add_kpi_card(s5, 9.88, 1.10, 2.90, 1.28, "成交訂單 / CVR", f"{rc['orders']:,} 筆", f"平均 CVR {rc['cvr']:.1f}%（高回購剛需）", C_AMBER)

    rc_recs = sorted([r for r in data["records"] if r["brand"] == "法國皇家"], key=lambda x: x["month"])
    key_months = {"2026-01", "2026-03", "2026-05", "2026-06", "2026-08", "2026-11"}
    rc_rows = [
        [
            r["month"], r["campaign_short"], fmt_curr(r["budget"]), fmt_curr(r["spend"]),
            fmt_wan(r["gmv"]), f"{r['orders']:,}", f"{r['cvr']:.1f}%", f"{r['roas']:.2f}"
        ]
        for r in rc_recs if r["month"] in key_months
    ]
    add_styled_table(
        s5, 0.55, 2.60,
        [1.30, 2.13, 1.60, 1.60, 1.65, 1.35, 1.30, 1.30],
        ["關鍵月份", "對應檔期", "月預算", "實際花費", "營收 GMV", "訂單數", "CVR", "ROAS"],
        rc_rows, row_height=0.42, header_height=0.42, font_size=10.5,
        num_cols={2, 3, 4, 5, 6, 7}, highlight_rows={2, 5}
    )

    add_insight_bar(
        s5, 0.55, 5.72, 12.23, 1.08,
        "📌 檔期與效率觀察：5 月母親節創單月花費高峰（$39.2萬，GMV $702萬）；7–10 月收斂預算仍穩守 ROAS 18–25；"
        "11 月雙11 僅花 $16.4萬即創造 $817.6萬 GMV（ROAS 49.75、CVR 50.2%），寵物囤貨大檔爆發力極強。",
        size_pt=11.5
    )
    add_footer(s5, "高投放品牌深潛：法國皇家（品牌指定廣告代理商操作｜完整 11 個月數據詳見互動式 Dashboard）", 5)

    # =========================================================================
    # Slide 6: Deep Dive - Tefal & Philips
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s6, C_LIGHT_BG)
    add_header(s6, "高投放品牌深潛（二）：特福 & 飛利浦", "寄倉 vs 買斷 × Meta 代操")

    # Left card: Tefal
    add_rect(s6, 0.55, 1.12, 5.95, 5.65, C_WHITE, border_color=C_SLATE_LIGHT)
    add_rect(s6, 0.55, 1.12, 5.95, 0.08, C_NAVY)
    add_textbox(s6, 0.75, 1.30, 5.55, 0.42, f"🍳 特福（花費 #2｜總花費 {fmt_wan(tefal['spend'])}｜ROAS {tefal['roas']:.2f}）", size_pt=13.5, bold=True, color=C_NAVY, pad_x=0, pad_y=0)
    tefal_rows = [
        [bd["source_detail"].replace("momo RMN", "RMN").replace("Meta 廣告", "Meta"),
         fmt_wan(bd["spend"]), fmt_wan(bd["gmv"]), f"{bd['orders']:,}", fmt_roas(bd["roas"])]
        for bd in tefal["breakdown"]
    ]
    add_styled_table(
        s6, 0.75, 1.85, [2.15, 0.95, 1.00, 0.70, 0.75],
        ["細分管道", "花費", "GMV", "訂單", "ROAS"],
        tefal_rows, row_height=0.46, header_height=0.40, font_size=10,
        num_cols={1, 2, 3, 4}
    )
    add_insight_bar(
        s6, 0.75, 4.10, 5.55, 2.35,
        "• 寄倉與買斷 RMN ROAS 約 4.8–5.3，618（$11萬）與雙11（$13.8萬）為兩大投放高峰。\n"
        "• 雙11 另投入 $9.8萬 Meta 代操導流（氣炸鍋／火氧機，進站瀏覽 5.76 萬次，CPC 僅 NT$ 1.6），屬站外引流無直接 GMV 歸因，拉低整體帳面 ROAS。",
        size_pt=11
    )

    # Right card: Philips
    add_rect(s6, 6.83, 1.12, 5.95, 5.65, C_WHITE, border_color=C_SLATE_LIGHT)
    add_rect(s6, 6.83, 1.12, 5.95, 0.08, C_GREEN)
    add_textbox(s6, 7.03, 1.30, 5.55, 0.42, f"⚡ 飛利浦（花費 #3｜品牌自操｜ROAS {philips['roas']:.2f}）", size_pt=13.5, bold=True, color=C_GREEN_DARK, pad_x=0, pad_y=0)
    philips_rows = [
        [bd["source_detail"].replace("momo RMN", "RMN"),
         fmt_wan(bd["spend"]), fmt_wan(bd["gmv"]), f"{bd['orders']:,}", fmt_roas(bd["roas"])]
        for bd in philips["breakdown"]
    ]
    add_styled_table(
        s6, 7.03, 1.85, [2.15, 0.95, 1.00, 0.70, 0.75],
        ["細分管道", "花費", "GMV", "訂單", "ROAS"],
        philips_rows, row_height=0.46, header_height=0.40, font_size=10,
        header_bg=C_GREEN_DARK, num_cols={1, 2, 3, 4}
    )
    add_insight_bar(
        s6, 7.03, 4.10, 5.55, 2.35,
        "• 操作權責：飛利浦廣告由品牌自操，全年總花費 " + fmt_wan(philips["spend"]) + "。\n"
        "• 寄倉表現極度亮眼：全年 ROAS 達 29.7+，11 月雙11 單月更創下 ROAS 51.89、GMV $603.5萬佳績。\n"
        "• 買斷帳戶 ROAS 亦達 9.5+（11 月躍升至 25.28），建議後續大檔優先擴編寄倉主力品預算。",
        size_pt=11
    )
    add_footer(s6, "高投放品牌深潛：特福 & 飛利浦（飛利浦為品牌自操）", 6)

    # =========================================================================
    # Slide 7: Cross-Source Comparison - THREE & AESTURA
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s7, C_LIGHT_BG)
    add_header(s7, "跨來源成效對照：momo RMN vs 廣代 TAmedia", "美妝保養品牌跨管道實測")

    # Left: THREE
    add_rect(s7, 0.55, 1.12, 5.95, 5.65, C_WHITE, border_color=C_SLATE_LIGHT)
    add_rect(s7, 0.55, 1.12, 5.95, 0.08, C_NAVY)
    add_textbox(s7, 0.75, 1.30, 5.55, 0.42, f"🌿 THREE（花費 #4｜總花費 {fmt_wan(three['spend'])}｜ROAS {three['roas']:.2f}）", size_pt=13.5, bold=True, color=C_NAVY, pad_x=0, pad_y=0)
    three_rows = [
        [bd["source_detail"].replace("廣代 TAmedia", "TAmedia").replace("momo RMN", "RMN"),
         fmt_wan(bd["spend"]), fmt_wan(bd["gmv"]), f"{bd['orders']:,}", fmt_roas(bd["roas"])]
        for bd in three["breakdown"]
    ]
    add_styled_table(
        s7, 0.75, 1.85, [2.15, 0.95, 1.00, 0.70, 0.75],
        ["細分管道", "花費", "GMV", "訂單", "ROAS"],
        three_rows, row_height=0.48, header_height=0.40, font_size=10,
        num_cols={1, 2, 3, 4}
    )
    add_insight_bar(
        s7, 0.75, 4.10, 5.55, 2.35,
        "• momo RMN ROAS 達 6.32，為廣代 TAmedia CPAS（1.23）的 5 倍以上。\n"
        "• 5–9 月曾暫停 RMN，10–11 月重啟後立即回穩 ROAS 6.4；建議維持 RMN 常態盤，CPAS 則精簡低效新客受眾。",
        size_pt=11
    )

    # Right: AESTURA
    add_rect(s7, 6.83, 1.12, 5.95, 5.65, C_WHITE, border_color=C_SLATE_LIGHT)
    add_rect(s7, 6.83, 1.12, 5.95, 0.08, C_CYAN)
    add_textbox(s7, 7.03, 1.30, 5.55, 0.42, f"💧 AESTURA 璦絲特蘭（總花費 {fmt_wan(aestura['spend'])}｜ROAS {aestura['roas']:.2f}）", size_pt=13.5, bold=True, color=C_NAVY, pad_x=0, pad_y=0)
    aest_rows = [
        [bd["source_detail"].replace("廣代 TAmedia", "TAmedia").replace("momo RMN", "RMN"),
         fmt_wan(bd["spend"]), fmt_wan(bd["gmv"]), f"{bd['orders']:,}", fmt_roas(bd["roas"])]
        for bd in aestura["breakdown"]
    ]
    add_styled_table(
        s7, 7.03, 1.85, [2.15, 0.95, 1.00, 0.70, 0.75],
        ["細分管道", "花費", "GMV", "訂單", "ROAS"],
        aest_rows, row_height=0.46, header_height=0.40, font_size=10,
        header_bg=C_CYAN, num_cols={1, 2, 3, 4}
    )
    add_insight_bar(
        s7, 7.03, 4.10, 5.55, 2.35,
        "• 1–4 月同期操作實測：momo RMN ROAS 8.86 ＞ TAmedia 1P 3.16 ＞ TAmedia 3P 0.95。\n"
        "• 3P 館轉換偏弱（2 月、4 月均為 0 筆訂單），後續若重啟廣代建議集中 1P 旗艦館與舊客／競品受眾。",
        size_pt=11
    )
    add_footer(s7, "跨來源比較：RMN 主攻站內收割，TAmedia CPAS 需嚴控受眾與 CPC", 7)

    # =========================================================================
    # Slide 8: Potential & Project Brands
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s8, C_LIGHT_BG)
    add_header(s8, "潛力成長與曝光型專案品牌總覽", "國際牌 · 春風 · SNOWS · 3COINS")

    # Left: Potential RMN
    add_rect(s8, 0.55, 1.12, 5.95, 5.65, C_WHITE, border_color=C_SLATE_LIGHT)
    add_rect(s8, 0.55, 1.12, 5.95, 0.08, C_GREEN)
    add_textbox(s8, 0.75, 1.30, 5.55, 0.42, "🚀 高效潛力 RMN 品牌（建議評估加碼）", size_pt=13.5, bold=True, color=C_GREEN_DARK, pad_x=0, pad_y=0)
    add_styled_table(
        s8, 0.75, 1.85, [1.15, 1.25, 1.05, 1.15, 0.95],
        ["品牌", "來源", "花費", "GMV", "ROAS"],
        [
            ["國際牌", "momo 代操", fmt_wan(panasonic["spend"]), fmt_wan(panasonic["gmv"]), fmt_roas(panasonic["roas"])],
            ["春風", "momo 寄倉", fmt_wan(andante["spend"]), fmt_wan(andante["gmv"]), fmt_roas(andante["roas"])],
        ],
        row_height=0.52, header_height=0.42, font_size=10.5,
        header_bg=C_GREEN_DARK, num_cols={2, 3, 4}
    )
    add_insight_bar(
        s8, 0.75, 3.85, 5.55, 2.60,
        "• 國際牌：上半年投放 CPC 僅 NT$ 3.1、整體 ROAS 18.12，下半年尚未投放，放量空間大。\n"
        "• 春風：9 月起量，11 月雙11 ROAS 達 15.76（CVR 16.2%），民生消耗品轉換穩健。",
        size_pt=11.5
    )

    # Right: Project Brands
    add_rect(s8, 6.83, 1.12, 5.95, 5.65, C_WHITE, border_color=C_SLATE_LIGHT)
    add_rect(s8, 6.83, 1.12, 5.95, 0.08, C_PURPLE)
    add_textbox(s8, 7.03, 1.30, 5.55, 0.42, "📣 品牌快閃與社群曝光專案（觸及／互動 KPI）", size_pt=13.5, bold=True, color=C_PURPLE, pad_x=0, pad_y=0)
    add_styled_table(
        s8, 7.03, 1.85, [1.15, 1.25, 1.00, 1.25, 0.90],
        ["品牌", "來源", "花費", "曝光數", "CPM"],
        [
            ["SNOWS", "Meta 自操", fmt_wan(snows["spend"]), f"{snows['impressions']:,}", f"${snows['cpm']:.1f}"],
            ["3COINS", "TAmedia", fmt_wan(coins3["spend"]), f"{coins3['impressions']:,}", f"${coins3['cpm']:.1f}"],
        ],
        row_height=0.52, header_height=0.42, font_size=10.5,
        header_bg=C_PURPLE, num_cols={2, 3, 4}
    )
    add_insight_bar(
        s8, 7.03, 3.85, 5.55, 2.60,
        "• SNOWS：1–4 月配合台南／台北南西快閃店，累積 232 萬曝光（CPM NT$ 22），有效帶動線下人流。\n"
        "• 3COINS：11 月 TAmedia 社群曝光（FB/IG/Threads），4 天觸及 35.4 萬人。",
        size_pt=11.5
    )
    add_footer(s8, "潛力成長與曝光型專案品牌總覽", 8)

    # =========================================================================
    # Slide 9: Strategic Recommendations (Dark)
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s9, C_DARK_BG)
    add_header(s9, "關鍵洞察與次期預算／檔期優化建議", "Action Plan", dark=True)

    actions = [
        (
            "1. 穩固雙核心引擎，大檔提前蓄水",
            "法國皇家（品牌指定廣代操作，ROAS 24.5）與飛利浦寄倉（品牌自操，ROAS 29.7+）在雙11 雙雙突破 ROAS 49–51。建議母親節、618、雙11 提前 7–10 天鎖定高轉換關鍵字與加購受眾，放大大檔爆發力。"
        ),
        (
            "2. 重配 THREE／AESTURA 站內外預算比",
            "momo RMN ROAS 為廣代 CPAS 的 4–5 倍。建議維持 RMN 常態基礎盤勿中斷，TAmedia 聚焦 1P 旗艦館舊客／競品與新品拉新，暫緩低轉換 3P 投放。"
        ),
        (
            "3. 補齊特福站外歸因並加碼潛力品牌",
            "特福雙11 Meta 代操 CPC 僅 NT$ 1.6，後續建議搭配 UTM／站外追蹤碼衡量實際帶動業績；並針對高 ROAS 的春風（12.5）與國際牌（18.1）評估擴編預算。"
        ),
        (
            "4. 週／月自動化更新機制已就緒",
            "Google Drive 原始報表更新後，執行一鍵更新腳本即可同步產出最新互動式 Dashboard、HTML 簡報、可編輯 PPTX 與 Google Slides 簡報，隨時支援週會／月會報告。"
        ),
    ]
    for i, (heading, body) in enumerate(actions):
        col = i % 2
        row = i // 2
        ax = 0.55 + col * 6.26
        ay = 1.25 + row * 2.75
        add_rect(s9, ax, ay, 5.97, 2.45, C_DARK_CARD)
        add_rect(s9, ax, ay, 5.97, 0.06, C_BLUE)
        add_textbox(s9, ax + 0.25, ay + 0.22, 5.47, 0.42, heading, size_pt=14.5, bold=True, color=C_BLUE_SOFT, pad_x=0, pad_y=0)
        add_textbox(s9, ax + 0.25, ay + 0.72, 5.47, 1.55, body, size_pt=11.5, color=C_SLATE_LIGHT, pad_x=0, pad_y=0, line_spacing=1.42)

    add_footer(s9, f"感謝聆聽｜數據更新時間：{data['generated_at']}", 9, dark=True)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    print(f"✅ 已產出可編輯 PPTX 簡報：{OUT_PATH}（{OUT_PATH.stat().st_size:,} bytes）")


if __name__ == "__main__":
    build_pptx()
