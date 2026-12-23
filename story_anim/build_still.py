"""정지 화면형 쇼츠 (SH-10B 계열): 한 장짜리 목록 화면 + 잔잔한 배경음악.

  python story_anim/build_still.py <spec.json>

spec: {"out": "...mp4", "png": "...png", "seconds": 10, "bgm": "04_포근_로파이피아노.mp3",
       "title": ["줄1", "줄2"], "sub": "부제", "items": [["항목", "짧은 설명"], ...], "footer": "맨 아래 한 줄",
       "theme": "cream" | "navy", "mark": "x" | "num"}
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from shorts_editor.config import FONTS_DIR  # noqa: E402

W, H = 1080, 1920
BOLD = str(FONTS_DIR / "GmarketSansBold.otf")
MED = str(FONTS_DIR / "GmarketSansMedium.otf")
THEMES = {
    "cream": {"bg": (250, 244, 232), "title": (20, 20, 20), "hl": (255, 212, 0), "item": (25, 25, 25),
              "desc": (110, 100, 90), "mark": (226, 52, 52), "card": (255, 255, 255), "foot": (226, 52, 52)},
    "navy": {"bg": (14, 20, 44), "title": (251, 198, 0), "hl": None, "item": (255, 255, 255),
             "desc": (170, 180, 205), "mark": (226, 52, 52), "card": (28, 38, 74), "foot": (251, 198, 0)},
}


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.truetype(BOLD, size)


def draw(spec) -> Image.Image:
    th = THEMES[spec.get("theme", "cream")]
    im = Image.new("RGB", (W, H), th["bg"])
    d = ImageDraw.Draw(im)
    y = 250
    for i, line in enumerate(spec["title"]):
        f = font(BOLD, 112 if i else 96)
        w = d.textlength(line, font=f)
        while w > 980:
            f = font(BOLD, f.size - 4)
            w = d.textlength(line, font=f)
        if th["hl"] and i == len(spec["title"]) - 1:
            d.rectangle([W / 2 - w / 2 - 14, y + f.size * .45, W / 2 + w / 2 + 14, y + f.size * 1.05], fill=th["hl"])
        d.text((W / 2, y), line, font=f, fill=th["title"], anchor="mt")
        y += f.size + 26
    if spec.get("sub"):
        d.text((W / 2, y + 14), spec["sub"], font=font(MED, 48), fill=th["desc"], anchor="mt")
        y += 100
    y += 30
    n = len(spec["items"])
    rh = min(190, (1640 - y) // n)
    fi, fd = font(BOLD, 60), font(MED, 40)
    for k, (item, desc) in enumerate(spec["items"]):
        top = y + k * rh
        d.rounded_rectangle([70, top, W - 70, top + rh - 24], radius=34, fill=th["card"])
        cx, cy = 150, top + (rh - 24) / 2
        d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=th["mark"])
        if spec.get("mark", "x") == "x":
            for s in (1, -1):
                d.line([cx - 22, cy - 22 * s, cx + 22, cy + 22 * s], fill=(255, 255, 255), width=11)
        else:
            d.text((cx, cy + 2), str(k + 1), font=font(BOLD, 56), fill=(255, 255, 255), anchor="mm")
        d.text((230, cy - 30 if desc else cy), item, font=fi, fill=th["item"], anchor="lm")
        if desc:
            d.text((232, cy + 36), desc, font=fd, fill=th["desc"], anchor="lm")
    if spec.get("footer"):
        d.text((W / 2, 1700), spec["footer"], font=font(BOLD, 54), fill=th["foot"], anchor="mm")
    return im


def main():
    spec_path = Path(sys.argv[1]).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    base = spec_path.parent
    png, out = base / spec["png"], base / spec["out"]
    draw(spec).save(png)
    sec = spec.get("seconds", 10)
    bgm = ROOT / "data/story/bgm_lib" / spec["bgm"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(png),
                    "-stream_loop", "-1", "-i", str(bgm), "-t", str(sec),
                    "-af", f"loudnorm=I=-18:TP=-2,afade=t=in:d=0.3,afade=t=out:st={sec - 1}:d=1",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
    print(out)


if __name__ == "__main__":
    main()
