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
    if "--check" in sys.argv:
        ok = new_html == html and new_headers == HEADERS.read_text(encoding="utf-8")
        print("CSP hash 正確" if ok else "CSP hash 過期，請跑 python3 tools/update_csp.py")
        return 0 if ok else 1
    HTML.write_text(new_html, encoding="utf-8")
    HEADERS.write_text(new_headers, encoding="utf-8")
    print("script", sh)
    print("style ", st)
    return 0


if __name__ == "__main__":
    sys.exit(main())
