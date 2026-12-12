"""좌우 전후 패널 배경 (2026-12-12, vidIQ 관련 주제 1위 기능의학의사 김원장 aHvw21NMfDs 썸네일 분석).

왼쪽 비포(빨간 테두리 번짐), 오른쪽 애프터(초록 번짐), 증상 부위에 빨간 동그라미, 가운데 노란 화살표.
글자·원장님은 이 결과를 배경으로 make_thumbnail_talk.py가 얹는다.

사용법: python scripts/make_ba_panels.py 설정.json 결과.jpg
설정: {"before", "after", "crop": [x0, y0, x1, y1] (원본 좌표, 두 사진 같은 크기·구도),
       "circle": [cx, cy, r] (원본 좌표), "after_circle_dx" (화면 px), "arrow_y", "tint": {"before": "#B3121B", "after": "#0E7A3A"}}
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
W, H = 1280, 720
PW = W // 2


def panel(src, crop, tint):
    im = Image.open(ROOT / src).convert("RGB").crop(crop).resize((PW, H), Image.LANCZOS)
    yy, xx = np.mgrid[0:H, 0:PW]
    d = np.sqrt(((xx - PW / 2) / (PW / 2)) ** 2 + ((yy - H * 0.4) / (H * 0.62)) ** 2)
    a = np.clip((d - 0.6) / 0.6, 0, 1) * 0.85
    col = Image.new("RGB", (PW, H), tint)
    return Image.composite(col, im, Image.fromarray((a * 255).astype(np.uint8)))


def main():
    cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    x0, y0, x1, y1 = cfg["crop"]
    s = PW / (x1 - x0)
    tint = cfg.get("tint", {})
    canvas = Image.new("RGB", (W, H))
    canvas.paste(panel(cfg["before"], cfg["crop"], tint.get("before", "#B3121B")), (0, 0))
    canvas.paste(panel(cfg["after"], cfg["crop"], tint.get("after", "#0E7A3A")), (PW, 0))
    d = ImageDraw.Draw(canvas)
    d.line((PW, 0, PW, H), fill="white", width=4)
    cx, cy, r = cfg["circle"]
    cx, cy, r = (cx - x0) * s, (cy - y0) * s, r * s
    adx = cfg.get("after_circle_dx", 0)  # 원장님 자리를 비우려 애프터 동그라미만 옮긴다 (나은 피부는 어디나 같다)
    for ox in (0, PW + adx):
        d.ellipse((ox + cx - r, cy - r, ox + cx + r, cy + r), outline="white", width=14)
        d.ellipse((ox + cx - r + 3, cy - r + 3, ox + cx + r - 3, cy + r - 3), outline="#E8262B", width=8)
    # 노란 화살표 (검은 테두리, 그림자)
    ay = cfg.get("arrow_y", cy)
    pts = [(-70, -26), (20, -26), (20, -62), (88, 0), (20, 62), (20, 26), (-70, 26)]
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).polygon([(PW + x + 8, ay + y + 8) for x, y in pts], fill=150)
    canvas.paste(Image.new("RGB", (W, H), "black"), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)))
    d.polygon([(PW + x, ay + y) for x, y in pts], fill="#FFD400", outline="#111111", width=7)
    canvas.save(sys.argv[2], quality=95)
    print("ok", sys.argv[2])


if __name__ == "__main__":
    main()
