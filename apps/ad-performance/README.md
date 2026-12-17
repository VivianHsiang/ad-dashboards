# 廣告成效 Dashboard（2026 全年品牌投放與成效追蹤）

## 目標與主管檢視重點
依品牌彙整 **2026 全年** 廣告投放金額及成效，區分 **momo RMN**、**廣代 TAmedia** 與 **Meta 廣告** 來源，優先檢視高投放核心品牌，並對照台灣電商主要檔期與促銷節點。

### 核心指標（KPI）
- **花費（Spend）**、**曝光（IMP）**、**點擊（Clicks）**、**CTR**、**CPC**、**CPM**
- **加購（ATC）**、**訂單數（Orders）**、**CVR**、**營收（GMV）**、**ROAS**

---

## 資料來源

Google Drive 資料夾：[廣告成效dashboard](https://drive.google.com/drive/folders/1gyy7siBp70wJpeEvKLymUaBdUBMfth1Z)

1. **`momo RMN成效`**（Google Sheets）：`027420`（法國皇家）、`026332`（飛利浦寄倉、特福寄倉、國際牌 momo 代操、AESTURA、春風）、`026333`（特福買斷、飛利浦買斷）、`027565`（THREE）
2. **`meta 廣告`**（Google Sheets）：`mySelect`（2026 雙 11 特福 Meta 代操導流）、`SNOWS`（2026 快閃品牌認知與互動）
3. **`廣代_TAmedia/`**（資料夾）：THREE（1–10 月結案報告）、AESTURA（1–4 月 1P／3P 結案報告）、3COINS（11 月社群曝光報表）；未來新增 `.pptx`／`.pdf`／`.xlsx` 月報會自動納入解析。

---

## 產出檔案

| 產出項目 | 位置 / 連結 | 用途 |
| :--- | :--- | :--- |
| **互動式廣告 Dashboard** | `src/dashboard.html` | 瀏覽器直接開啟，支援來源／品牌／月份篩選、點擊展開寄倉／買斷明細、CSV 匯出 |
| **主管報告 HTML 簡報** | `src/presentation.html` | 9 頁 16:9 寬螢幕簡報，支援鍵盤翻頁與瀏覽器列印匯出 PDF |
| **Google 可編輯簡報** | [2026 全年品牌廣告投放與成效總覽報告](https://docs.google.com/presentation/d/1eQf6TPpswbOrgpT91qBn7ZDtUhuOPGPT5hz_bVzxaX4/edit) | 固定儲存於「廣告成效dashboard」資料夾，每次更新自動原地覆寫（連結不變） |

---

## 每週／每月一鍵自動更新

當 Google Drive 內的試算表更新數據，或 `廣代_TAmedia/` 新增月份結案報告後，只需執行：

```bash
python3 apps/ad-performance/scripts/update_all.py
```

常用選項：
- `python3 apps/ad-performance/scripts/update_all.py --no-sync`：使用本機已下載的 `data/raw/` 重新產出所有檔案
- `python3 apps/ad-performance/scripts/update_all.py --skip-gslides`：只更新本機 HTML Dashboard 與 HTML 簡報

### 如何增補品牌專屬檔期／促銷
編輯 `config/campaigns.json`，在 `monthly_campaigns` 或 `brand_promos` 增補活動說明後，重跑 `update_all.py --no-sync` 即可同步反映到 Dashboard 與簡報。

> 所有原始報表（`data/raw/`）與彙整檔（`data/processed/`）皆已列入根目錄 `.gitignore`，不會上傳至 GitHub。
