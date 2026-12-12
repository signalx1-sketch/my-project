"""계절 손글씨형 썸네일 (2026-12-12, 사용자 레퍼런스: 권혁수의 알러지스쿨 sinSPMRcsQY '왔다. 그 계절..').

계절 배경(단풍 보케 등) 가득, 원장님 누끼를 가운데 아래에 크게, 위쪽에 굵은 손글씨 한 줄
(검은 글자 + 흰 테두리 + 아래 그림자), 원장님 옆에 작은 이름표 상자. 레퍼런스의 문구·그림은 베끼지 않고 틀만 따른다.

사용법: python scripts/make_thumbnail_season.py 설정.json 결과.jpg
설정: {"bg": {"src", "dark"}, "person": {"src", "mask", "h", "cx", "bottom", "beauty"},
       "title": {"text", "font", "size", "y", "fill", "stroke", "stroke_color", "shadow"},
       "label": {"lines": [...], "x", "y", "size"}, "marks": [{"text", "x", "y", "size", "color", "angle"}]}
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from make_thumbnail import beautify  # noqa: E402

W, H = 1280, 720
FONTS = ROOT / "assets" / "fonts"


def font(name, size):
    p = FONTS / "thumb" / name
    if not p.exists():
        p = FONTS / name
    return ImageFont.truetype(str(p), size)


def cover(src):
    im = Image.open(ROOT / src if not Path(src).is_absolute() else src).convert("RGB")
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))


def person(canvas, spec):
    im = Image.open(ROOT / spec["src"]).convert("RGB")
    mask = Image.open(ROOT / spec["mask"]).convert("L").resize(im.size)
    if spec.get("beauty"):
        im = beautify(im)
    box = mask.getbbox()
    im, mask = im.crop(box), mask.crop(box)
    s = spec["h"] / im.height
    im = im.resize((round(im.width * s), spec["h"]), Image.LANCZOS)
    mask = mask.resize(im.size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))
    x = round(spec.get("cx", W / 2) - im.width / 2)
    y = H - spec["h"] + spec.get("bottom", 0)
    # 뒤에 은은한 그림자로 배경에서 띄운다
    sh = Image.new("L", canvas.size, 0)
    sh.paste(mask, (x + 10, y + 10))
    sh = sh.filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * 0.45)
    canvas.paste(Image.new("RGB", canvas.size, "black"), (0, 0), sh)
    canvas.paste(im, (x, y), mask)


def outlined(d, xy, text, f, fill, stroke, stroke_color, shadow, anchor="mm"):
    if shadow:
        d.text((xy[0] + shadow, xy[1] + shadow), text, font=f, fill="#1a1a1a", anchor=anchor,
               stroke_width=stroke, stroke_fill="#1a1a1a")
    d.text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_color)


def main():
    cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    canvas = cover(cfg["bg"]["src"])
    canvas = ImageEnhance.Brightness(canvas).enhance(cfg["bg"].get("dark", 1.0))
    person(canvas, cfg["person"])
    d = ImageDraw.Draw(canvas)
    t = cfg["title"]
    f = font(t.get("font", "Gaegu-Bold.ttf"), t["size"])
    # 화면 폭에 맞게 줄인다
    while d.textlength(t["text"], font=f) > W - 90:
        f = font(t.get("font", "Gaegu-Bold.ttf"), f.size - 4)
    outlined(d, (W / 2, t.get("y", 120)), t["text"], f, t.get("fill", "#111111"), t.get("stroke", 10),
             t.get("stroke_color", "white"), t.get("shadow", 9))
    lab = cfg.get("label")
    if lab:
        lf = font("Pretendard-Bold.otf", lab.get("size", 30))
        lh = lab.get("size", 30) * 1.3
        w = max(d.textlength(s, font=lf) for s in lab["lines"]) + 30
        h = lh * len(lab["lines"]) + 16
        d.rounded_rectangle((lab["x"], lab["y"], lab["x"] + w, lab["y"] + h), 6, fill=(250, 246, 238))
        for i, s in enumerate(lab["lines"]):
            d.text((lab["x"] + w / 2, lab["y"] + 8 + lh * (i + 0.5)), s, font=lf, fill="#222222", anchor="mm")
    for m in cfg.get("marks", []):
        mf = font(m.get("font", "Gaegu-Bold.ttf"), m.get("size", 70))
        layer = Image.new("RGBA", (W, H))
        ld = ImageDraw.Draw(layer)
        outlined(ld, (W / 2, H / 2), m["text"], mf, m.get("color", "#E8262B"), 7, "white", 0)
        layer = layer.rotate(m.get("angle", 0), center=(W / 2, H / 2))
        canvas.paste(layer, (round(m["x"] - W / 2), round(m["y"] - H / 2)), layer)
    canvas.save(sys.argv[2], quality=93)
    print("ok", sys.argv[2])


if __name__ == "__main__":
    main()
