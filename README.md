# Dashboards 總專案

集中管理各式業務與數據 Dashboard 的 Monorepo，透過 GitHub 私人倉庫在多台電腦間同步程式碼與設定，原始資料檔一律保留在本機或 Google Drive，不進入 Git 版本控制。

## 資料夾結構

```text
dashboards/
├── .gitignore                 # 排除原始資料檔、憑證、套件與系統暫存檔
├── README.md                  # 總專案說明與同步指南
├── shared/                    # 各 Dashboard 共用的樣式、工具函式、元件或資料拉取模組
└── apps/                      # 各獨立 Dashboard 專案
    └── ad-performance/        # 廣告成效 Dashboard（週會用）
        ├── README.md          # 資料來源、KPI 定義與使用說明
        ├── data/
        │   ├── raw/           # 從 Google Drive 下載的原始報表（Git 忽略）
        │   └── processed/     # 整理後供圖表使用的資料（Git 忽略）
        ├── scripts/           # 資料擷取、清理與彙整腳本
        └── src/               # Dashboard 前端畫面與視覺化程式
```

## 雙電腦同步原則

1. **程式碼與設定檔**：透過 GitHub 私人倉庫同步（`git pull` / `git push`）。
2. **原始資料檔**：統一以 Google Drive 為單一真相來源（Single Source of Truth），本機 `data/raw/` 與 `data/processed/` 已被 `.gitignore` 排除，不會上傳至 GitHub。
3. **換電腦作業時**：先 `git pull` 拉取最新程式，再執行各 Dashboard 的資料同步腳本從 Google Drive 重新抓取最新資料即可。

## Dashboard 清單

| 名稱 | 路徑 | 用途 | 狀態 |
| :--- | :--- | :--- | :--- |
| 廣告成效 Dashboard | `apps/ad-performance/` | 彙整 2026 全年各品牌／來源（RMN、廣代、Meta）廣告成效，含 HTML 簡報與 Google 可編輯簡報自動更新 | 已上線 |
