"""5~10초 목록 쇼츠 (코메닥 12:30 자리, 2026-12-31 원장님 결정): 흐린 실사 배경 한 장 + 제목 두 줄 + 번호 목록 9~10줄.

  python story_anim/build_list.py <spec.json>

spec: {"out": "...mp4", "png": "...png", "bg": "배경.jpg", "seconds": 8, "bgm": "06_어쿠스틱_희망.mp3",
       "title": ["줄1", "줄2"], "hl": ["강조 낱말", ...],   # 제목 중 노랑·주황으로 칠할 낱말
       "items": ["항목1", ...], "ask": "나는 몇 개나 해당되나요?",
       "cover": ["줄1", "줄2", "줄3"]}   # 있으면 <번호>_커버.jpg도 만듦
얼굴·자격 표시 없음, 목록은 어두운 띠 위 흰 글자.
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from shorts_editor.config import FONTS_DIR  # noqa: E402

W, H = 1080, 1920
BOLD = str(FONTS_DIR / "GmarketSansBold.otf")
YEL, ORG, WHITE = (255, 214, 0), (255, 140, 30), (255, 255, 255)


def f(size):
    return ImageFont.truetype(BOLD, size)


def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def title_line(d, y, line, hls, size):
    """낱말 단위로 강조색을 칠해 가운데 정렬."""
    fnt = f(size)
    while d.textlength(line, font=fnt) > 1000:
        fnt = f(fnt.size - 4)
    parts, rest = [], line
    while rest:
        hit = min(((rest.find(h), h) for h in hls if h in rest), default=None)
        if not hit:
            parts.append((rest, WHITE)); break
        i, h = hit
        if i:
            parts.append((rest[:i], WHITE))
        parts.append((h, YEL if hls.index(h) % 2 == 0 else ORG))
        rest = rest[i + len(h):]
    x = W / 2 - d.textlength(line, font=fnt) / 2
    for txt, col in parts:
        d.text((x, y), txt, font=fnt, fill=col, stroke_width=8, stroke_fill=(0, 0, 0))
        x += d.textlength(txt, font=fnt)
    return fnt.size


def draw(spec, base: Path) -> Image.Image:
    bg = cover(Image.open(base / spec["bg"]).convert("RGB"), W, H)
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(14))).enhance(0.55)
    im = bg.convert("RGBA")
    ov = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(ov)
    y = 190
    for i, line in enumerate(spec["title"]):
        y += title_line(d, y, line, spec.get("hl", []), 104 if i == 0 else 112) + 24
    y += 50
    items = spec["items"]
    n = len(items)
    gap = 14
    rh = min(112, (1660 - y - (n - 1) * gap) // n)
    fi, fn = f(int(rh * .5)), f(int(rh * .5))
    for k, it in enumerate(items):
        top = y + k * (rh + gap)
        d.rounded_rectangle([70, top, W - 70, top + rh], radius=18, fill=(10, 12, 22, 215))
        d.text((125, top + rh / 2), str(k + 1), font=fn, fill=YEL, anchor="mm")
        d.text((185, top + rh / 2), it, font=fi, fill=WHITE, anchor="lm")
    if spec.get("ask"):
        fa = f(62)
        d.text((W / 2, 1745), spec["ask"], font=fa, fill=YEL, anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0))
    return Image.alpha_composite(im, ov).convert("RGB")


COVER_COLORS = [YEL, WHITE, ORG, (120, 220, 255)]


def make_cover(spec, base: Path) -> Image.Image:
    """코메닥 5주차 고정 커버 틀: 사물 화면 + 3~4줄 큰 글씨, 줄마다 다른 색 (문구만 바꿈)."""
    bg = cover(Image.open(base / spec["bg"]).convert("RGB"), W, H)
    im = bg.convert("RGBA")
    ov = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(ov)
    for yy in range(1150):
        d.line([(0, yy), (W, yy)], fill=(8, 10, 22, int(215 * max(0, 1 - yy / 1150) ** 0.7)))
    lines = spec["cover"]
    y = 230
    for i, line in enumerate(lines):
        fnt = f(170)
        while d.textlength(line, font=fnt) > 1000:
            fnt = f(fnt.size - 6)
        d.text((W / 2, y), line, font=fnt, fill=COVER_COLORS[i % 4], anchor="mt", stroke_width=12, stroke_fill=(0, 0, 0))
        y += int(fnt.size * 1.15)
    return Image.alpha_composite(im, ov).convert("RGB")


def main():
    sp = Path(sys.argv[1]).resolve()
    spec = json.loads(sp.read_text())
    base = sp.parent
    png = base / spec.get("png", "list.png")
    draw(spec, base).save(png)
    if spec.get("cover"):
        make_cover(spec, base).save(base / spec["out"].replace("_쇼츠.mp4", "_커버.jpg"), quality=92)
    out = base / spec["out"]
    secs = spec.get("seconds", 8)
    bgm = ROOT / "data/story/bgm_lib" / spec["bgm"]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-framerate", "30", "-i", str(png),
                    "-i", str(bgm), "-t", str(secs), "-vf", "format=yuv420p",
                    "-af", f"volume=-14dB,afade=t=in:d=0.3,afade=t=out:st={secs - 1.2}:d=1.2",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", str(out)], check=True)
    print(out)


if __name__ == "__main__":
    main()
