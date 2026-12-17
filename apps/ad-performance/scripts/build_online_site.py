#!/usr/bin/env python3
"""
建置可分享的加密靜態線上版網站（輸出至專案根目錄 docs/，供 GitHub Pages 直接發佈）。

安全設計：
- 採用 PBKDF2-HMAC-SHA256（300,000 次迭代）衍生金鑰 + AES-256-GCM 認證加密。
- dashboard.html、presentation.html 與 2026_品牌廣告投放與成效總覽報告.pptx 均全量加密，
  未輸入正確密碼前，網頁原始碼與檔案內皆無任何明文數據。
- 瀏覽器端使用原生 Web Crypto API 即時解密，無需外部函式庫；
  解鎖後密碼僅暫存於 sessionStorage（關閉分頁自動清除），切換簡報或下載 PPTX 免重複輸入密碼。

用法：
  python apps/ad-performance/scripts/build_online_site.py --password <瀏覽密碼>
  （亦可將密碼存於本機 apps/ad-performance/config/site_password.txt，該檔已被 .gitignore 排除）
"""

import argparse
import base64
import json
import os
import secrets
import sys
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

APP_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = APP_DIR.parent.parent
SRC_DIR = APP_DIR / "src"
DOCS_DIR = REPO_ROOT / "docs"
PW_FILE = APP_DIR / "config" / "site_password.txt"

PPTX_FILENAME = "2026_品牌廣告投放與成效總覽報告.pptx"
PBKDF2_ITERATIONS = 300_000


def encrypt_bytes(plaintext: bytes, password: str) -> dict:
    salt = secrets.token_bytes(16)
    iv = secrets.token_bytes(12)
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
    )
    key = kdf.derive(password.encode("utf-8"))
    ct = AESGCM(key).encrypt(iv, plaintext, None)
    return {
        "v": 1,
        "iter": PBKDF2_ITERATIONS,
        "salt": base64.b64encode(salt).decode("ascii"),
        "iv": base64.b64encode(iv).decode("ascii"),
        "data": base64.b64encode(ct).decode("ascii"),
    }


PPTX_INTERCEPT_SCRIPT = f"""
<script>
(function() {{
  const btn = document.getElementById('btnDownloadPptx');
  if (!btn) return;
  btn.addEventListener('click', async function(e) {{
    e.preventDefault();
    const origText = btn.textContent;
    btn.textContent = '⏳ 正在解密下載 PPT...';
    btn.style.pointerEvents = 'none';
    try {{
      const pw = sessionStorage.getItem('ad_dash_pw');
      if (!pw) throw new Error('請重新整理並輸入瀏覽密碼');
      const resp = await fetch('report.pptx.enc');
      if (!resp.ok) throw new Error('無法讀取簡報檔案');
      const payload = await resp.json();
      const b64ToBytes = (b64) => Uint8Array.from(atob(b64), c => c.charCodeAt(0));
      const salt = b64ToBytes(payload.salt);
      const iv = b64ToBytes(payload.iv);
      const ct = b64ToBytes(payload.data);
      const enc = new TextEncoder();
      const baseKey = await crypto.subtle.importKey('raw', enc.encode(pw), 'PBKDF2', false, ['deriveKey']);
      const aesKey = await crypto.subtle.deriveKey(
        {{ name: 'PBKDF2', salt, iterations: payload.iter, hash: 'SHA-256' }},
        baseKey,
        {{ name: 'AES-GCM', length: 256 }},
        false,
        ['decrypt']
      );
      const plainBuf = await crypto.subtle.decrypt({{ name: 'AES-GCM', iv }}, aesKey, ct);
      const blob = new Blob([plainBuf], {{
        type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
      }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = '{PPTX_FILENAME}';
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
    }} catch (err) {{
      alert('下載 PPT 失敗：' + (err.message || err));
    }} finally {{
      btn.textContent = origText;
      btn.style.pointerEvents = '';
    }}
  }});
}})();
</script>
"""


def render_locked_html(title: str, subtitle: str, encrypted_payload: dict) -> str:
    payload_json = json.dumps(encrypted_payload, separators=(",", ":"))
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Noto Sans TC', 'Microsoft JhengHei', -apple-system, BlinkMacSystemFont, sans-serif;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
      color: #f8fafc;
      padding: 20px;
    }}
    .card {{
      width: 100%;
      max-width: 420px;
      background: rgba(255, 255, 255, 0.98);
      color: #0f172a;
      border-radius: 16px;
      padding: 36px 32px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
    }}
    .badge {{
      display: inline-block;
      background: #dbeafe;
      color: #1d4ed8;
      font-size: 12px;
      font-weight: 700;
      padding: 4px 10px;
      border-radius: 999px;
      margin-bottom: 14px;
    }}
    h1 {{ font-size: 21px; font-weight: 700; margin-bottom: 8px; line-height: 1.35; }}
    .sub {{ font-size: 13.5px; color: #64748b; margin-bottom: 24px; line-height: 1.5; }}
    label {{ display: block; font-size: 13px; font-weight: 600; color: #334155; margin-bottom: 8px; }}
    input[type="password"] {{
      width: 100%;
      padding: 12px 14px;
      border: 1.5px solid #cbd5e1;
      border-radius: 10px;
      font-size: 15px;
      outline: none;
      transition: border-color .15s, box-shadow .15s;
    }}
    input[type="password"]:focus {{
      border-color: #2563eb;
      box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.15);
    }}
    button {{
      width: 100%;
      margin-top: 16px;
      padding: 12px 16px;
      background: #1e40af;
      color: #fff;
      border: none;
      border-radius: 10px;
      font-size: 15px;
      font-weight: 600;
      cursor: pointer;
      transition: background .15s;
    }}
    button:hover {{ background: #1d4ed8; }}
    button:disabled {{ background: #94a3b8; cursor: wait; }}
    .err {{
      margin-top: 12px;
      font-size: 13px;
      color: #dc2626;
      min-height: 20px;
      font-weight: 500;
    }}
    .foot {{
      margin-top: 20px;
      padding-top: 14px;
      border-top: 1px solid #e2e8f0;
      font-size: 11.5px;
      color: #94a3b8;
      text-align: center;
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="badge">🔒 內部數據保護（AES-256-GCM）</div>
    <h1>{title}</h1>
    <p class="sub">{subtitle}</p>
    <form id="unlockForm">
      <label for="pwInput">請輸入瀏覽密碼</label>
      <input id="pwInput" type="password" placeholder="輸入密碼後按 Enter" autocomplete="current-password" required autofocus />
      <button id="unlockBtn" type="submit">解鎖檢視報表</button>
      <div class="err" id="errMsg"></div>
    </form>
    <div class="foot">所有數據均於瀏覽器本機端即時解密，不會上傳至任何第三方伺服器</div>
  </div>
  <script>
    const ENCRYPTED_PAYLOAD = {payload_json};
    function b64ToBytes(b64) {{
      return Uint8Array.from(atob(b64), c => c.charCodeAt(0));
    }}
    async function tryDecrypt(pw) {{
      const salt = b64ToBytes(ENCRYPTED_PAYLOAD.salt);
      const iv = b64ToBytes(ENCRYPTED_PAYLOAD.iv);
      const ct = b64ToBytes(ENCRYPTED_PAYLOAD.data);
      const enc = new TextEncoder();
      const baseKey = await crypto.subtle.importKey('raw', enc.encode(pw), 'PBKDF2', false, ['deriveKey']);
      const aesKey = await crypto.subtle.deriveKey(
        {{ name: 'PBKDF2', salt, iterations: ENCRYPTED_PAYLOAD.iter, hash: 'SHA-256' }},
        baseKey,
        {{ name: 'AES-GCM', length: 256 }},
        false,
        ['decrypt']
      );
      const plainBuf = await crypto.subtle.decrypt({{ name: 'AES-GCM', iv }}, aesKey, ct);
      return new TextDecoder('utf-8').decode(plainBuf);
    }}
    async function unlockWithPassword(pw, silent) {{
      const btn = document.getElementById('unlockBtn');
      const err = document.getElementById('errMsg');
      btn.disabled = true;
      btn.textContent = '解密中...';
      err.textContent = '';
      try {{
        const html = await tryDecrypt(pw);
        sessionStorage.setItem('ad_dash_pw', pw);
        document.open();
        document.write(html);
        document.close();
      }} catch (e) {{
        btn.disabled = false;
        btn.textContent = '解鎖檢視報表';
        if (!silent) {{
          err.textContent = '❌ 密碼錯誤，請重新輸入。';
          document.getElementById('pwInput').select();
        }} else {{
          sessionStorage.removeItem('ad_dash_pw');
        }}
      }}
    }}
    document.getElementById('unlockForm').addEventListener('submit', (e) => {{
      e.preventDefault();
      unlockWithPassword(document.getElementById('pwInput').value, false);
    }});
    (function autoUnlock() {{
      const saved = sessionStorage.getItem('ad_dash_pw');
      if (saved) unlockWithPassword(saved, true);
    }})();
  </script>
</body>
</html>
"""


def resolve_password(cli_pw: str | None) -> str:
    if cli_pw:
        return cli_pw.strip()
    env_pw = os.environ.get("DASHBOARD_SITE_PASSWORD", "").strip()
    if env_pw:
        return env_pw
    if PW_FILE.exists():
        pw = PW_FILE.read_text(encoding="utf-8").strip()
        if pw:
            return pw
    raise RuntimeError(
        "未提供加密密碼！請傳入 --password <密碼>，或設定環境變數 DASHBOARD_SITE_PASSWORD，"
        f"或將密碼存入本機 {PW_FILE}（已列入 .gitignore 不會上傳）。"
    )


def build_online_site(password: str, save_password: bool = False):
    dash_path = SRC_DIR / "dashboard.html"
    pres_path = SRC_DIR / "presentation.html"
    pptx_path = SRC_DIR / PPTX_FILENAME

    for p in (dash_path, pres_path, pptx_path):
        if not p.exists():
            raise FileNotFoundError(f"找不到必要檔案：{p}，請先執行產出腳本。")

    if save_password:
        PW_FILE.parent.mkdir(parents=True, exist_ok=True)
        PW_FILE.write_text(password + "\n", encoding="utf-8")

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")

    # 1. 加密 Dashboard（注入加密版 PPTX 下載攔截腳本）
    dash_html = dash_path.read_text(encoding="utf-8")
    if "</body>" in dash_html:
        dash_html = dash_html.replace("</body>", PPTX_INTERCEPT_SCRIPT + "\n</body>", 1)
    else:
        dash_html += PPTX_INTERCEPT_SCRIPT
    dash_enc = encrypt_bytes(dash_html.encode("utf-8"), password)
    index_out = DOCS_DIR / "index.html"
    index_out.write_text(
        render_locked_html(
            "2026 全年品牌廣告投放與成效 Dashboard",
            "請輸入瀏覽密碼以檢視互動式廣告成效儀表板、HTML 版簡報與下載可編輯 PPT。",
            dash_enc,
        ),
        encoding="utf-8",
    )

    # 2. 加密 HTML 簡報
    pres_html = pres_path.read_text(encoding="utf-8")
    pres_enc = encrypt_bytes(pres_html.encode("utf-8"), password)
    pres_out = DOCS_DIR / "presentation.html"
    pres_out.write_text(
        render_locked_html(
            "2026 全年品牌廣告投放與成效簡報（HTML 版）",
            "請輸入瀏覽密碼以開啟 9 頁 16:9 簡報（若從 Dashboard 點擊開啟將自動解鎖）。",
            pres_enc,
        ),
        encoding="utf-8",
    )

    # 3. 加密靜態 PPTX
    pptx_enc = encrypt_bytes(pptx_path.read_bytes(), password)
    pptx_out = DOCS_DIR / "report.pptx.enc"
    pptx_out.write_text(json.dumps(pptx_enc, separators=(",", ":")), encoding="utf-8")

    print(f"✅ 已產出加密線上版至：{DOCS_DIR}")
    print(f"   - {index_out.name} ({index_out.stat().st_size:,} bytes)")
    print(f"   - {pres_out.name} ({pres_out.stat().st_size:,} bytes)")
    print(f"   - {pptx_out.name} ({pptx_out.stat().st_size:,} bytes)")


def main():
    parser = argparse.ArgumentParser(description="建置 AES-256-GCM 密碼保護線上版靜態網站（docs/）")
    parser.add_argument("--password", help="線上版瀏覽密碼")
    parser.add_argument("--save-password", action="store_true", help="將密碼儲存至本機 config/site_password.txt（不入 Git）")
    args = parser.parse_args()
    pw = resolve_password(args.password)
    build_online_site(pw, save_password=args.save_password)


if __name__ == "__main__":
    main()
