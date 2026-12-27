"""인스타 세로판 전용 카드 (2026-12-11, 인사이트 분석의 방안 1·2·4).

모두 1080x1920 RGBA 한 장으로 만들어 비포앤애프터 사진과 같은 자리(자막·상단 문구 아래 층)에 겹친다.
- cover: 첫 1초 증상 접사를 화면 가득 (첫 3초 이탈 줄이기)
- save: 끝 2~3초 저장용 정리 카드 (저장 신호)
- comment: 중간에 댓글 유도 말풍선 (댓글 신호)
- point: 중간에 원장님 말을 세로용으로 다시 그린 요점 카드 (번호 목록, 2026-12-14)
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


def fill_ba(photo: Path, box: list[float] | None = None, gap: float = 0.0, top: int = 0,
            focus_y: float = 0.5) -> Image.Image:
    """좌우로 붙은 전·후 사진을 위(전)·아래(후) 두 칸에 꽉 채운 1080x1920 (top 위는 검정).
    gap: 가운데 화살표를 지우려고 잘라 낼 폭(전체 폭 비율). 세로로 쌓인 사진은 위아래 반으로 나눔."""
    im = Image.open(photo).convert("RGB")
    if box:
        x0, y0, x1, y1 = box
        im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    if im.width > im.height * 1.1:
        h = int(im.width * (1 - gap) / 2)
        halves = [im.crop((0, 0, h, im.height)), im.crop((im.width - h, 0, im.width, im.height))]
    else:
        halves = [im.crop((0, 0, im.width, im.height // 2)), im.crop((0, im.height // 2, im.width, im.height))]
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sep = 8
    ch = (H - top - sep) // 2
    for i, hv in enumerate(halves):
        s = max(W / hv.width, ch / hv.height)
        hv = hv.resize((round(hv.width * s), round(hv.height * s)), Image.LANCZOS)
        l, t = (hv.width - W) // 2, round((hv.height - ch) * focus_y)
        canvas.paste(hv.crop((l, t, l + W, t + ch)), (0, top + i * (ch + sep)))
    return canvas


def shade_top(img: Image.Image, until: int, strength: float, color=(0, 0, 0)) -> None:
    g = Image.new("L", (1, H))
    for y in range(H):
        g.putpixel((0, y), int(255 * strength * max(0.0, min(1.0, (until - y) / (until * 0.45)))))
    layer = Image.new("RGBA", (W, H), (*color, 255))
    layer.putalpha(g.resize((W, H)))
    img.alpha_composite(layer)


def make_cover_ba(photo: Path, out: Path, box: list[float] | None = None, gap: float = 0.0,
                  focus_y: float = 0.5, **_) -> Path:
    """유튜브판 표지: 전·후를 화면 가득 위아래로 (2026-12-11 사용자: 검은 부분 안 보이게 최대한 채우고
    '실제 치료 전·후' 글씨는 빼기). 위쪽은 상단 문구가 읽히게 어둡게."""
    img = fill_ba(photo, box, gap, 0, focus_y)
    shade_top(img, 620, 0.75)
    img.save(out)
    return out


def _check(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    d.rounded_rectangle([x, y, x + s, y + s], radius=10, fill=YELLOW)
    d.line([(x + s * .22, y + s * .52), (x + s * .43, y + s * .72), (x + s * .80, y + s * .30)],
           fill=NAVY, width=max(5, s // 8), joint="curve")


def _bookmark(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, fill) -> None:
    d.polygon([(x, y), (x + w, y), (x + w, y + h), (x + w / 2, y + h * .74), (x, y + h)], fill=fill)


def make_save_card(title: str, items: list[str], out: Path, footer: str = "저장해 두고 꺼내 보세요", top: int = MID_TOP) -> Path:
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # 카드 뒤 영상은 어둡게 눌러 카드만 보이게
    dim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(dim).rectangle([0, top - 40, W, MID_BOTTOM + 30], fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, dim.filter(ImageFilter.GaussianBlur(30)))
    x0, x1 = 70, W - 70
    y0, y1 = top + 20, MID_BOTTOM - 20  # top: 상단 문구 아래 배지가 있으면 내림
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


def make_point_card(title: str, items: list[str], out: Path, numbered: bool = True,
                    y0: int = 490, item_h: int = 125) -> Path:
    """중간 요점 카드: 남색 카드에 노란 제목 + 번호(또는 체크) 항목. 뒤 영상은 살짝만 누름."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, x1 = 70, W - 70
    y1 = y0 + 190 + item_h * len(items)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([x0 + 8, y0 + 14, x1 + 8, y1 + 14], radius=44, fill=(0, 0, 0, 170))
    im = Image.alpha_composite(im, shadow.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0, y0, x1, y1], radius=44, fill=NAVY + (245,), outline=YELLOW, width=5)
    tf = _fit_font(title, 70, x1 - x0 - 100)
    d.text((W / 2, y0 + 88), title, font=tf, fill=YELLOW, anchor="mm")
    d.line([(x0 + 50, y0 + 160), (x1 - 50, y0 + 160)], fill=(255, 255, 255, 60), width=3)
    for i, it in enumerate(items):
        cy = y0 + 190 + item_h * (i + .5)
        if numbered:
            d.ellipse([x0 + 50, cy - 38, x0 + 126, cy + 38], fill=YELLOW)
            d.text((x0 + 88, cy + 2), str(i + 1), font=_font(52), fill=NAVY, anchor="mm")
        else:
            _check(d, x0 + 54, int(cy - 34), 68)
        f = _fit_font(it, 60, x1 - x0 - 210)
        d.text((x0 + 156, cy), it, font=f, fill=(255, 255, 255), anchor="lm")
    im.save(out)
    return out
