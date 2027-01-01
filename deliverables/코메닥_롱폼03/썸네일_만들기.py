"""롱폼03 썸네일. 배경은 생성 사진(thumb/g3.jpg), 글자는 어그로체 M. python3 썸네일_만들기.py → 썸네일_A.jpg, 썸네일_B.jpg"""
import pathlib
from PIL import Image, ImageDraw, ImageFont
D = pathlib.Path(__file__).resolve().parent
BOLD = str(D.parents[1] / "assets/fonts/SBAggroM.woff")
S = 12


def base():
    im = Image.open(D / "thumb/g3.jpg").convert("RGB")
    sh = Image.new("L", im.size, 0); d = ImageDraw.Draw(sh)
    for y in range(455, 720):
        d.line([(0, y), (1280, y)], fill=int(min(235, 235 * (y - 455) / 95) + 20 * min(1, max(0, (y - 560) / 100))))
    return Image.composite(Image.new("RGB", im.size, (0, 0, 0)), im, sh)


def line(d, y, parts, size):
    f = ImageFont.truetype(BOLD, size); pad = round(size * .1)
    ws = [d.textlength(t, font=f) + (2 * pad if c == "box" else 0) for t, c in parts]
    x = (1280 - sum(ws)) / 2
    assert x > 10, ("줄이 넘침", parts, sum(ws))
    for (t, c), w in zip(parts, ws):
        if c == "box":
            bb = d.textbbox((x + pad, y), t, font=f, stroke_width=S)
            d.rectangle((x, bb[1] - 8, x + w, bb[3] + 8), fill="#E8262B")
            d.text((x + pad, y), t, font=f, fill="white", stroke_width=S, stroke_fill="#111")
        else:
            d.text((x, y), t, font=f, fill=c, stroke_width=S, stroke_fill="#111")
        x += w


def make(name, l1, s1, l2, s2):
    im = base(); d = ImageDraw.Draw(im)
    # 오른쪽 확대 동그라미: 손가락 위 쌀알 + 이름표
    k, cx, cy, r = 4, 1045, 268, 186
    def disc(rad, fill):
        m = Image.new("L", (1280 * k, 720 * k), 0)
        ImageDraw.Draw(m).ellipse([(cx - rad) * k, (cy - rad) * k, (cx + rad) * k, (cy + rad) * k], fill=255)
        im.paste(fill, (0, 0), m.resize((1280, 720), Image.LANCZOS))
    rice = Image.new("RGB", (1280, 720)); rice.paste(Image.open(D / "thumb/rice.jpg").resize((2 * r, 2 * r), Image.LANCZOS), (cx - r, cy - r))
    disc(r + 14, Image.new("RGB", im.size, "white")); disc(r + 10, Image.new("RGB", im.size, "#E8262B")); disc(r, rice)
    d.text((cx, 62), "쌀알 두세 알", font=ImageFont.truetype(BOLD, 70), fill="white", stroke_width=S, stroke_fill="#111", anchor="mm")
    line(d, 492, l1, s1); line(d, 594, l2, s2)
    im.save(D / f"썸네일_{name}.jpg", quality=93)


make("A", [("10만 원 ", "#FFE600"), ("콜라겐 크림 한 통에", "white")], 92, [("콜라겐이 ", "white"), ("겨우 이만큼?", "box")], 108)
make("B", [("콜라겐 크림, ", "white"), ("사기 전에", "#FFE600")], 96, [("꼭 ", "white"), ("뒤집어 보세요", "box")], 112)
