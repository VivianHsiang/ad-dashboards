#!/usr/bin/env python3
"""
同步 Google Drive 原始廣告報表，並解析正規化為 2026 全年統一數據集。

資料來源（Google Drive「廣告成效dashboard」資料夾）：
1. momo RMN成效 (Google Sheets) -> 來源類別：RMN (momo RMN)
2. meta 廣告 (Google Sheets)    -> 來源類別：Meta 廣告（自操 / 代操）
3. 廣代_TAmedia (資料夾內 PPTX / PDF / XLSX) -> 來源類別：廣代 (TAmedia)

用法：
  python3 scripts/sync_and_parse.py            # 從 Google Drive 拉取最新資料並解析
  python3 scripts/sync_and_parse.py --no-sync  # 僅解析本機 data/raw/ 現有檔案
"""

import argparse
import csv
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import openpyxl

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

APP_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = APP_DIR / "data" / "raw"
TAMEDIA_DIR = RAW_DIR / "tamedia"
PROCESSED_DIR = APP_DIR / "data" / "processed"
CONFIG_DIR = APP_DIR / "config"

DRIVE_CONFIG = {
    "folder_id": "1gyy7siBp70wJpeEvKLymUaBdUBMfth1Z",
    "meta_sheet_id": "1LNhHM9gxtIuR1WLu_JhxusK7xjp9mU2QJ9eU-BFUY9k",
    "momo_sheet_id": "1dyn9KtvA-z7VsS6jlAyPp1HJwKSDUFREXb8IwZGJWHU",
    "tamedia_folder_id": "1ur4T0-fhhAYgsAdb9Ng4TozcGjWizoX5",
}

TARGET_YEAR = 2026


def run_cmd(cmd, retries=3):
    for attempt in range(retries):
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode == 0:
            return res.stdout
        if "RATE_LIMIT_EXCEEDED" in res.stderr or "rateLimitExceeded" in res.stderr:
            wait_s = 10 * (attempt + 1)
            print(f"   ⏳ 遇到 Google API 流量限制，{wait_s} 秒後自動重試（第 {attempt + 1}/{retries} 次）...")
            time.sleep(wait_s)
            continue
        raise RuntimeError(f"指令執行失敗：{' '.join(cmd)}\n{res.stderr}")
    raise RuntimeError(f"指令多次重試仍失敗：{' '.join(cmd)}\n{res.stderr}")


def sync_from_drive():
    """從 Google Drive 下載最新的試算表與廣代資料夾檔案。"""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    TAMEDIA_DIR.mkdir(parents=True, exist_ok=True)

    print("📥 正在從 Google Drive 同步「meta 廣告」與「momo RMN成效」...")
    run_cmd([
        "gsheets", "readonly", "export",
        DRIVE_CONFIG["meta_sheet_id"],
        str(RAW_DIR / "meta_ads.xlsx"),
        "--format", "xlsx",
    ])
    run_cmd([
        "gsheets", "readonly", "export",
        DRIVE_CONFIG["momo_sheet_id"],
        str(RAW_DIR / "momo_rmn.xlsx"),
        "--format", "xlsx",
    ])

    print("📥 正在檢查並同步「廣代_TAmedia」資料夾...")
    out = run_cmd([
        "gdrive", "readonly", "ls",
        DRIVE_CONFIG["tamedia_folder_id"],
        "--max", "200", "--json",
    ])
    files = json.loads(out)
    synced_count = 0
    for f in files:
        name = f["name"]
        if name.startswith(".") or f.get("mimeType") == "application/vnd.google-apps.folder":
            continue
        dest = TAMEDIA_DIR / name
        remote_size = int(f.get("size", 0) or 0)
        if not dest.exists() or (remote_size > 0 and dest.stat().st_size != remote_size):
            run_cmd(["gdrive", "readonly", "download", f["id"], "--out", str(dest)])
            synced_count += 1
            print(f"   ✓ 下載更新：{name}")
    print(f"✅ Drive 同步完成（TAmedia 共 {len(files)} 檔，本次新下載 {synced_count} 檔）")


def to_float(val):
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if not s or s in ("-", "—", "–", "#DIV/0!", "N/A", "nan"):
        return 0.0
    s = s.replace("$", "").replace(",", "").replace("%", "").replace("NT", "").strip()
    try:
        return float(s)
    except ValueError:
        return 0.0


def normalize_brand_and_subchannel(raw_name, default_source):
    """將原始品牌名稱標準化，並保留寄倉／買斷／代操等細分標籤。"""
    s = str(raw_name).strip()
    if "特福" in s:
        if "寄倉" in s:
            return "特福", "寄倉"
        if "買斷" in s:
            return "特福", "買斷"
        if "代_mo" in s or "代操" in s:
            return "特福", "Meta 代操導流"
        return "特福", default_source
    if "飛利浦" in s:
        if "寄倉" in s:
            return "飛利浦", "寄倉"
        if "買斷" in s:
            return "飛利浦", "買斷"
        return "飛利浦", default_source
    if "法國皇家" in s:
        return "法國皇家", "旗艦館"
    if "國際牌" in s or "Panasonic" in s:
        return "國際牌", "momo 代操"
    if "AESTURA" in s.upper() or "璦絲特蘭" in s:
        return "AESTURA 璦絲特蘭", default_source
    if "THREE" in s.upper():
        return "THREE", default_source
    if "春風" in s:
        return "春風", "寄倉"
    if "SNOWS" in s.upper():
        return "SNOWS", "Meta 品牌快閃"
    if "3COINS" in s.upper():
        return "3COINS", "TAmedia 社群曝光"
    return s, default_source


def parse_momo_rmn():
    """解析 momo_rmn.xlsx 中所有 2026 年標準 RMN 分頁。"""
    path = RAW_DIR / "momo_rmn.xlsx"
    if not path.exists():
        print("⚠️ 找不到 momo_rmn.xlsx，跳過 RMN 解析")
        return []

    wb = openpyxl.load_workbook(path, data_only=True)
    records = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        # 偵測是否為標準 2026 RMN 格式：R1C1='品牌', R1C2='投廣月份'
        h1 = str(ws.cell(1, 1).value or "").replace("\u200b", "").strip()
        h2 = str(ws.cell(1, 2).value or "").replace("\u200b", "").strip()
        if h1 != "品牌" or "月份" not in h2:
            continue

        for r in range(2, ws.max_row + 1):
            raw_brand = ws.cell(r, 1).value
            dt = ws.cell(r, 2).value
            if not raw_brand or not dt:
                continue

            if isinstance(dt, (datetime.datetime, datetime.date)):
                year, month = dt.year, dt.month
            else:
                m = re.search(r"(20\d{2})[-/](\d{1,2})", str(dt))
                if not m:
                    continue
                year, month = int(m.group(1)), int(m.group(2))

            if year != TARGET_YEAR:
                continue

            budget = to_float(ws.cell(r, 3).value)
            impressions = to_float(ws.cell(r, 4).value)
            clicks = to_float(ws.cell(r, 5).value)
            spend = to_float(ws.cell(r, 9).value)
            add_to_cart = to_float(ws.cell(r, 10).value)
            orders = to_float(ws.cell(r, 11).value)
            items = to_float(ws.cell(r, 12).value)
            gmv = to_float(ws.cell(r, 13).value)

            # 跳過完全無投放的月份佔位列
            if spend == 0 and impressions == 0 and clicks == 0 and gmv == 0:
                continue

            brand, sub_channel = normalize_brand_and_subchannel(raw_brand, "momo RMN")
            records.append({
                "year": year,
                "month": f"{year:04d}-{month:02d}",
                "brand": brand,
                "raw_brand": str(raw_brand).strip(),
                "source_group": "momo RMN",
                "source_detail": f"momo RMN（{sub_channel}）",
                "account_code": sheet_name,
                "budget": round(budget, 2),
                "spend": round(spend, 2),
                "impressions": int(round(impressions)),
                "clicks": int(round(clicks)),
                "add_to_cart": int(round(add_to_cart)),
                "orders": int(round(orders)),
                "gmv": round(gmv, 2),
                "period": f"{month:02d}/01–{month:02d}/月底",
                "notes": f"momo 廠商代碼 {sheet_name}",
                "file_source": f"momo RMN成效 / {sheet_name}",
            })
    return records


def parse_meta_ads():
    """解析 meta_ads.xlsx 的 mySelect 與 SNOWS 分頁（僅擷取 2026 年活動）。"""
    path = RAW_DIR / "meta_ads.xlsx"
    if not path.exists():
        print("⚠️ 找不到 meta_ads.xlsx，跳過 Meta 解析")
        return []

    wb = openpyxl.load_workbook(path, data_only=True)
    records = []

    for sheet_name in ["mySelect", "SNOWS"]:
        if sheet_name not in wb.sheetnames:
            continue
        ws = wb[sheet_name]
        headers = [str(ws.cell(1, c).value or "").strip() for c in range(1, ws.max_column + 1)]

        def col_idx(keyword):
            for i, h in enumerate(headers, start=1):
                if keyword in h:
                    return i
            return None

        c_start = col_idx("分析報告開始")
        c_end = col_idx("分析報告結束")
        c_name = col_idx("行銷活動名稱")
        c_spend = col_idx("花費金額")
        c_imp = col_idx("曝光次數")
        c_result = col_idx("成果")
        c_result_type = col_idx("成果指標")
        c_gmv = col_idx("購買轉換值")
        c_atc = col_idx("加到購物車")
        c_purchases = col_idx("購買次數")
        c_cpc = col_idx("CPC")
        c_end_time = col_idx("結束時間")

        for r in range(2, ws.max_row + 1):
            start_dt = ws.cell(r, c_start).value if c_start else None
            cname = ws.cell(r, c_name).value if c_name else None
            if not start_dt or not cname:
                continue

            if isinstance(start_dt, (datetime.datetime, datetime.date)):
                if start_dt.year != TARGET_YEAR:
                    continue
            else:
                if str(TARGET_YEAR) not in str(start_dt):
                    continue

            spend = to_float(ws.cell(r, c_spend).value) if c_spend else 0.0
            impressions = to_float(ws.cell(r, c_imp).value) if c_imp else 0.0
            gmv = to_float(ws.cell(r, c_gmv).value) if c_gmv else 0.0
            atc = to_float(ws.cell(r, c_atc).value) if c_atc else 0.0
            orders = to_float(ws.cell(r, c_purchases).value) if c_purchases else 0.0
            cpc = to_float(ws.cell(r, c_cpc).value) if c_cpc else 0.0
            result_val = to_float(ws.cell(r, c_result).value) if c_result else 0.0
            result_type = str(ws.cell(r, c_result_type).value or "") if c_result_type else ""
            end_time = ws.cell(r, c_end_time).value if c_end_time else None

            if spend == 0 and impressions == 0:
                continue

            # 推算點擊數（若 Meta 報表有 CPC 與花費，則 clicks = spend / cpc；否則若為 landing_page_view 用成果值）
            clicks = 0
            if cpc > 0 and spend > 0:
                clicks = int(round(spend / cpc))
            elif "landing_page_view" in result_type:
                clicks = int(round(result_val))

            cname_str = str(cname).strip()
            # 推斷月份
            month_num = 11  # default
            if "雙11" in cname_str:
                month_num = 11
            elif "251223-260112" in cname_str:
                month_num = 1
            elif "2602" in cname_str:
                month_num = 2
            elif "0303" in cname_str or "0326" in cname_str:
                month_num = 3
            elif isinstance(end_time, (datetime.datetime, datetime.date)):
                month_num = end_time.month
            else:
                m_yymm = re.search(r"26(\d{2})\d{2}", cname_str)
                if m_yymm:
                    month_num = int(m_yymm.group(1))

            brand, sub_channel = normalize_brand_and_subchannel(cname_str, "Meta 廣告")
            is_agency_meta = cname_str.startswith("代_")
            source_group = "Meta 廣告"
            source_detail = "Meta 廣告（代操導流）" if is_agency_meta else "Meta 廣告（品牌自操）"

            records.append({
                "year": TARGET_YEAR,
                "month": f"{TARGET_YEAR:04d}-{month_num:02d}",
                "brand": brand,
                "raw_brand": cname_str,
                "source_group": source_group,
                "source_detail": source_detail,
                "account_code": sheet_name,
                "budget": 0.0,
                "spend": round(spend, 2),
                "impressions": int(round(impressions)),
                "clicks": int(clicks),
                "add_to_cart": int(round(atc)),
                "orders": int(round(orders)),
                "gmv": round(gmv, 2),
                "period": cname_str,
                "notes": f"成果指標：{result_type}（{int(round(result_val)):,}）",
                "file_source": f"meta 廣告 / {sheet_name}",
            })
    return records


def extract_pptx_tables(filepath):
    """直接解析 PPTX XML 中的所有表格列，不依賴外部套件。"""
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    tables_by_slide = []
    with zipfile.ZipFile(filepath) as z:
        slides = sorted(
            [n for n in z.namelist() if n.startswith("ppt/slides/slide") and n.endswith(".xml")],
            key=lambda x: int("".join(filter(str.isdigit, os.path.basename(x)))),
        )
        for sl in slides:
            root = ET.fromstring(z.read(sl))
            slide_tables = []
            for tbl in root.findall(".//a:tbl", ns):
                rows = []
                for tr in tbl.findall("a:tr", ns):
                    row = []
                    for tc in tr.findall("a:tc", ns):
                        txt = "".join(t.text for t in tc.findall(".//a:t", ns) if t.text).strip()
                        row.append(txt)
                    rows.append(row)
                slide_tables.append(rows)
            tables_by_slide.append((os.path.basename(sl), slide_tables))
    return tables_by_slide


def parse_tamedia_pptx(filepath, brand, month_str):
    """從 TAmedia PPTX 結案報告擷取 1P / 3P 總表數據。"""
    records = []
    for slide_name, tables in extract_pptx_tables(filepath):
        for tbl in tables:
            if len(tbl) < 2:
                continue
            header_idx = None
            for idx in range(min(3, len(tbl))):
                if any("館別" in c.replace("\n", " ").strip() for c in tbl[idx]):
                    header_idx = idx
                    break
            if header_idx is None:
                continue
            for row in tbl[header_idx + 1:]:
                if len(row) < 9:
                    continue
                hall = row[0].strip()
                if hall not in ("1P", "3P"):
                    continue
                period = row[1].strip()
                impressions = to_float(row[2])
                clicks = to_float(row[3])
                # row[4] = All Click
                atc = to_float(row[5])
                orders = to_float(row[6])
                gmv = to_float(row[7])
                spend = to_float(row[8])
                records.append({
                    "year": TARGET_YEAR,
                    "month": month_str,
                    "brand": brand,
                    "raw_brand": f"{brand} ({hall})",
                    "source_group": "廣代 TAmedia",
                    "source_detail": f"廣代 TAmedia（CPAS {hall}）",
                    "account_code": hall,
                    "budget": round(spend, 2),
                    "spend": round(spend, 2),
                    "impressions": int(round(impressions)),
                    "clicks": int(round(clicks)),
                    "add_to_cart": int(round(atc)),
                    "orders": int(round(orders)),
                    "gmv": round(gmv, 2),
                    "period": period,
                    "notes": f"來源：{filepath.name}（{slide_name}）",
                    "file_source": filepath.name,
                })
    return records


def extract_pdf_layout_text(filepath):
    """優先使用 pdftotext -layout；若系統未安裝 poppler（如 Windows），自動改用 pypdf layout 模式。"""
    if shutil.which("pdftotext"):
        return run_cmd(["pdftotext", "-layout", str(filepath), "-"])
    from pypdf import PdfReader
    reader = PdfReader(str(filepath))
    pages = [page.extract_text(extraction_mode="layout") or "" for page in reader.pages]
    return "\x0c".join(pages)


def parse_tamedia_pdf(filepath, brand, month_str):
    """從 TAmedia PDF 結案報告（使用 pdftotext -layout 或 pypdf）擷取 1P / 3P 總表數據。"""
    txt = extract_pdf_layout_text(filepath)
    records = []
    pages = txt.split("\x0c")
    for page_idx, page in enumerate(pages, start=1):
        if "總表" not in page:
            continue
        # 尋找 1P 或 3P 開頭的總表列
        # 格式範例：
        # 1P   04/01-04/07   9,676   111   207   19   5   $6,434   $1,874 ...
        # 或換行日期：
        # 1P   03/01-        55,294  559   957   164  47  $58,639  $14,286 ...
        #      03/31
        lines = page.splitlines()
        found_hall = None
        for i, line in enumerate(lines):
            m = re.match(
                r"^\s*(1P|3P)\s+(\d{2}/\d{2}[-–](?:\d{2}/\d{2})?)\s+"
                r"([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,—\-]+)\s+([\d,—\-]+)\s+"
                r"([\$NT\d,—\-]+)\s+([\$NT\d,—\-]+)",
                line,
            )
            if m:
                hall = m.group(1)
                period = m.group(2)
                if period.endswith("-") or period.endswith("–"):
                    # 嘗試從下一行補齊結束日期
                    if i + 1 < len(lines):
                        m2 = re.search(r"(\d{2}/\d{2})", lines[i + 1])
                        if m2:
                            period += m2.group(1)
                impressions = to_float(m.group(3))
                clicks = to_float(m.group(4))
                atc = to_float(m.group(6))
                orders = to_float(m.group(7))
                gmv = to_float(m.group(8))
                spend = to_float(m.group(9))
                found_hall = hall
                records.append({
                    "year": TARGET_YEAR,
                    "month": month_str,
                    "brand": brand,
                    "raw_brand": f"{brand} ({hall})",
                    "source_group": "廣代 TAmedia",
                    "source_detail": f"廣代 TAmedia（CPAS {hall}）",
                    "account_code": hall,
                    "budget": round(spend, 2),
                    "spend": round(spend, 2),
                    "impressions": int(round(impressions)),
                    "clicks": int(round(clicks)),
                    "add_to_cart": int(round(atc)),
                    "orders": int(round(orders)),
                    "gmv": round(gmv, 2),
                    "period": period,
                    "notes": f"來源：{filepath.name}（第 {page_idx} 頁）",
                    "file_source": filepath.name,
                })
                break

        # 若某頁是 3P 總表但被切頁（例如 Aestura 202604 Page 6 表格空白、Page 7 有素材 Total）
        if not found_hall and "3P" in page and "素材成效總表" in page:
            # 檢查是否已經抓到 3P
            if not any(r["account_code"] == "3P" for r in records):
                for line in lines:
                    m = re.match(
                        r"^\s*Total\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,—\-]+)\s+"
                        r"([\d,—\-]+)\s+([\$NT\d,—\-]+)\s+([\$NT\d,—\-]+)",
                        line,
                    )
                    if m:
                        records.append({
                            "year": TARGET_YEAR,
                            "month": month_str,
                            "brand": brand,
                            "raw_brand": f"{brand} (3P)",
                            "source_group": "廣代 TAmedia",
                            "source_detail": "廣代 TAmedia（CPAS 3P）",
                            "account_code": "3P",
                            "budget": round(to_float(m.group(7)), 2),
                            "spend": round(to_float(m.group(7)), 2),
                            "impressions": int(round(to_float(m.group(1)))),
                            "clicks": int(round(to_float(m.group(2)))),
                            "add_to_cart": int(round(to_float(m.group(4)))),
                            "orders": int(round(to_float(m.group(5)))),
                            "gmv": round(to_float(m.group(6)), 2),
                            "period": "04/01–04/07",
                            "notes": f"來源：{filepath.name}（第 {page_idx} 頁 3P 素材合計）",
                            "file_source": filepath.name,
                        })
                        break
    return records


def parse_tamedia_xlsx(filepath, brand, month_str):
    """解析 TAmedia Excel 報表（例如 3COINS_202611）。"""
    wb = openpyxl.load_workbook(filepath, data_only=True)
    records = []
    if "report" in wb.sheetnames:
        ws = wb["report"]
        for r in range(1, min(60, ws.max_row + 1)):
            c1 = str(ws.cell(r, 1).value or "").strip()
            if c1 == "Total":
                impressions = to_float(ws.cell(r, 3).value)
                clicks = to_float(ws.cell(r, 4).value)
                spend = to_float(ws.cell(r, 6).value)
                reach = to_float(ws.cell(r, 9).value)
                if spend > 0 or impressions > 0:
                    records.append({
                        "year": TARGET_YEAR,
                        "month": month_str,
                        "brand": brand,
                        "raw_brand": f"{brand} (TAmedia)",
                        "source_group": "廣代 TAmedia",
                        "source_detail": "廣代 TAmedia（社群曝光）",
                        "account_code": "TAmedia_XLSX",
                        "budget": round(spend, 2),
                        "spend": round(spend, 2),
                        "impressions": int(round(impressions)),
                        "clicks": int(round(clicks)),
                        "add_to_cart": 0,
                        "orders": 0,
                        "gmv": 0.0,
                        "period": "11/03–11/06（截至 11/09 報表）",
                        "notes": f"觸及人數 {int(round(reach)):,}（FB/IG/Threads）",
                        "file_source": filepath.name,
                    })
                break
    return records


def parse_tamedia_folder():
    """掃描 data/raw/tamedia/ 下所有結案報告並自動辨識品牌與月份。"""
    if not TAMEDIA_DIR.exists():
        return []

    records = []
    for fpath in sorted(TAMEDIA_DIR.iterdir()):
        if not fpath.is_file() or fpath.name.startswith("."):
            continue
        fname = fpath.name
        # 辨識品牌
        if "aestura" in fname.lower():
            brand = "AESTURA 璦絲特蘭"
        elif "three" in fname.lower():
            brand = "THREE"
        elif "3coins" in fname.lower():
            brand = "3COINS"
        else:
            brand = fname.split("_")[0]

        # 辨識月份 (支援 202601, 2026_1, 2026_10 等格式)
        m = re.search(r"2026[_]?(\d{1,2})", fname)
        if not m:
            continue
        month_num = int(m.group(1))
        month_str = f"{TARGET_YEAR:04d}-{month_num:02d}"

        ext = fpath.suffix.lower()
        if ext == ".pptx":
            records.extend(parse_tamedia_pptx(fpath, brand, month_str))
        elif ext == ".pdf":
            records.extend(parse_tamedia_pdf(fpath, brand, month_str))
        elif ext == ".xlsx":
            records.extend(parse_tamedia_xlsx(fpath, brand, month_str))

    return records


def enrich_record(rec, campaigns_cfg):
    """計算衍生指標（CTR, CPC, CPM, CVR, ROAS）並掛上檔期資訊。"""
    imp = rec["impressions"]
    clk = rec["clicks"]
    spd = rec["spend"]
    ord_ = rec["orders"]
    gmv = rec["gmv"]

    rec["ctr"] = round((clk / imp * 100), 2) if imp > 0 else 0.0
    rec["cpc"] = round((spd / clk), 2) if clk > 0 else 0.0
    rec["cpm"] = round((spd / imp * 1000), 2) if imp > 0 else 0.0
    rec["cvr"] = round((ord_ / clk * 100), 2) if clk > 0 else 0.0
    rec["roas"] = round((gmv / spd), 2) if spd > 0 and gmv > 0 else 0.0

    camp = campaigns_cfg.get("monthly_campaigns", {}).get(rec["month"], {})
    rec["campaign_label"] = camp.get("label", "")
    rec["campaign_short"] = camp.get("short", "")
    rec["campaign_tier"] = camp.get("tier", "normal")
    return rec


def aggregate_metrics(rows):
    spend = sum(r["spend"] for r in rows)
    budget = sum(r["budget"] for r in rows)
    imp = sum(r["impressions"] for r in rows)
    clk = sum(r["clicks"] for r in rows)
    atc = sum(r["add_to_cart"] for r in rows)
    orders = sum(r["orders"] for r in rows)
    gmv = sum(r["gmv"] for r in rows)
    # 僅計算有 GMV 追蹤之花費的 ROAS，同時也提供全花費 ROAS
    gmv_tracked_spend = sum(r["spend"] for r in rows if r["gmv"] > 0)
    return {
        "records": len(rows),
        "budget": round(budget, 2),
        "spend": round(spend, 2),
        "impressions": imp,
        "clicks": clk,
        "add_to_cart": atc,
        "orders": orders,
        "gmv": round(gmv, 2),
        "ctr": round(clk / imp * 100, 2) if imp > 0 else 0.0,
        "cpc": round(spend / clk, 2) if clk > 0 else 0.0,
        "cpm": round(spend / imp * 1000, 2) if imp > 0 else 0.0,
        "cvr": round(orders / clk * 100, 2) if clk > 0 else 0.0,
        "roas": round(gmv / spend, 2) if spend > 0 else 0.0,
        "tracked_roas": round(gmv / gmv_tracked_spend, 2) if gmv_tracked_spend > 0 else 0.0,
    }


def build_dataset():
    with open(CONFIG_DIR / "campaigns.json", encoding="utf-8") as f:
        campaigns_cfg = json.load(f)

    records = []
    records.extend(parse_momo_rmn())
    records.extend(parse_meta_ads())
    records.extend(parse_tamedia_folder())

    for r in records:
        enrich_record(r, campaigns_cfg)

    records.sort(key=lambda x: (x["month"], -x["spend"], x["brand"]))

    # 計算總覽與各維度彙整
    overall = aggregate_metrics(records)

    # 依來源彙整
    sources_map = {}
    for r in records:
        sources_map.setdefault(r["source_group"], []).append(r)
    by_source = []
    for src, rows in sorted(sources_map.items(), key=lambda kv: -sum(x["spend"] for x in kv[1])):
        m = aggregate_metrics(rows)
        m["source_group"] = src
        m["spend_share"] = round(m["spend"] / overall["spend"] * 100, 1) if overall["spend"] > 0 else 0.0
        m["gmv_share"] = round(m["gmv"] / overall["gmv"] * 100, 1) if overall["gmv"] > 0 else 0.0
        by_source.append(m)

    # 依品牌彙整（高投放排序）
    brands_map = {}
    for r in records:
        brands_map.setdefault(r["brand"], []).append(r)
    by_brand = []
    for brand, rows in sorted(brands_map.items(), key=lambda kv: -sum(x["spend"] for x in kv[1])):
        m = aggregate_metrics(rows)
        m["brand"] = brand
        m["spend_share"] = round(m["spend"] / overall["spend"] * 100, 1) if overall["spend"] > 0 else 0.0
        m["gmv_share"] = round(m["gmv"] / overall["gmv"] * 100, 1) if overall["gmv"] > 0 else 0.0
        m["sources"] = sorted(list({x["source_group"] for x in rows}))
        # 依細分來源拆解（含寄倉 / 買斷 / TAmedia / Meta）
        sub_map = {}
        for x in rows:
            sub_map.setdefault(x["source_detail"], []).append(x)
        m["breakdown"] = []
        for sd, srows in sorted(sub_map.items(), key=lambda kv: -sum(z["spend"] for z in kv[1])):
            sm = aggregate_metrics(srows)
            sm["source_detail"] = sd
            sm["source_group"] = srows[0]["source_group"]
            m["breakdown"].append(sm)
        by_brand.append(m)

    # 依月份彙整（含檔期對照）
    months_present = sorted(list({r["month"] for r in records}))
    by_month = []
    for mo in months_present:
        rows = [r for r in records if r["month"] == mo]
        m = aggregate_metrics(rows)
        m["month"] = mo
        camp = campaigns_cfg.get("monthly_campaigns", {}).get(mo, {})
        m["campaign_label"] = camp.get("label", "")
        m["campaign_short"] = camp.get("short", "")
        m["campaign_tier"] = camp.get("tier", "normal")
        m["campaign_notes"] = camp.get("notes", "")
        # 各來源該月花費
        m["spend_by_source"] = {
            src: round(sum(x["spend"] for x in rows if x["source_group"] == src), 2)
            for src in ["momo RMN", "廣代 TAmedia", "Meta 廣告"]
        }
        by_month.append(m)

    dataset = {
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "year": TARGET_YEAR,
        "month_range": f"{months_present[0]} ~ {months_present[-1]}" if months_present else "",
        "months": months_present,
        "overall": overall,
        "by_source": by_source,
        "by_brand": by_brand,
        "by_month": by_month,
        "brand_promos": campaigns_cfg.get("brand_promos", []),
        "records": records,
    }

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    json_path = PROCESSED_DIR / "ad_performance_2026.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=2)

    # 同步輸出扁平化 CSV 供檢視或匯入其他工具
    csv_path = PROCESSED_DIR / "ad_performance_2026.csv"
    fieldnames = [
        "month", "campaign_short", "brand", "source_group", "source_detail",
        "budget", "spend", "impressions", "clicks", "ctr", "cpc", "cpm",
        "add_to_cart", "orders", "cvr", "gmv", "roas", "period", "notes", "file_source",
    ]
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)

    print(f"\n✅ 解析完成！已輸出：{json_path}")
    print(f"   涵蓋期間：{dataset['month_range']}｜共 {len(records)} 筆明細")
    print(f"   全年總花費：NT$ {overall['spend']:,.0f}｜總營收 GMV：NT$ {overall['gmv']:,.0f}｜整體 ROAS：{overall['roas']:.2f}")
    print("\n📊 各來源彙整：")
    for s in by_source:
        print(f"   - {s['source_group']:<14} 花費 NT$ {s['spend']:>10,.0f} ({s['spend_share']:>5.1f}%) | GMV NT$ {s['gmv']:>11,.0f} | ROAS {s['roas']:>5.2f}")
    print("\n🏆 品牌投放排行（高投放優先）：")
    for i, b in enumerate(by_brand, 1):
        print(f"   {i:>2}. {b['brand']:<16} 花費 NT$ {b['spend']:>10,.0f} ({b['spend_share']:>5.1f}%) | GMV NT$ {b['gmv']:>11,.0f} | ROAS {b['roas']:>5.2f} | 來源：{', '.join(b['sources'])}")

    return dataset


def main():
    parser = argparse.ArgumentParser(description="同步並解析 2026 廣告成效資料")
    parser.add_argument("--no-sync", action="store_true", help="跳過 Google Drive 下載，僅解析本機 raw 資料")
    args = parser.parse_args()

    if not args.no_sync:
        sync_from_drive()
    build_dataset()


if __name__ == "__main__":
    main()
