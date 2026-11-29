#!/usr/bin/env python3
"""重新計算 public/index.html 內嵌 <script> / <style> 的 SHA-256，寫回 CSP。

改過 index.html 的程式或樣式之後跑一次：
    python3 tools/update_csp.py
只用 Python 標準函式庫。加上 --check 只檢查不寫入（給測試用）。
"""
import base64
import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / "public" / "index.html"
HEADERS = ROOT / "public" / "_headers"
README = ROOT / "README.md"
SHA_RE = re.compile(r"(<!-- index-sha256 -->`)[0-9a-f]{64}(`<!-- /index-sha256 -->)")


def digest(body: str) -> str:
    return "sha256-" + base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode()


def main() -> int:
    html = HTML.read_text(encoding="utf-8")
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    styles = re.findall(r"<style>(.*?)</style>", html, re.S)
    if len(scripts) != 1 or len(styles) != 1:
        print("index.html 必須剛好有一個 <script> 和一個 <style>", file=sys.stderr)
        return 1
    sh, st = digest(scripts[0]), digest(styles[0])

    def patch(text: str) -> str:
        text = re.sub(r"script-src '[^']*'", f"script-src '{sh}'", text)
        return re.sub(r"style-src '[^']*'", f"style-src '{st}'", text)

    new_html, new_headers = patch(html), patch(HEADERS.read_text(encoding="utf-8"))
    # README 公開 index.html 的 SHA-256，讓人核對線上檔案（每次改 index.html 自動更新）
    readme = README.read_text(encoding="utf-8")
    file_sha = hashlib.sha256(new_html.encode("utf-8")).hexdigest()
    new_readme = SHA_RE.sub(lambda m: m.group(1) + file_sha + m.group(2), readme)
    if "--check" in sys.argv:
        ok = new_html == html and new_headers == HEADERS.read_text(encoding="utf-8") and new_readme == readme
        print("CSP hash 正確" if ok else "CSP hash 過期，請跑 python3 tools/update_csp.py")
        return 0 if ok else 1
    HTML.write_text(new_html, encoding="utf-8")
    HEADERS.write_text(new_headers, encoding="utf-8")
    README.write_text(new_readme, encoding="utf-8")
    print("script", sh)
    print("style ", st)
    print("index ", file_sha)
    return 0


if __name__ == "__main__":
    sys.exit(main())
