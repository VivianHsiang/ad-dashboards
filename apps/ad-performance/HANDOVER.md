# 2026 廣告成效 Dashboard 交接包說明

> **交接日期**：2026-12-14  
> **專案位置（本機）**：`/Users/lanlanbear/antigravity/dashboards`（子專案：`apps/ad-performance/`）  
> **交接包存放位置（Google Drive）**：[廣告資料夾](https://drive.google.com/drive/folders/1P8p2dth2phsj05ChbFalYtJAE67fGmEw)

---

## 一、專案背景與主管需求

依據主管指示：
> **「依品牌彙整全年投放金額及成效，區分 RMN、代理等來源，優先檢視高投放品牌，並對照檔期及促銷。」**

已定案規格：
- **資料口徑**：聚焦 **2026 全年**（目前資料涵蓋 `2026-01 ~ 2026-11`，舊的 2024–2025 分頁已由 Vivian 清除）。
- **品牌合併規則**：同品牌的「寄倉」與「買斷」合併為單一品牌計算（如特福、飛利浦），並在互動式 Dashboard 支援點擊展開細分明細。
- **檔期與促銷對照**：內建 2026 台灣電商／momo 主要大檔（年貨節、38 女王節、母親節、618、99、雙10 週年慶、雙11、雙12），並透過 `config/campaigns.json` 隨時增補品牌專屬促銷。
- **三大產出與自動更新**：互動式 HTML Dashboard、主管報告 9 頁 HTML 簡報、Google Drive 固定連結之可編輯 Google Slides 簡報（每次更新原地覆寫、連結不變）。

---

## 二、所有 Google Drive 資源與固定連結

| 項目 | 類型 | ID | 連結 |
| :--- | :--- | :--- | :--- |
| **原始資料主資料夾（廣告成效dashboard）** | Folder | `1gyy7siBp70wJpeEvKLymUaBdUBMfth1Z` | https://drive.google.com/drive/folders/1gyy7siBp70wJpeEvKLymUaBdUBMfth1Z |
| `meta 廣告` | Google Sheet | `1LNhHM9gxtIuR1WLu_JhxusK7xjp9mU2QJ9eU-BFUY9k` | https://docs.google.com/spreadsheets/d/1LNhHM9gxtIuR1WLu_JhxusK7xjp9mU2QJ9eU-BFUY9k/edit |
| `momo RMN成效` | Google Sheet | `1dyn9KtvA-z7VsS6jlAyPp1HJwKSDUFREXb8IwZGJWHU` | https://docs.google.com/spreadsheets/d/1dyn9KtvA-z7VsS6jlAyPp1HJwKSDUFREXb8IwZGJWHU/edit |
| `廣代_TAmedia` | Folder | `1ur4T0-fhhAYgsAdb9Ng4TozcGjWizoX5` | https://drive.google.com/drive/folders/1ur4T0-fhhAYgsAdb9Ng4TozcGjWizoX5 |
| **Google 可編輯簡報（固定連結）** | Google Slides | `1eQf6TPpswbOrgpT91qBn7ZDtUhuOPGPT5hz_bVzxaX4` | https://docs.google.com/presentation/d/1eQf6TPpswbOrgpT91qBn7ZDtUhuOPGPT5hz_bVzxaX4/edit |
| **2026_廣告成效Dashboard.html（固定連結）** | HTML | `14fRNwrh9cURURCrvIK36TWuqMOOUKD9I` | https://drive.google.com/file/d/14fRNwrh9cURURCrvIK36TWuqMOOUKD9I/view |
| **2026_廣告成效報告簡報.html（固定連結）** | HTML | `1IuqoUyQi8HRXIB4u1YVtfPrkqmpHIqY9` | https://drive.google.com/file/d/1IuqoUyQi8HRXIB4u1YVtfPrkqmpHIqY9/view |

---

## 三、目前已完成項目與數據基準（2026-01 ~ 2026-11）

- **總花費**：NT$ 4,596,550｜**總營收 GMV**：NT$ 79,781,968｜**整體 ROAS**：17.36（共 97 筆月度明細）
- **來源拆解**：
  - `momo RMN`：NT$ 4,090,180（89.0%）｜GMV NT$ 79,304,250｜ROAS 19.39
  - `廣代 TAmedia`：NT$ 357,051（7.8%）｜GMV NT$ 477,718｜ROAS 1.34（共 18 筆：THREE 1–10月、AESTURA 1–4月 1P/3P、3COINS 11月）
  - `Meta 廣告`：NT$ 149,320（3.2%）｜特福雙11代操導流 + SNOWS 快閃品牌認知
- **高投放品牌 Top 4（佔全年花費 92.7%）**：
  1. 法國皇家：NT$ 1,996,289（43.4%）｜GMV NT$ 48,905,094｜ROAS 24.50
  2. 特福：NT$ 1,038,529（22.6%）｜GMV NT$ 4,550,211｜ROAS 4.38
  3. 飛利浦：NT$ 857,294（18.7%）｜GMV NT$ 21,935,270｜ROAS 25.59
  4. THREE：NT$ 370,026（8.1%）｜GMV NT$ 865,507｜ROAS 2.34

### 程式與設定檔架構
```text
dashboards/
├── .gitignore                                # 排除 data/raw、data/processed 與內嵌數據 HTML
├── README.md
└── apps/ad-performance/
    ├── README.md
    ├── HANDOVER.md                           # 本交接說明
    ├── config/
    │   ├── campaigns.json                    # 2026 電商檔期與品牌促銷記事（可自由增補）
    │   ├── gslides_config.json               # 固定 Google Slides 簡報 ID 設定
    │   └── drive_outputs.json                # 固定 Drive HTML 檔案 ID 設定
    ├── scripts/
    │   ├── update_all.py                     # ⭐ 一鍵自動更新總腳本（執行 1→5 全部步驟）
    │   ├── sync_and_parse.py                 # 同步 Drive 試算表與 TAmedia (PPTX/PDF/XLSX) 並正規化
    │   ├── build_dashboard.py                # 產出互動式 Dashboard (src/dashboard.html)
    │   ├── build_html_slides.py              # 產出 9 頁 HTML 簡報 (src/presentation.html)
    │   ├── sync_drive_outputs.py             # 原地更新 Drive 上的 HTML 檔
    │   └── sync_gslides.py                   # 原地更新 Drive 上的 Google Slides 簡報
    └── src/
        ├── dashboard.html                    # 最新產出之互動式 Dashboard
        └── presentation.html                 # 最新產出之 9 頁 HTML 簡報
```

---

## 四、明天在另一台電腦無縫接續的 3 步驟

### 步驟 1：下載並解壓縮交接包
1. 從 Google Drive「廣告」資料夾下載 `dashboards_handover_20261214.zip` 並解壓縮（例如放到 `~/antigravity/dashboards` 或你習慣的目錄）。
2. 在另一台電腦的 Antigravity 左側欄 **Projects** 加入該 `dashboards` 資料夾並設為目前專案。
3. 確認該電腦已安裝 Python 3、`openpyxl`、`pdftotext`（macOS 可用 `brew install poppler`），並已登入 Antigravity 的 Google Drive / Sheets / Slides 外掛。

### 步驟 2：執行一鍵同步測試（拉回原始報表並更新全部產出）
```bash
python3 apps/ad-performance/scripts/update_all.py
```

### 步驟 3：在新對話貼上以下「接續 Prompt」即可直接往下做
```text
請先閱讀 apps/ad-performance/HANDOVER.md，我們要接續 2026 廣告成效 Dashboard 與簡報的開發與微調（請全程使用繁體中文回覆）。今天我想先做的是：
1. （在這裡填寫今天想調整的項目，例如：調整 Dashboard 版面、補上某品牌促銷檔期、檢視 Google Slides 排版、綁定 GitHub 私人倉庫、或設定每週自動更新排程）
```

---

## 五、建議後續待辦清單（明天可依優先序挑選）
- [ ] **視覺檢視與微調**：檢視 `dashboard.html`、`presentation.html` 與 Google Slides 簡報排版，確認主管最在意的欄位與呈現方式。
- [ ] **增補品牌促銷檔期**：在 `config/campaigns.json` 補上各品牌專屬促銷活動（如品牌日、滿額贈、特定主推品檔期）。
- [ ] **GitHub 私人倉庫同步**：執行第一次 `git add` / `git commit` 並綁定 GitHub Private Repo，日後兩台電腦改用 `git pull` / `git push` 同步最省事。
- [ ] **定期自動更新排程**：需要每週或每月自動跑 `update_all.py` 時，可用 `/schedule` 建立定期任務。
