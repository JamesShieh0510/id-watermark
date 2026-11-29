#!/usr/bin/env python3
"""產生 PWA 圖示（深色底＋盾牌＋斜向浮水印線）。需要 Pillow。

    python tools/make_icons.py
"""
import pathlib

from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).resolve().parent.parent / "public" / "watermark" / "icons"
BG = (10, 14, 19)
ACCENT = (62, 240, 192)
RED = (255, 90, 106)


def icon(size, maskable=False, rounded=True):
    S = size * 4  # 超取樣再縮小，邊緣比較平滑
    im = Image.new("RGBA", (S, S), BG + (255,) if (maskable or not rounded) else (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if rounded and not maskable:
        d.rounded_rectangle((0, 0, S - 1, S - 1), radius=S * 0.22, fill=BG)
    # maskable 要把圖案縮在中間 80% 安全區
    k = 0.62 if maskable else 0.78
    cx, cy, w = S / 2, S / 2, S * k
    top, bot = cy - w * 0.5, cy + w * 0.5
    left, right = cx - w * 0.42, cx + w * 0.42
    shield = [(cx, top), (right, top + w * 0.14), (right, cy + w * 0.02),
              (cx + w * 0.30, cy + w * 0.32), (cx, bot), (cx - w * 0.30, cy + w * 0.32),
              (left, cy + w * 0.02), (left, top + w * 0.14)]
    d.polygon(shield, fill=(15, 42, 36), outline=ACCENT, width=int(S * 0.035))
    # 證件卡
    cw, ch = w * 0.46, w * 0.30
    d.rounded_rectangle((cx - cw / 2, cy - ch / 2 - w * 0.04, cx + cw / 2, cy + ch / 2 - w * 0.04),
                        radius=S * 0.02, outline=ACCENT, width=int(S * 0.025))
    # 斜向浮水印線
    lw = int(S * 0.035)
    d.line((cx - w * 0.30, cy + w * 0.20, cx + w * 0.30, cy - w * 0.28), fill=RED, width=lw)
    return im.resize((size, size), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    icon(192).save(OUT / "icon-192.png")
    icon(512).save(OUT / "icon-512.png")
    icon(512, maskable=True).save(OUT / "maskable-512.png")
    icon(180, rounded=False).convert("RGB").save(OUT / "apple-touch-icon-180.png")  # iOS 自己會切圓角
    print("ok", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
