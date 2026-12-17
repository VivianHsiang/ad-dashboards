#!/usr/bin/env python3
"""
廣告成效 Dashboard 一鍵自動更新腳本

執行流程：
  1. 從 Google Drive「廣告成效dashboard」拉取最新試算表與廣代 TAmedia 結案報告
  2. 正規化解析並套用 config/campaigns.json 檔期對照
  3. 重新產出互動式 Dashboard（src/dashboard.html）
  4. 重新產出主管報告用 HTML 簡報（src/presentation.html）
  5. 自動原地更新 Google Drive 固定 Google Slides 可編輯簡報（連結不變）

用法：
  python3 apps/ad-performance/scripts/update_all.py                 # 完整同步並更新全部產出
  python3 apps/ad-performance/scripts/update_all.py --no-sync       # 使用本機 data/raw/ 重建全部產出
  python3 apps/ad-performance/scripts/update_all.py --skip-gslides  # 僅更新本機 HTML Dashboard 與 HTML 簡報
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPTS_DIR = Path(__file__).resolve().parent


def run_step(title, script_name, extra_args=None):
    print(f"\n{'=' * 56}")
    print(f"▶ {title}")
    print("=" * 56)
    cmd = [sys.executable, str(SCRIPTS_DIR / script_name)] + (extra_args or [])
    env = os.environ.copy()
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    res = subprocess.run(cmd, env=env)
    if res.returncode != 0:
        print(f"❌ 步驟失敗：{title}（exit code {res.returncode}）")
        sys.exit(res.returncode)


def main():
    parser = argparse.ArgumentParser(description="一鍵自動更新廣告 Dashboard、HTML 簡報與 Google 可編輯簡報")
    parser.add_argument("--no-sync", action="store_true", help="跳過 Google Drive 下載，僅使用本機 data/raw/ 資料")
    parser.add_argument("--skip-gslides", action="store_true", help="跳過 Google Slides 更新")
    args = parser.parse_args()

    parse_args = ["--no-sync"] if args.no_sync else []
    run_step("步驟 1/6：同步 Google Drive 並解析 2026 廣告數據", "sync_and_parse.py", parse_args)
    run_step("步驟 2/6：產出互動式廣告 Dashboard (src/dashboard.html)", "build_dashboard.py")
    run_step("步驟 3/6：產出主管報告用 HTML 簡報 (src/presentation.html)", "build_html_slides.py")
    run_step("步驟 4/6：產出可編輯靜態 PPTX 簡報 (src/2026_品牌廣告投放與成效總覽報告.pptx)", "build_pptx.py")
    run_step("步驟 5/6：同步上傳 HTML Dashboard 與簡報至 Google Drive", "sync_drive_outputs.py")

    if not args.skip_gslides:
        run_step("步驟 6/6：原地更新 Google Slides 可編輯簡報", "sync_gslides.py")
    else:
        print("\n⏭️ 已依參數略過 Google Slides 更新。")

    pw_file = SCRIPTS_DIR.parent / "config" / "site_password.txt"
    if pw_file.exists() or os.environ.get("DASHBOARD_SITE_PASSWORD"):
        run_step("附加步驟：重新加密建置線上分享版 (docs/)", "build_online_site.py")

    print("\n🎉 全部更新完成！")


if __name__ == "__main__":
    main()
