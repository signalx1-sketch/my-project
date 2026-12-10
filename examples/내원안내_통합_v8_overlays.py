"""내원안내 통합 v8: v7 본편 위에 사례 영상 썸네일과 새 생성 클립을 얹는다 (2026-12-10 사용자 요청).
카드 묶음을 다시 렌더하지 않고(2시간) v7 출력에 시간 구간별로 덮는다. 자막 자리(아래 18%)는 비워 둔다.
쓰기: python3 examples/내원안내_통합_v8_overlays.py v7.mp4 자료폴더 출력.mp4 subs.ass
자료폴더: thumb_10y.jpg, thumb_12y.jpg(유튜브 썸네일), cosmetics_new.mp4(새 화장품 정리 클립)"""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
FONT = str(ROOT / "assets" / "fonts" / "Pretendard-Bold.otf")
W, H, CLEAR = 1920, 1080, 880   # CLEAR 아래는 자막 자리라 투명하게


def card(thumbs: list[Path], label: str, out: Path):
    base = Image.open(thumbs[0]).convert("RGB").resize((W, H))
    bg = ImageEnhance.Brightness(base.filter(ImageFilter.GaussianBlur(28))).enhance(0.45).convert("RGBA")
    if len(thumbs) == 1:
        tw, boxes = 1360, [(280, 110)]
    else:
        tw, boxes = 900, [(40, 230), (980, 230)]
    th = tw * 9 // 16
    d = ImageDraw.Draw(bg)
    for p, (x, y) in zip(thumbs, boxes):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        sh = Image.new("RGBA", (tw + 40, th + 40), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((20, 20, tw + 20, th + 20), 18, fill=(0, 0, 0, 170))
        bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), (x - 20, y - 6))
        m = Image.new("L", (tw, th), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, tw, th), 16, fill=255)
        bg.paste(im, (x, y), m)
    f = ImageFont.truetype(FONT, 44)
    x0, y0 = boxes[0][0], boxes[0][1] - 84
    tw_ = d.textlength(label, font=f)
    d.rounded_rectangle((x0, y0, x0 + tw_ + 56, y0 + 66), 33, fill=(46, 204, 113, 255))
    d.text((x0 + 28, y0 + 8), label, font=f, fill=(255, 255, 255))
    a = bg.getchannel("A").point(lambda v: v)
    alpha = Image.new("L", (W, H), 255)
    ad = ImageDraw.Draw(alpha)
    for yy in range(CLEAR, H):
        ad.line((0, yy, W, yy), fill=max(0, 255 - (yy - CLEAR) * 255 // 40))
    bg.putalpha(alpha)
    bg.save(out)


def main(v7: str, lib: str, out: str, ass: str):
    lib = Path(lib); tmp = Path(out).parent
    card([lib / "thumb_10y.jpg"], "실제 환자 인터뷰 영상", tmp / "ov10.png")
    card([lib / "thumb_12y.jpg"], "실제 환자 인터뷰 영상", tmp / "ov12.png")
    card([lib / "thumb_10y.jpg", lib / "thumb_12y.jpg"], "두 분 인터뷰 영상", tmp / "ov2.png")
    # v7 출력 시각 (자막 SRT 기준)
    ov = [("ov10.png", 901.0, 907.95), ("ov12.png", 911.0, 914.9), ("ov2.png", 927.9, 930.8)]
    cos = (1218.1, 1227.9)   # 화장품 버리는 클립 자리 (placements.json, dissolve로 들어옴)
    inp = ["-i", v7]
    for f, *_ in ov:
        inp += ["-loop", "1", "-i", str(tmp / f)]
    inp += ["-ss", "0", "-i", str(lib / "cosmetics_new.mp4")]
    fc, last = [], "0:v"
    for k, (_, a, b) in enumerate(ov, 1):
        fc.append(f"[{k}:v]format=rgba,fade=t=in:st={a}:d=0.25:alpha=1,fade=t=out:st={b - 0.25}:d=0.25:alpha=1[o{k}]")
        fc.append(f"[{last}][o{k}]overlay=0:0:enable='between(t,{a},{b})':shortest=1[v{k}]")
        last = f"v{k}"
    n = len(ov) + 1
    a, b = cos
    # 새 클립 9.8초: 1080p로 늘리고 앞 0.4초는 앞 화면에서 디졸브
    fc.append(f"[{n}:v]scale=1920:1080:flags=lanczos,unsharp=5:5:0.4,fps=30,trim=0:{b - a},setpts=PTS+{a}/TB,"
              # 자막은 v7에 구워져 있어 클립이 덮으면 가려진다: 같은 자막 파일을 클립에 다시 입힌다
              f"ass={ass}:fontsdir={ROOT / 'assets' / 'fonts'},format=yuva420p,"
              f"fade=t=in:st={a}:d=0.4:alpha=1[c]")
    fc.append(f"[{last}][c]overlay=0:0:enable='between(t,{a},{b})':eof_action=pass[vout]")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc),
                    "-map", "[vout]", "-map", "0:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-c:a", "copy", out], check=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
