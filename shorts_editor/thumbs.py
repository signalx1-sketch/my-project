"""유튜브 쇼츠 썸네일 커버 이미지 (1080x1920 JPEG) — 2026-12-11 사용자: "썸네일 커버는 CTR이 생명".

업로더가 mp4 첫 화면 대신 별도 커버 이미지를 쓰게 되어(캡션 시트 Q열 '커버 파일'), 이 세션에서 만든다.
피드·채널 목록에서 작게 보여도 읽히게: 위에 작은 흰 글씨(누구 얘기인지) + 아래 큰 노란 두 줄(궁금증·숫자),
배경은 스토리 편이면 애니메이션 표지 그림, 롱폼 컷이면 실제 치료 전·후 사진을 위아래로 크게.

    python -m shorts_editor.thumbs data/thumbs/spec.json [--only 10 19]
spec: [{"no": "10", "kicker": "...", "lines": ["...", "..."], "bg": "그림.png"} |
       {"no": "19", ..., "ba": {"photo": "...", "box": [..], "gap": .14}}]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

from .igcards import NAVY, YELLOW, H, W, _fit_font, _font, fill_ba, shade_top

RED = (229, 57, 53)


def stack_ba(photo: Path, box: list[float] | None = None, gap: float = 0.0) -> tuple[Image.Image, int]:
    """좌우로 붙은 전·후 사진을 위(전)·아래(후)로 쌓음. (이미지, 아래 칸 시작 y) — 세로 사진이면 그대로."""
    im = Image.open(photo).convert("RGB")
    if box:
        x0, y0, x1, y1 = box
        im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    if im.width <= im.height * 1.1:
        return im, im.height // 2
    h = int(im.width * (1 - gap) / 2)
    st = Image.new("RGB", (h, im.height * 2 + 10), (0, 0, 0))
    st.paste(im.crop((0, 0, h, im.height)), (0, 0))
    st.paste(im.crop((im.width - h, 0, im.width, im.height)), (0, im.height + 10))
    return st, im.height + 10


def _shade(img: Image.Image, until: int, strength: float) -> None:
    g = Image.new("L", (1, H))
    for y in range(H):
        g.putpixel((0, y), int(255 * strength * max(0.0, min(1.0, (until - y) / (until * 0.45)))))
    layer = Image.new("RGBA", (W, H), (11, 16, 36, 255))
    layer.putalpha(g.resize((W, H)))
    img.alpha_composite(layer)


def _tag(d: ImageDraw.ImageDraw, x: int, y: int, text: str, fill, color, size: int = 46) -> None:
    f = _font(size)
    w = f.getlength(text) + 40
    d.rounded_rectangle([x, y, x + w, y + size + 26], radius=14, fill=fill)
    d.text((x + 20, y + (size + 26) / 2), text, font=f, fill=color, anchor="lm")


def _band(img: Image.Image, cy: int, half: int = 330) -> None:
    band = Image.new("L", (1, H))
    for y in range(H):
        band.putpixel((0, y), int(255 * 0.9 * max(0.0, min(1.0, (half - abs(y - cy)) / 110))))
    layer = Image.new("RGBA", (W, H), (11, 16, 36, 255))
    layer.putalpha(band.resize((W, H)))
    img.alpha_composite(layer)


def make_thumb(out: Path, kicker: str, lines: list[str], bg: Path | None = None, ba: dict | None = None,
               text_cy: int | None = None, style: str = "plain", shade: str = "top", big: int | None = None) -> Path:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    if ba:   # 롱폼 컷: 실제 치료 전·후를 화면 가득 (글씨 표시 없음 — 2026-12-11 사용자), 위쪽만 어둡게
        img = fill_ba(Path(ba["photo"]), ba.get("box"), ba.get("gap", 0.0), 0, ba.get("focus_y", 0.5))
        # 문구는 전·후 경계(가운데)에 두고 그 띠만 어둡게 → 위(전)·아래(후) 사진이 둘 다 보이게
        cy = text_cy or 960
        _band(img, cy)
    else:    # 스토리 편: 애니메이션 표지 그림 가득 + 위쪽 어둡게
        b = Image.open(bg).convert("RGB").resize((W, H))
        img.paste(b, (0, 0))
        cy = text_cy or 430
        if shade == "band":   # 실사 배경(인스타 커버): 증상이 보이게 문구 띠만 어둡게
            _band(img, cy)
        else:
            _shade(img, 1050, 0.93)
    d = ImageDraw.Draw(img)
    # 문구 모양은 편마다 돌려 씀 (2026-12-11 사용자: "썸네일은 다양하게 시도") — 편별 CTR로 비교
    #  plain: 노란 글씨 + 검은 테두리 / box: 노란 상자 위 검은 글씨 / num: 숫자 든 줄을 아주 크게
    if style == "num":
        # 20번 커버(조건 빨간 띠 → 아주 큰 노란 한 줄 → 흰 행동 줄)가 잘 됨 — 숫자가 없으면 spec의 big으로 키울 줄 지정
        if big is None:
            big = next((i for i, l in enumerate(lines) if any(c.isdigit() for c in l)), 0)
        sizes = [min(300, _fit_font(l, 300, 1010).size) if i == big else min(130, _fit_font(l, 130, 1000).size)
                 for i, l in enumerate(lines)]
    else:
        sz = min(175 if style == "plain" else 150, *(_fit_font(l, 175, 1000 if style == "plain" else 940).size
                                                    for l in lines))
        sizes = [sz] * len(lines)
    lhs = [int(z * (1.3 if style == "box" else 1.15)) for z in sizes]
    kf = _fit_font(kicker, 78, 960)
    kh = kf.size + 34
    total = kh + 26 + sum(lhs)
    y0 = cy - total // 2
    kw = kf.getlength(kicker) + 56
    kfill, kcol = (RED, (255, 255, 255)) if style != "box" else ((0, 0, 0), YELLOW)
    d.rounded_rectangle([(W - kw) / 2, y0, (W + kw) / 2, y0 + kh], radius=kh // 2, fill=kfill)
    d.text((W / 2, y0 + kh / 2), kicker, font=kf, fill=kcol, anchor="mm")
    y = y0 + kh + 26
    for l, z, lh in zip(lines, sizes, lhs):
        f = _font(z)
        if style == "box":
            w = f.getlength(l) + 50
            d.rectangle([(W - w) / 2, y + 6, (W + w) / 2, y + lh - 6], fill=YELLOW)
            d.text((W / 2, y + lh / 2), l, font=f, fill=(0, 0, 0), anchor="mm")
        else:
            col = (255, 255, 255) if style == "num" and z < 200 and z != max(sizes) else YELLOW
            d.text((W / 2, y + lh / 2), l, font=f, fill=col, anchor="mm", stroke_width=max(6, z // 20),
                   stroke_fill=(0, 0, 0))
        y += lh
    img.convert("RGB").save(out, quality=92)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--suffix", default="커버", help="인스타 커버는 인스타커버 (spec에 text_cy를 세로 240~1680 안으로)")
    a = ap.parse_args()
    spec_path = Path(a.spec)
    for s in json.loads(spec_path.read_text(encoding="utf-8")):
        if a.only and s["no"] not in a.only:
            continue
        out = spec_path.parent / f"{s['no']}_{s['name']}_{a.suffix}.jpg"
        make_thumb(out, s["kicker"], s["lines"], bg=s.get("bg") and Path(s["bg"]), ba=s.get("ba"),
                   text_cy=s.get("text_cy"), style=s.get("style", "plain"), shade=s.get("shade", "top"), big=s.get("big"))
        print(out)


if __name__ == "__main__":
    main()
