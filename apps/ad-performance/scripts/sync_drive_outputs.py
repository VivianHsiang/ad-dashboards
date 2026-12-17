#!/usr/bin/env python3
"""
將本機產出的互動式 Dashboard（src/dashboard.html）與 HTML 簡報（src/presentation.html）
自動上傳並原地更新至 Google Drive「廣告成效dashboard」資料夾（連結與檔案 ID 不變）。
"""

import json
import re
import subprocess
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

APP_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = APP_DIR / "src"
CONFIG_PATH = APP_DIR / "config" / "drive_outputs.json"
DRIVE_FOLDER_ID = "1gyy7siBp70wJpeEvKLymUaBdUBMfth1Z"

TARGETS = [
    {
        "key": "dashboard_html",
        "local_path": SRC_DIR / "dashboard.html",
        "drive_name": "2026_廣告成效Dashboard.html",
    },
    {
        "key": "presentation_html",
        "local_path": SRC_DIR / "presentation.html",
        "drive_name": "2026_廣告成效報告簡報.html",
    },
]


def run_cmd(cmd, retries=3):
    for attempt in range(retries):
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode == 0:
            return res.stdout
        if "RATE_LIMIT_EXCEEDED" in res.stderr or "rateLimitExceeded" in res.stderr:
            wait_s = 10 * (attempt + 1)
            print(f"   ⏳ 遇到 Google API 流量限制，{wait_s} 秒後自動重試...")
            time.sleep(wait_s)
            continue
        raise RuntimeError(f"指令執行失敗：{' '.join(cmd)}\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}")
    raise RuntimeError(f"指令多次重試仍失敗：{' '.join(cmd)}")


def sync_html_outputs():
    cfg = {}
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

    for item in TARGETS:
        local_path = item["local_path"]
        if not local_path.exists():
            raise FileNotFoundError(f"找不到檔案：{local_path}")

        key = item["key"]
        existing = cfg.get(key, {})
        file_id = existing.get("id")

        if file_id:
            print(f"🔄 正在原地更新 Drive 檔案：{item['drive_name']}（ID：{file_id}）...")
            run_cmd([
                "gdrive", "mutate", "update", file_id, str(local_path),
                "--mime-type", "text/html",
            ])
        else:
            print(f"📤 正在上傳至 Google Drive：{item['drive_name']}...")
            out = run_cmd([
                "gdrive", "mutate", "upload", str(local_path),
                "--parent", DRIVE_FOLDER_ID,
                "--mime-type", "text/html",
            ])
            m = re.search(r"([a-zA-Z0-9_-]{25,})", out)
            if not m:
                raise RuntimeError(f"無法從上傳輸出解析檔案 ID：\n{out}")
            file_id = m.group(1)
            run_cmd(["gdrive", "mutate", "rename", file_id, item["drive_name"]])

        url = f"https://drive.google.com/file/d/{file_id}/view"
        cfg[key] = {
            "id": file_id,
            "name": item["drive_name"],
            "url": url,
        }
        print(f"   ✓ 完成：{url}")

    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    print("✅ HTML Dashboard 與 HTML 簡報皆已同步至 Google Drive！")
    return cfg


if __name__ == "__main__":
    sync_html_outputs()
