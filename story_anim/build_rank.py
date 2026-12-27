"""순위표형 쇼츠: 내레이션(원장님 목소리 TTS)에 맞춰 순위가 하나씩 켜지는 표 + 채널 자막 + 효과음 + 배경음악.

  python story_anim/build_rank.py data/story/<이름>

<dir>/narration.wav, alignment.json  — tts.py 결과
<dir>/build.json — {"title": ["줄1", "줄2"], "items": [["햇빛", "1위"], ...], "markers": ["1위", "2위", ...],
                    "end_banner": "전부 혈관을 넓히는 것", "end_word": "전부", "bgm": "...mp3", "out": "short_01.mp4"}
markers[i]가 대본에 처음 나오는 시각에 items[i]가 켜짐.
"countdown": true → markers는 말하는 순서(5위→1위), 표는 위에서부터 1위. 아래 칸부터 켜짐.
"photo": {"path": "before_after/..jpg", "word": "1위", "dur": 4.5, "y": 1190, "h": 400} → 그 말부터 전·후 사진 카드.
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "story_anim"))

from build_dialogue import FONT, loudness, words_from_alignment  # noqa: E402
from shorts_editor.captions import Part, build_ass  # noqa: E402
from shorts_editor.config import FONTS_DIR, Options  # noqa: E402
from shorts_editor.planner import ShortPlan  # noqa: E402
from shorts_editor.sfx import sfx_path  # noqa: E402

W, H, FPS = 1080, 1920, 30
NAVY, YEL, RED = (12, 18, 40), (251, 198, 0), (226, 52, 52)


def f(size):
    return ImageFont.truetype(FONT, size)


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


def base(b):
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    for y in range(H):      # 위아래 은은한 그라데이션
        c = int(10 * (1 - abs(y - H / 2) / (H / 2)))
        d.line([(0, y), (W, y)], fill=(NAVY[0] + c, NAVY[1] + c, NAVY[2] + c * 2))
    y = 170
    for i, line in enumerate(b["title"]):
        ft = f(104 if i == 0 else 96)
        d.text((W / 2, y), line, font=ft, fill=YEL if i == 0 else (255, 255, 255), anchor="mt",
               stroke_width=5, stroke_fill=(0, 0, 0))
        y += ft.size + 24
    return im


def stamp(d, cx, cy, ok, k, R=34):
    """판정 도장: 빨간 X 또는 초록 O, k(0~1)로 커지며 찍힘."""
    r = int(R * (1.25 - .25 * k))
    col = (40, 170, 90) if ok else RED
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=8)
    if ok:
        return
    a = int(r * .55)
    for s in (1, -1):
        d.line([cx - a, cy - a * s, cx + a, cy + a * s], fill=col, width=9)


def photo_card(b):
    """전·후 합쳐진 사진을 둥근 흰 카드에 넣음 (화면 폭에 맞춤)."""
    ph = b["photo"]
    src = Image.open(ROOT / ph["path"]).convert("RGB")
    if ph.get("crop"):
        w0, h0 = src.size
        l, t, r, bt = ph["crop"]
        src = src.crop((int(l * w0), int(t * h0), int(r * w0), int(bt * h0)))
    cw, ch = W - 120, ph.get("h", 400)
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    m = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, cw, ch], radius=30, fill=255)
    white = Image.new("RGB", (cw, ch), (255, 255, 255))
    pw, phh = cw - 24, ch - 24
    s_ = max(pw / src.width, phh / src.height)
    im = src.resize((int(src.width * s_), int(src.height * s_)))
    im = im.crop(((im.width - pw) // 2, (im.height - phh) // 2, (im.width - pw) // 2 + pw, (im.height - phh) // 2 + phh))
    white.paste(im, (12, 12))
    card.paste(white, (0, 0), m)
    return card


def frame(bg, b, on, cur, t_cur, banner, vk=None, card=None):
    im = bg.copy()
    d = ImageDraw.Draw(im)
    n = len(b["items"])
    top, rh = 470, b.get("row_h", 86)
    fs = int(rh * .58)
    cd = b.get("countdown")
    for i, (name, _) in enumerate(b["items"]):
        y = top + i * rh
        lit = (i >= n - on) if cd else i < on
        is_cur = (cur >= 0 and i == n - 1 - cur) if cd else i == cur
        box = [90, y, W - 90, y + rh - 14]
        if is_cur:
            pop = min(1.0, t_cur / .15)
            g = int(10 * (1 - pop))
            box = [box[0] - 14 + g, box[1] - 6 + g // 2, box[2] + 14 - g, box[3] + 6 - g // 2]
            d.rounded_rectangle(box, radius=22, fill=YEL)
        else:
            d.rounded_rectangle(box, radius=22, fill=(30, 40, 78) if lit else (22, 30, 60))
        cy = (box[1] + box[3]) / 2
        num_col = NAVY if is_cur else (RED if lit else (70, 80, 115))
        d.text((box[0] + 38, cy), f"{i + 1}", font=f(int(fs * 1.04)), fill=num_col, anchor="lm")
        if not b.get("verdicts"):
            d.text((box[0] + (132 if i >= 9 else 112), cy), "위", font=f(34), fill=num_col, anchor="lm")
        elif vk is not None and vk[i] is not None:
            stamp(d, box[2] - rh * .7, cy, b["verdicts"][i] == "O", vk[i], int(rh * .36))
        txt = name if lit else "?"
        col = NAVY if is_cur else ((255, 255, 255) if lit else (70, 80, 115))
        d.text((box[0] + (int(rh * 1.3) if b.get("verdicts") else 190), cy), txt, font=f(fs), fill=col, anchor="lm")
    if banner:
        by = top + n * rh + 10
        d.rounded_rectangle([90, by, W - 90, by + 96], radius=26, fill=RED)
        d.text((W / 2, by + 48), b["end_banner"], font=f(50), fill=(255, 255, 255), anchor="mm")
    if card is not None:
        im.paste(card, (60, b["photo"].get("y", 1190)), card)
    return im


def main():
    work = Path(sys.argv[1]).resolve()
    b = json.loads((work / "build.json").read_text(encoding="utf-8"))
    al = json.loads((work / "alignment.json").read_text(encoding="utf-8"))
    words = words_from_alignment(al)
    voice = work / "narration.wav"
    total = dur(voice) + .6

    def first(prefix):
        return next(w["start"] for w in words if w["text"].startswith(prefix))

    on_at = [first(m) for m in b["markers"]]
    v_at = []
    for i, m in enumerate(b.get("verdict_words", [])):   # 판정 말이 나오는 시각 (해당 항목 뒤 첫 번째)
        v_at.append(next(w["start"] for w in words if w["start"] > on_at[i] and w["text"].startswith(m)))
    banner_at = first(b["end_word"]) if b.get("end_word") else None
    bg = base(b)
    card = photo_card(b) if b.get("photo") else None
    ph_at = first(b["photo"]["word"]) if card is not None else None
    ph_end = ph_at + b["photo"].get("dur", 4.5) if card is not None else None
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                           "-pix_fmt", "yuv420p", str(work / "panel.mp4")], stdin=subprocess.PIPE)
    cache = {}
    for k in range(round(total * FPS)):
        t = k / FPS
        on = sum(1 for a in on_at if a - .05 <= t)
        banner = banner_at is not None and t >= banner_at - .05
        cur = on - 1 if on and not banner else -1
        tc = t - on_at[cur] if cur >= 0 else 1
        vk = tuple(None if t < a - .03 else round(min(1.0, (t - a) / .15), 2) for a in v_at) if v_at else None
        show = card is not None and ph_at - .03 <= t < ph_end
        key = (on, cur, banner, round(min(tc, .2), 2), vk, show)
        if key not in cache:
            cache[key] = frame(bg, b, on, cur, tc, banner, vk, card if show else None).tobytes()
        ff.stdin.write(cache[key])
    ff.stdin.close()
    ff.wait()

    cap = [{"text": w["text"].strip('"').rstrip(".,!?~"), "start": w["start"], "end": w["end"],
            "brk": w["text"].endswith((".", ",", "?", "!"))} for w in words]
    plan = ShortPlan(start=0, end=total, title="", hook_text=" ")
    ass = build_ass(plan, [Part(0, total)], cap, layout="black", total=total, font="", src_w=1920, src_h=1080,
                    related_text="", style=Options().text_style(), pop_in=False)
    ass = "\n".join(l for l in ass.split("\n") if ",Hook," not in l)
    ass = ass.replace(",1449", f",{b.get('sub_y', 1640)}")
    (work / "subs.ass").write_text(ass, encoding="utf-8")

    fx = [("pop", .03)] + [("ding", a) for a in on_at] + [("pop", a) for a in v_at] + ([("whoosh", banner_at - .2)] if banner_at else []) + ([("ding", ph_at)] if ph_at else [])
    ins, mix = [], []
    for i, (name, t0) in enumerate(fx):
        ins += ["-i", sfx_path(name)]
        ms = int(max(0, t0) * 1000)
        mix.append(f"[{i + 3}:a]volume={b.get('sfx_db', -16)}dB,adelay={ms}|{ms}[f{i}]")
    g = -14.0 - loudness(voice)
    fc = [f"[0:v]subtitles={work / 'subs.ass'}:fontsdir={FONTS_DIR}[vout]",
          f"[1:a]aresample=48000,volume={g:.2f}dB[voice]",
          f"[2:a]atrim=0:{total:.2f},loudnorm=I=-34:TP=-9,aresample=48000,afade=t=in:d=0.6,"
          f"afade=t=out:st={total - 2:.2f}:d=2[bgm]", *mix,
          "[voice][bgm]" + "".join(f"[f{i}]" for i in range(len(fx))) +
          f"amix=inputs={len(fx) + 2}:normalize=0:duration=first,alimiter=limit=0.89:level=0[aout]"]
    out = work / b["out"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(work / "panel.mp4"), "-i", str(voice),
                    "-stream_loop", "-1", "-i", str(ROOT / "data/story/bgm_lib" / b["bgm"]), *ins,
                    "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.2f}",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
    print(out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
