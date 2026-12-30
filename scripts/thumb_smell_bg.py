"""냄새 편 썸네일 배경 (2026-12-30): 장면을 줄여 왼쪽 위에 놓고 빈 곳은 같은 장면을 흐리게 채운 뒤,
노란 냄새 물결과 빨간 점선 동그라미를 얹는다 (잘된 냄새 영상 h9Rw9sj78-M·-lDXg1wMLbw·MFS5Aozcsa8의 공통점).
사용법: python scripts/thumb_smell_bg.py 설정.json 결과.png
설정: {"src", "w": 장면 폭, "x", "y", "waves": [[시작x, 시작y, 끝x, 끝y], ...], "circle": [cx, cy, 반지름]} (1280x720 기준)"""
import json
import math
import sys

from PIL import Image, ImageDraw, ImageFilter

W, H, K = 1280, 720, 2
c = json.load(open(sys.argv[1], encoding="utf-8"))
src = Image.open(c["src"]).convert("RGB")
im = src.resize((W, round(src.height * W / src.width))).crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(30))
s = src.resize((c["w"], round(src.height * c["w"] / src.width)), Image.LANCZOS)
m = Image.new("L", s.size, 0)
F = 50   # 가장자리 번짐
ImageDraw.Draw(m).rectangle((F if c["x"] > 0 else 0, F if c["y"] > 0 else 0, s.width - F, s.height - F), fill=255)
im.paste(s, (c["x"], c["y"]), m.filter(ImageFilter.GaussianBlur(F / 2)))
ov = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
for x0, y0, x1, y1 in c.get("waves", []):
    L, a = math.hypot(x1 - x0, y1 - y0), math.atan2(y1 - y0, x1 - x0)
    for width, col in ((9, (40, 30, 0, 170)), (0, (255, 224, 0, 255))):   # 어두운 테두리 → 노란 물결
        for i in range(500):
            t = i / 499
            u, v = t * L, 15 * math.sin(t * L / 24)
            r = (2 + 9 * math.sin(math.pi * t) + width / 2) * K
            px, py = (x0 + u * math.cos(a) - v * math.sin(a)) * K, (y0 + u * math.sin(a) + v * math.cos(a)) * K
            d.ellipse((px - r, py - r, px + r, py + r), fill=col)
if c.get("circle"):
    x, y, r = (v * K for v in c["circle"])
    for i in range(18):
        d.arc((x - r, y - r, x + r, y + r), i * 20, i * 20 + 12, fill=(232, 38, 43, 255), width=9 * K)
im.paste(ov.resize((W, H), Image.LANCZOS), (0, 0), ov.resize((W, H), Image.LANCZOS))
im.save(sys.argv[2])
