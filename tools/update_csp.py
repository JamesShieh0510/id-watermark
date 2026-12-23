#!/usr/bin/env python3
"""重新計算每個頁面內嵌 <script> / <style> 的 SHA-256，寫回 <meta> 和 _headers 裡對應的 CSP。

改過任何頁面的程式或樣式之後跑一次：
    python3 tools/update_csp.py
只用 Python 標準函式庫。加上 --check 只檢查不寫入（給測試用）。

每個頁面在 _headers 有自己的規則（見 PAGES），只改那一段的 CSP，不會動到別的頁面。
"""
import base64
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
HEADERS = PUBLIC / "_headers"
README = ROOT / "README.md"
# (頁面檔案, _headers 裡的規則路徑)
PAGES = [
    ("index.html", "/"),
    ("watermark/index.html", "/watermark/*"),
    ("hacker-game/index.html", "/hacker-game/*"),
]
# README 公開這個檔案的 SHA-256，讓人核對線上檔案
README_FILE = "watermark/index.html"
SHA_RE = re.compile(r"(<!-- index-sha256 -->`)[0-9a-f]{64}(`<!-- /index-sha256 -->)")


def digest(body: str) -> str:
    return "sha256-" + base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode()


LD_RE = re.compile(r'<script type="application/(?:ld\+json|json" id="levels)">(.*?)</script>', re.S)


def hashes(name: str, html: str):
    # 結構化資料（JSON-LD）和遊戲關卡（JSON）是資料不是程式，瀏覽器不會執行，CSP 不用列 hash；
    # 但要確定它是合法 JSON，裡面也不能藏 </script>
    for block in LD_RE.findall(html):
        json.loads(block)
    html = LD_RE.sub("", html)
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    styles = re.findall(r"<style>(.*?)</style>", html, re.S)
    if len(scripts) > 1 or len(styles) > 1 or re.search(r"<(script|style)\s[^>]*>", html):
        raise SystemExit(f"{name}：最多一個 <script> 和一個 <style>，而且不能帶屬性")
    return (digest(scripts[0]) if scripts else None), (digest(styles[0]) if styles else None)


def patch_csp(text: str, sh, st) -> str:
    if sh:
        text = re.sub(r"script-src '[^']*'", f"script-src '{sh}'", text)
    elif "script-src" in text:
        raise SystemExit("頁面沒有 <script>，CSP 卻有 script-src")
    if st:
        text = re.sub(r"style-src '[^']*'", f"style-src '{st}'", text)
    return text


def patch_block(headers: str, rule: str, sh, st) -> str:
    # 找到「規則路徑」那一行，只改它底下（縮排行）的 CSP
    m = re.search(r"^" + re.escape(rule) + r"[ \t]*\n((?:[ \t]+.*\n?)*)", headers, re.M)
    if not m or "Content-Security-Policy" not in m.group(1):
        raise SystemExit(f"_headers 找不到 {rule} 的 Content-Security-Policy")
    body = patch_csp(m.group(1), sh, st)
    return headers[:m.start(1)] + body + headers[m.end(1):]


def main() -> int:
    headers = old_headers = HEADERS.read_text(encoding="utf-8")
    changed, written = False, {}
    for name, rule in PAGES:
        path = PUBLIC / name
        html = path.read_text(encoding="utf-8")
        sh, st = hashes(name, html)
        new_html = patch_csp(html, sh, st)
        headers = patch_block(headers, rule, sh, st)
        written[name] = new_html
        changed |= new_html != html
        print(f"{name:22} script {sh or '-'}  style {st}")
    readme = README.read_text(encoding="utf-8")
    file_sha = hashlib.sha256(written[README_FILE].encode("utf-8")).hexdigest()
    new_readme = SHA_RE.sub(lambda m: m.group(1) + file_sha + m.group(2), readme)
    changed |= headers != old_headers or new_readme != readme
    if "--check" in sys.argv:
        print("CSP hash 正確" if not changed else "CSP hash 過期，請跑 python3 tools/update_csp.py")
        return 1 if changed else 0
    for name, text in written.items():
        (PUBLIC / name).write_text(text, encoding="utf-8")
    HEADERS.write_text(headers, encoding="utf-8")
    README.write_text(new_readme, encoding="utf-8")
    print(f"{README_FILE} sha256 {file_sha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
