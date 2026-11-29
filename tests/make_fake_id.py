#!/usr/bin/env python3
"""產生一張假的身分證照片（標示「範例」），並塞進假的 GPS / 相機 EXIF，
用來驗證工具輸出後 EXIF 會被去除。需要 Pillow。

    python tests/make_fake_id.py out.jpg
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    os.path.expanduser("~/Library/Fonts/NotoSansCJKtc-Bold.ttf"),
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
]


def font(size):
    for p in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def main(out):
    W, H = 1600, 1010
    img = Image.new("RGB", (W, H), (226, 236, 232))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([20, 20, W - 20, H - 20], radius=40, outline=(60, 120, 110), width=8)
    d.rectangle([20, 20, W - 20, 150], fill=(70, 140, 125))
    d.text((70, 45), "中華民國國民身分證（範例）", font=font(62), fill="white")
    rows = [("姓名", "王小明"), ("出生", "民國 80 年 1 月 1 日"), ("性別", "男"),
            ("發證", "112 年 1 月 1 日 北市"), ("統一編號", "A1XXXXXXXX")]
    y = 210
    for k, v in rows:
        d.text((80, y), k, font=font(44), fill=(70, 90, 90))
        d.text((330, y), v, font=font(56), fill=(20, 30, 30))
        y += 135
    d.rectangle([1130, 210, 1500, 690], fill=(190, 205, 200), outline=(120, 140, 135), width=4)
    d.text((1235, 420), "照片", font=font(60), fill=(110, 125, 120))
    d.text((1060, 860), "範例 SAMPLE", font=font(80), fill=(200, 40, 50))

    exif = Image.Exif()
    exif[0x010F] = "FakeCam"          # Make
    exif[0x0110] = "FakePhone 15"     # Model
    exif[0x0132] = "2026:11:29 10:00:00"
    gps = exif.get_ifd(0x8825)
    gps[1] = "N"
    gps[2] = (25.0, 2.0, 0.0)          # 台北附近的假座標
    gps[3] = "E"
    gps[4] = (121.0, 33.0, 0.0)
    img.save(out, "JPEG", quality=92, exif=exif)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "fake_id.jpg")
