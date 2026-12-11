"""인스타 세로판 전용 카드 (2026-12-11, 인사이트 분석의 방안 1·2·4).

모두 1080x1920 RGBA 한 장으로 만들어 비포앤애프터 사진과 같은 자리(자막·상단 문구 아래 층)에 겹친다.
- cover: 첫 1초 증상 접사를 화면 가득 (첫 3초 이탈 줄이기)
- save: 끝 2~3초 저장용 정리 카드 (저장 신호)
- comment: 중간에 댓글 유도 말풍선 (댓글 신호)
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .styles import font_path

W, H = 1080, 1920
YELLOW = (251, 198, 0)
NAVY = (14, 20, 40)
# 상단 문구(중심 y=386, 두 줄)와 자막(중심 y=1449) 사이 빈 곳
MID_TOP, MID_BOTTOM = 560, 1370


def _font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(font_path("GmarketSansBold")), size)


def _fit_font(text: str, size: int, max_w: int) -> ImageFont.FreeTypeFont:
    while size > 30:
        f = _font(size)
        if f.getlength(text) <= max_w:
            return f
        size -= 2
    return _font(size)


def make_cover(photo: Path, out: Path, box: list[float] | None = None, center_y: int = 965) -> Path:
    """photo에서 box(비율 x0,y0,x1,y1)를 잘라 화면 폭에 맞춰 가운데, 뒤는 같은 사진을 흐리게 가득."""
    im = Image.open(photo).convert("RGB")
    if box:
        x0, y0, x1, y1 = box
        im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    s = max(W / im.width, H / im.height)
    bg = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    l, t = (bg.width - W) // 2, (bg.height - H) // 2
    bg = bg.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(28))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (0, 0, 0)), 0.45).convert("RGBA")
    fh = round(im.height * W / im.width)
    fg = im.resize((W, fh), Image.LANCZOS).convert("RGBA")
    bg.alpha_composite(fg, (0, max(0, center_y - fh // 2)))
    shade = Image.new("L", (1, H))
    for y in range(H):
        shade.putpixel((0, y), int(255 * 0.5 * max(0.0, 1 - y / 760)))
    black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    black.putalpha(shade.resize((W, H)))
    Image.alpha_composite(bg, black).save(out)
    return out


def make_cover_ba(photo: Path, out: Path, box: list[float] | None = None,
                  top: int = 500, bottom: int = 1400, label: str = "실제 치료 전·후",
                  gap: float = 0.0) -> Path:
    """gap: 좌우로 붙은 사진 가운데 화살표를 지우려고 잘라 낼 폭(전체 폭 비율)."""
    """유튜브판 표지: 전·후가 함께 든 사진을 상단 문구와 자막 사이에 크게, 바탕은 검정 (예전 원장님 쇼츠 표지 형식)."""
    im = Image.open(photo).convert("RGB")
    if box:
        x0, y0, x1, y1 = box
        im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    if im.width > im.height * 1.1:  # 좌우로 붙은 전·후는 반씩 잘라 위(전)·아래(후)로 쌓아 크게
        h = int(im.width * (1 - gap) / 2)
        a, b = im.crop((0, 0, h, im.height)), im.crop((im.width - h, 0, im.width, im.height))
        st = Image.new("RGB", (h, im.height * 2 + 8), (0, 0, 0))
        st.paste(a, (0, 0)); st.paste(b, (0, im.height + 8))
        im = st
    s = min((W - 20) / im.width, (bottom - top - 60) / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    bg = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    y = top + 60 + (bottom - top - 60 - im.height) // 2
    bg.paste(im, ((W - im.width) // 2, y))
    d = ImageDraw.Draw(bg)
    f = _font(44)
    lw = f.getlength(label) + 48
    d.rounded_rectangle([(W - lw) / 2, y - 66, (W + lw) / 2, y - 12], radius=27, fill=YELLOW)
    d.text((W / 2, y - 39), label, font=f, fill=NAVY, anchor="mm")
    bg.save(out)
    return out


def _check(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    d.rounded_rectangle([x, y, x + s, y + s], radius=10, fill=YELLOW)
    d.line([(x + s * .22, y + s * .52), (x + s * .43, y + s * .72), (x + s * .80, y + s * .30)],
           fill=NAVY, width=max(5, s // 8), joint="curve")


def _bookmark(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, fill) -> None:
    d.polygon([(x, y), (x + w, y), (x + w, y + h), (x + w / 2, y + h * .74), (x, y + h)], fill=fill)


def make_save_card(title: str, items: list[str], out: Path, footer: str = "저장해 두고 꺼내 보세요") -> Path:
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # 카드 뒤 영상은 어둡게 눌러 카드만 보이게
    dim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(dim).rectangle([0, MID_TOP - 40, W, MID_BOTTOM + 30], fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, dim.filter(ImageFilter.GaussianBlur(30)))
    x0, x1 = 70, W - 70
    y0, y1 = MID_TOP + 20, MID_BOTTOM - 20
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([x0 + 8, y0 + 14, x1 + 8, y1 + 14], radius=44, fill=(0, 0, 0, 160))
    im = Image.alpha_composite(im, shadow.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0, y0, x1, y1], radius=44, fill=NAVY + (250,), outline=YELLOW, width=5)
    # 머리: 책갈피 + 제목
    _bookmark(d, x0 + 56, y0 + 56, 44, 62, YELLOW)
    tf = _fit_font(title, 68, x1 - x0 - 190)
    d.text((x0 + 128, y0 + 87), title, font=tf, fill=(255, 255, 255), anchor="lm")
    d.line([(x0 + 50, y0 + 158), (x1 - 50, y0 + 158)], fill=(255, 255, 255, 60), width=3)
    # 항목
    n = len(items)
    top, bottom = y0 + 200, y1 - 130
    step = (bottom - top) / max(1, n)
    for i, it in enumerate(items):
        cy = top + step * (i + .5)
        _check(d, x0 + 56, int(cy - 34), 68)
        f = _fit_font(it, 60, x1 - x0 - 200)
        d.text((x0 + 150, cy), it, font=f, fill=(255, 255, 255), anchor="lm")
    # 아래: 저장 유도
    ff = _fit_font(footer, 48, x1 - x0 - 120)
    fw = ff.getlength(footer) + 60
    fx = (W - fw) / 2
    d.rounded_rectangle([fx - 18, y1 - 102, fx + fw + 18, y1 - 34], radius=34, fill=YELLOW)
    _bookmark(d, fx + 6, y1 - 88, 26, 38, NAVY)
    d.text((fx + 50, y1 - 68), footer, font=ff, fill=NAVY, anchor="lm")
    im.save(out)
    return out


def make_comment(text: str, out: Path, sub: str = "댓글로 알려 주세요", y_bottom: int = 1370) -> Path:
    """자막 바로 위 말풍선 (흰 바탕 + 아래쪽 꼬리)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tf = _fit_font(text, 62, 860)
    sf = _font(46)
    bw = int(max(tf.getlength(text), sf.getlength(sub) + 70)) + 90
    bh = 170
    x0, y1 = (W - bw) // 2, y_bottom - 26
    y0 = y1 - bh
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([x0 + 6, y0 + 10, x0 + bw + 6, y1 + 10], radius=40, fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, shadow.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0, y0, x0 + bw, y1], radius=40, fill=(255, 255, 255, 255))
    tx = x0 + bw * .30
    d.polygon([(tx - 22, y1 - 2), (tx + 22, y1 - 2), (tx - 30, y1 + 30)], fill=(255, 255, 255, 255))
    d.text((W / 2, y0 + 58), text, font=tf, fill=(20, 20, 20), anchor="mm")
    # 아래 줄: 말풍선 아이콘 + 안내
    sw = sf.getlength(sub)
    sx = W / 2 - (sw + 60) / 2
    d.rounded_rectangle([sx, y0 + 104, sx + 44, y0 + 140], radius=10, fill=(230, 160, 0))
    d.polygon([(sx + 10, y0 + 138), (sx + 24, y0 + 138), (sx + 6, y0 + 152)], fill=(230, 160, 0))
    d.text((sx + 60, y0 + 123), sub, font=sf, fill=(230, 160, 0), anchor="lm")
    im.save(out)
    return out
