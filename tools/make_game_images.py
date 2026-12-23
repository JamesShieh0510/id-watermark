#!/usr/bin/env python3
"""用遊戲頁面裡的場景 SVG 產生 og.png（1200x630）和 icon-192.png。需要 playwright。

    ~/video-work/.venv/bin/python tools/make_game_images.py
"""
import pathlib
import re

from playwright.sync_api import sync_playwright

OUT = pathlib.Path(__file__).resolve().parent.parent / "public" / "hacker-game"
html = (OUT / "index.html").read_text(encoding="utf-8")
svg = re.search(r'<svg class="scene".*?</svg>', html, re.S).group(0).replace('data-act="1"', 'data-act="2"')
style = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
base = f"<meta charset=utf-8><style>{style} body{{margin:0;overflow:hidden}} *{{animation:none!important}}"

with sync_playwright() as pw:
    try:
        b = pw.chromium.launch()
    except Exception:
        b = pw.chromium.launch(channel="chrome", headless=True)
    p = b.new_page(viewport={"width": 1200, "height": 630})
    p.set_content(base + "main{max-width:none;padding:0;display:flex;height:630px;align-items:center;background:#0a0e13}"
                  "h1{white-space:nowrap}.scene{width:667px;height:630px;border-radius:0;flex:none}"
                  "div{padding:0 0 0 52px;flex:1}h1{font-size:72px;margin:0 0 22px}p{font-size:32px;color:#a3b1c0}</style>"
                  "<main><div><h1>駭客來了！<br>你逃得掉嗎？</h1><p>防駭闖關遊戲</p><p>@ai.jamessh</p></div>" + svg + "</main>")
    p.screenshot(path=str(OUT / "og.png"))
    p = b.new_page(viewport={"width": 192, "height": 192})
    icon = svg.replace('viewBox="0 0 360 340"', 'viewBox="38 22 140 140"')
    p.set_content(base + ".scene{width:192px;height:192px;border-radius:0}</style>" + icon)
    p.screenshot(path=str(OUT / "icon-192.png"))
    b.close()
