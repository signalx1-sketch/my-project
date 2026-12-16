"""순위·직업 라인업형 썸네일 (2026-12-16, 사용자 벤치마크: '몸값 오르는 직업 TOP7', 203배 아웃라이어).

어두운 남색 밤 배경(줄 선 사람들 + AI 얼굴), 머리 위 숫자 동그라미(초록, 1등만 노랑), 가운데 아래
작은 노란 상자 태그('AI시대') → 따옴표 흰 줄 → 아주 큰 노란 줄. 원장님은 오른쪽에 금빛 후광으로 띄운다.
글꼴은 Black Han Sans (벤치마크의 굵은 고딕), 손글씨는 초록 NanumPen.

사용법: python scripts/make_thumbnail_rank.py 설정.json 결과.jpg
설정: {"bg": {"src", "scale", "at", "dark", "blue"}, "numbers": [[x, y, "7", "green"|"gold"], ...],
       "tag": "AI시대", "quote": "이 사람은 더 귀해진다", "big": [[글, 색], ...], "quote_size", "big_size", "y",
       "doc": {"src", "mask", "h", "x", "y", "glow"}, "hand": {"lines", "x", "y", "size", "color", "angle"},
       "frame": {"color", "width"}}
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageChops

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from make_thumbnail import beautify  # noqa: E402

W, H = 1280, 720
HEAVY = str(ROOT / "assets" / "fonts" / "thumb" / "BlackHanSans-Regular.ttf")
HAND = str(ROOT / "assets" / "fonts" / "thumb" / "NanumPenScript-Regular.ttf")


def background(spec):
    im = Image.open(ROOT / spec["src"]).convert("RGB")
    s = spec.get("scale", max(W / im.width, H / im.height))
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    tx, ty = spec.get("at", [W / 2, H / 2])
    c = Image.new("RGB", (W, H))
    c.paste(im, (round(tx - im.width / 2), round(ty - im.height / 2)))
    c = ImageEnhance.Brightness(c).enhance(spec.get("dark", 1.0))
    if spec.get("blue"):  # 남색 밤 톤으로
        tint = Image.new("RGB", (W, H), "#0A1C46")
        c = Image.blend(c, ImageChops.multiply(c, Image.new("RGB", (W, H), "#6E9CFF")), spec["blue"])
        c = Image.blend(c, tint, spec["blue"] * 0.25)
    # 아래쪽은 글자가 잘 보이게 검게
    g = Image.linear_gradient("L").resize((W, H)).point(lambda v: max(0, int((v - 110) * 1.8)))
    c = Image.composite(Image.new("RGB", (W, H), "black"), c, g.point(lambda v: min(235, v)))
    return c


def circle(draw, x, y, txt, kind, r=38):
    fill = "#FFE600" if kind == "gold" else "#8BE33C"
    draw.ellipse((x - r - 4, y - r - 4, x + r + 4, y + r + 4), fill="#111111")
    draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)
    f = ImageFont.truetype(HEAVY, int(r * 1.5))
    draw.text((x, y + 2), txt, font=f, fill="#111111", anchor="mm")


def doctor(canvas, spec):
    im = Image.open(ROOT / spec["src"]).convert("RGB")
    if spec.get("beauty", True):
        im = beautify(im)
    m = Image.open(ROOT / spec["mask"]).convert("L").resize(im.size)
    s = spec["h"] / im.height
    im = im.resize((round(im.width * s), spec["h"]), Image.LANCZOS)
    m = m.resize(im.size, Image.LANCZOS)
    x, y = spec["x"], spec["y"]
    if spec.get("glow", True):  # 금빛 후광 (벤치마크 1등처럼)
        halo = Image.new("L", (W, H), 0)
        halo.paste(m.point(lambda v: 255 if v > 100 else 0), (x, y))
        big = halo.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(28))
        gold = Image.new("RGB", (W, H), "#FFB52E")
        canvas.paste(Image.composite(gold, canvas, big.point(lambda v: min(255, int(v * 1.6)))), (0, 0))
        rim = halo.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(3))
        canvas.paste(Image.composite(Image.new("RGB", (W, H), "#FFE08A"), canvas, rim), (0, 0))
    canvas.paste(im, (x, y), m)
    if spec.get("fade_bottom", 120):  # 아래로 갈수록 어둡게 (글자 뒤)
        fb = spec.get("fade_bottom", 120)
        g = Image.linear_gradient("L").resize((W, fb))
        layer = Image.new("RGB", (W, H), "black")
        mask = Image.new("L", (W, H), 0)
        mask.paste(g.point(lambda v: int(v * 0.85)), (0, H - fb - 60))
        mask.paste(int(255 * 0.85), (0, H - 60, W, H))
        canvas.paste(Image.composite(layer, canvas, mask), (0, 0))


SPACE = 0.45  # Black Han Sans 띄어쓰기가 넓어서 벤치마크처럼 좁힌다


def _chunks(parts):
    for t, col in parts:
        for i, w in enumerate(t.split(" ")):
            if i:
                yield " ", col
            if w:
                yield w, col


def _w(draw, t, font):
    return draw.textlength(" ", font=font) * SPACE if t == " " else draw.textlength(t, font=font)


def text_center(draw, y, parts, font, stroke, cx=W // 2):
    ch = list(_chunks(parts))
    x = cx - sum(_w(draw, t, font) for t, _ in ch) / 2
    for t, col in ch:
        if t != " ":
            draw.text((x, y), t, font=font, fill=col, stroke_width=stroke, stroke_fill="#0B0B0B")
        x += _w(draw, t, font)


def main():
    cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = sys.argv[2]
    c = background(cfg["bg"])
    if cfg.get("doc"):
        doctor(c, cfg["doc"])
    d = ImageDraw.Draw(c)
    for x, y, t, k in cfg.get("numbers", []):
        circle(d, x, y, t, k)
    y = cfg.get("y", 410)
    cx = cfg.get("cx", W // 2)
    if cfg.get("tag"):  # 작은 노란 상자 (살짝 기울임)
        tf = ImageFont.truetype(HEAVY, cfg.get("tag_size", 50))
        tw = d.textlength(cfg["tag"], font=tf)
        tag = Image.new("RGBA", (int(tw) + 44, 84), (0, 0, 0, 0))
        td = ImageDraw.Draw(tag)
        td.rectangle((4, 4, tag.width - 4, tag.height - 4), fill="#FFE600", outline="#111111", width=4)
        td.text((tag.width / 2, tag.height / 2 + 2), cfg["tag"], font=tf, fill="#111111", anchor="mm")
        tag = tag.rotate(cfg.get("tag_angle", 3), expand=True, resample=Image.BICUBIC)
        c.paste(tag, (int(cx + cfg.get("tag_dx", -40) - tag.width / 2), y - tag.height + 14), tag)
    qf = ImageFont.truetype(HEAVY, cfg.get("quote_size", 96))
    text_center(d, y, [(f"“{cfg['quote']}”", "white")], qf, cfg.get("quote_stroke", 9), cx)
    bf = ImageFont.truetype(HEAVY, cfg.get("big_size", 136))
    text_center(d, y + cfg.get("quote_size", 96) + 14, cfg["big"], bf, cfg.get("big_stroke", 12), cx)
    hc = cfg.get("hand")
    if hc:
        hf = ImageFont.truetype(HAND, hc.get("size", 64))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        for i, ln in enumerate(hc["lines"]):
            ld.text((hc["x"], hc["y"] + i * hc.get("size", 64) * 0.95), ln, font=hf, fill=hc.get("color", "#3BE37A"),
                    stroke_width=3, stroke_fill="#0B0B0B")
        layer = layer.rotate(hc.get("angle", 0), center=(hc["x"], hc["y"]), resample=Image.BICUBIC)
        c.paste(layer, (0, 0), layer)
    fr = cfg.get("frame")
    if fr:
        d = ImageDraw.Draw(c)
        d.rectangle((0, 0, W - 1, H - 1), outline=fr.get("color", "#2F9E6E"), width=fr.get("width", 12))
    c.save(out, quality=94)
    print("ok", out)


if __name__ == "__main__":
    main()
