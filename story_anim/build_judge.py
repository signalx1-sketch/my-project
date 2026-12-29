"""판정형 쇼츠 (코메닥 4주차~): 내레이션(원장님 목소리 TTS)에 맞춰 판정판이 움직임 + 채널 자막 + 효과음 + 배경음악.

  python story_anim/build_judge.py data/story/<이름>

build.json 의 "mode":
  "bins"    — 두 칸 판정 (예: 돈값 해요 / 못 해요). 항목이 가운데 큰 카드로 뜨고, 판정 말에 해당 칸으로 들어감.
              {"cols": ["돈값 해요", "돈값 못 해요"], "items": [...], "markers": [...], "verdicts": ["X", ..., "O"],
               "verdict_words": [...]}   verdicts O → 왼쪽 칸, X → 오른쪽 칸
  "versus"  — A 대 B 막대 대결. {"sides": [{"name", "pct", "word"}, ...], "win_word": "더", "notes": [{"word", "side", "text"}],
              "foot": "출처 한 줄"}  word 가 나오는 순간 막대가 0→pct 로 차오름, win_word 에 이긴 쪽 표시
  "tier"    — 등급표. {"tiers": ["S", "A", "B", "C"], "items": [["C", "문구"], ...], "markers": [...]}
              markers[i] 가 나오는 순간 items[i] 가 그 등급 줄에 들어감 (보통 C→S 순서로 말함)
공통: "cap_fix": {"비": "B"} 자막에서만 단어 바꿈, "title": [줄1, 줄2], "end_banner", "end_word", "bgm", "out", "sub_y"(기본 1640), "sfx_db"
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "story_anim"))

from build_dialogue import loudness, words_from_alignment  # noqa: E402
from build_rank import FPS, H, NAVY, RED, W, YEL, base, dur, f, stamp  # noqa: E402
from shorts_editor.captions import Part, build_ass  # noqa: E402
from shorts_editor.config import FONTS_DIR, Options  # noqa: E402
from shorts_editor.planner import ShortPlan  # noqa: E402
from shorts_editor.sfx import sfx_path  # noqa: E402

GREEN = (40, 170, 90)
DIM = (70, 80, 115)
CARD = (30, 40, 78)
TIER_COL = {"S": (226, 52, 52), "A": (245, 140, 30), "B": (251, 198, 0), "C": (120, 130, 160)}


def ease(k):
    k = max(0.0, min(1.0, k))
    return 1 - (1 - k) ** 3


def fit_font(text, size, maxw):
    while size > 30 and f(size).getlength(text) > maxw:
        size -= 2
    return f(size)


def banner(d, b, y):
    d.rounded_rectangle([90, y, W - 90, y + 104], radius=28, fill=RED)
    d.text((W / 2, y + 52), b["end_banner"], font=fit_font(b["end_banner"], 54, W - 240), fill=(255, 255, 255), anchor="mm")


# ---------- 두 칸 판정 ----------
def frame_bins(bg, b, t, ev):
    im = bg.copy()
    d = ImageDraw.Draw(im)
    top = 470
    cx = [(90, W / 2 - 15), (W / 2 + 15, W - 90)]
    for c, (x0, x1) in enumerate(cx):
        d.rounded_rectangle([x0, top, x1, top + 104], radius=24, fill=GREEN if c == 0 else RED)
        d.text(((x0 + x1) / 2, top + 52), b["cols"][c], font=fit_font(b["cols"][c], 52, x1 - x0 - 30),
               fill=(255, 255, 255), anchor="mm")
        d.rounded_rectangle([x0, top + 118, x1, top + 118 + 5 * 104], radius=24, outline=(40, 52, 95), width=4)
    slot = [0, 0]
    cur = None
    for i, name in enumerate(b["items"]):
        a_on, a_v = ev["on"][i], ev["v"][i]
        if t < a_on - .03:
            continue
        col = 0 if b["verdicts"][i] == "O" else 1
        if t < a_v - .03:
            cur = (i, t - a_on)
            continue
        x0, x1 = cx[col]
        y = top + 130 + slot[col] * 104
        slot[col] += 1
        k = ease((t - a_v) / .18)
        g = int(12 * (1 - k))
        d.rounded_rectangle([x0 + 12 - g, y - g // 2, x1 - 12 + g, y + 88 + g // 2], radius=20,
                            fill=CARD if t - a_v > .25 else (60, 75, 130))
        d.text(((x0 + x1) / 2, y + 44), name, font=fit_font(name, 44, x1 - x0 - 50), fill=(255, 255, 255), anchor="mm")
    if cur is not None:   # 지금 판정 중인 항목: 가운데 아래 큰 노란 카드
        i, tc = cur
        k = ease(tc / .15)
        y = 1170
        g = int(16 * (1 - k))
        d.rounded_rectangle([110 + g, y + g // 2, W - 110 - g, y + 170 - g // 2], radius=34, fill=YEL)
        d.text((W / 2, y + 85), b["items"][i], font=fit_font(b["items"][i], 76, W - 300), fill=NAVY, anchor="mm")
        d.text((W / 2, y - 18), "?", font=f(60), fill=YEL, anchor="mb")
    if ev["banner"] is not None and t >= ev["banner"] - .05:
        banner(d, b, 1200)
    return im


# ---------- A 대 B ----------
def frame_versus(bg, b, t, ev):
    im = bg.copy()
    d = ImageDraw.Draw(im)
    y0, y1 = 560, 1240          # 막대 영역 (100% = y1-y0)
    bw = 300
    centers = [W / 2 - 230, W / 2 + 230]
    win = ev["win"] is not None and t >= ev["win"] - .03
    best = max(range(len(b["sides"])), key=lambda s: b["sides"][s]["pct"])
    for s, side in enumerate(b["sides"]):
        cx = centers[s]
        d.rounded_rectangle([cx - bw / 2, y0, cx + bw / 2, y1], radius=26, fill=(22, 30, 60), outline=(40, 52, 95), width=4)
        a = ev["side"][s]
        k = ease((t - a) / .7) if t >= a - .03 else 0
        pct = side["pct"] * k
        if k > 0:
            top = min(y1 - 12, y1 - (y1 - y0) * pct / 100)
            col = YEL if (win and s == best) else (GREEN if s == best and win else (120, 150, 230))
            d.rounded_rectangle([cx - bw / 2 + 10, top, cx + bw / 2 - 10, y1 - 10], radius=20, fill=col)
            d.text((cx, top - 16), f"{pct:.1f}%", font=f(78), fill=(255, 255, 255), anchor="mb",
                   stroke_width=4, stroke_fill=(0, 0, 0))
        else:
            d.text((cx, (y0 + y1) / 2), "?", font=f(150), fill=DIM, anchor="mm")
        d.text((cx, y1 + 30), side["name"], font=fit_font(side["name"], 66, bw + 120), fill=(255, 255, 255), anchor="mt")
        if win and s == best:
            kk = ease((t - ev["win"]) / .2)
            g = int(14 * (1 - kk))
            d.rounded_rectangle([cx - 190 + g, y1 + 120 + g // 2, cx + 190 - g, y1 + 200 - g // 2], radius=22, fill=GREEN)
            d.text((cx, y1 + 160), b.get("win_text", "더 좋았음"), font=f(46), fill=(255, 255, 255), anchor="mm")
    if b.get("unit"):
        d.text((W / 2, y0 - 30), b["unit"], font=fit_font(b["unit"], 46, W - 200), fill=(200, 210, 235), anchor="mb")
    for n, note in zip(b.get("notes", []), ev["notes"]):
        if t >= note - .03:
            cx = centers[n["side"]]
            d.rounded_rectangle([cx - 200, y1 + 120, cx + 200, y1 + 200], radius=22, fill=RED)
            d.text((cx, y1 + 160), n["text"], font=fit_font(n["text"], 44, 360), fill=(255, 255, 255), anchor="mm")
    if b.get("foot"):
        d.text((W / 2, 1880), b["foot"], font=f(30), fill=(150, 160, 190), anchor="mb")
    if ev["banner"] is not None and t >= ev["banner"] - .05:
        banner(d, b, y1 + 230)
    return im


# ---------- 등급표 ----------
def frame_tier(bg, b, t, ev):
    im = bg.copy()
    d = ImageDraw.Draw(im)
    top, rh = 470, 220
    rows = {tr: top + i * rh for i, tr in enumerate(b["tiers"])}
    for tr, y in rows.items():
        d.rounded_rectangle([90, y, 250, y + rh - 20], radius=22, fill=TIER_COL.get(tr, YEL))
        d.text((170, y + (rh - 20) / 2), tr, font=f(110), fill=(255, 255, 255), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
        d.rounded_rectangle([266, y, W - 90, y + rh - 20], radius=22, fill=(22, 30, 60))
    lit = [i for i, a in enumerate(ev["on"]) if t >= a - .03]
    cur = lit[-1] if lit and (ev["banner"] is None or t < ev["banner"] - .05) else None
    for i in lit:
        tr, text = b["items"][i]
        y = rows[tr]
        box = [266, y, W - 90, y + rh - 20]
        if i == cur:
            k = ease((t - ev["on"][i]) / .15)
            g = int(12 * (1 - k))
            box = [box[0] - 8 + g, box[1] - 6 + g // 2, box[2] + 8 - g, box[3] + 6 - g // 2]
            d.rounded_rectangle(box, radius=24, fill=YEL)
            col = NAVY
        else:
            d.rounded_rectangle(box, radius=22, fill=CARD)
            col = (255, 255, 255)
        lines = text.split("\n")
        fs = min(fit_font(ln, 58, box[2] - box[0] - 60).size for ln in lines)
        cy = (box[1] + box[3]) / 2 - (len(lines) - 1) * (fs + 12) / 2
        for j, ln in enumerate(lines):
            d.text(((box[0] + box[2]) / 2, cy + j * (fs + 12)), ln, font=f(fs), fill=col, anchor="mm")
    for tr, y in rows.items():
        if not any(b["items"][i][0] == tr for i in lit):
            d.text(((266 + W - 90) / 2, y + (rh - 20) / 2), "?", font=f(80), fill=DIM, anchor="mm")
    if ev["banner"] is not None and t >= ev["banner"] - .05:
        banner(d, b, top + len(b["tiers"]) * rh + 10)
    return im


def make_intro(b, work):
    """첫 1~2초: 물건·피부 접사 사진을 꽉 채우고 큰 노란 글자 (말하는 얼굴 대신)."""
    it = b["intro"]
    im = Image.open(work / it["img"]).convert("RGB")
    k = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)))
    im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    sh = Image.new("L", (W, H), 0)
    ds = ImageDraw.Draw(sh)
    for y in range(H):
        ds.line([(0, y), (W, y)], fill=int(200 * max(0, 1 - abs(y - it.get("y", 700)) / 620)))
    im = Image.composite(Image.new("RGB", (W, H), (8, 10, 24)), im, sh)
    d = ImageDraw.Draw(im)
    y = it.get("y", 700) - len(it["lines"]) * 95
    for i, line in enumerate(it["lines"]):
        f = fit_font(line, 190, 1000)
        w = d.textlength(line, font=f)
        col = YEL if i != it.get("white", -1) else (255, 255, 255)
        d.text((W / 2 - w / 2, y), line, font=f, fill=col, stroke_width=12, stroke_fill=(0, 0, 0))
        y += f.size * 1.12
    return im


def main():
    work = Path(sys.argv[1]).resolve()
    b = json.loads((work / "build.json").read_text(encoding="utf-8"))
    al = json.loads((work / "alignment.json").read_text(encoding="utf-8"))
    words = words_from_alignment(al)
    voice = work / "narration.wav"
    total = dur(voice) + .6

    def first(prefix, after=-1.0):
        return next(w["start"] for w in words if w["start"] > after and w["text"].startswith(prefix))

    mode = b["mode"]
    ev = {"banner": first(b["end_word"]) if b.get("end_word") else None}
    fx = [("pop", .03)]
    if mode in ("bins", "tier"):
        ev["on"] = []
        last = -1.0
        for m in b["markers"]:
            last = first(m, last)
            ev["on"].append(last)
        fx += [("ding", a) for a in ev["on"]]
    if mode == "bins":
        ev["v"] = [first(m, ev["on"][i]) for i, m in enumerate(b["verdict_words"])]
        fx += [("pop", a) for a in ev["v"]]
    if mode == "versus":
        ev["side"] = [first(s["word"]) for s in b["sides"]]
        ev["win"] = first(b["win_word"], max(ev["side"])) if b.get("win_word") else None
        ev["notes"] = [first(n["word"]) for n in b.get("notes", [])]
        fx += [("ding", a) for a in ev["side"]] + ([("pop", ev["win"])] if ev["win"] else []) + [("pop", a) for a in ev["notes"]]
    if ev["banner"] is not None:
        fx.append(("whoosh", ev["banner"] - .2))
    draw = {"bins": frame_bins, "versus": frame_versus, "tier": frame_tier}[mode]
    bg = base(b)
    intro = make_intro(b, work) if b.get("intro") else None
    idur = b.get("intro", {}).get("dur", 1.6)

    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                           "-pix_fmt", "yuv420p", str(work / "panel.mp4")], stdin=subprocess.PIPE)
    for k in range(round(total * FPS)):
        t = k / FPS
        fr = intro if intro is not None and t < idur else draw(bg, b, t, ev)
        ff.stdin.write(fr.tobytes())
    ff.stdin.close()
    ff.wait()

    cf = b.get("cap_fix", {})   # 자막에서만 바꿀 말 (예: "비" → "B")
    cap = [{"text": cf.get(w["text"].strip('"').rstrip(".,!?~"), w["text"].strip('"').rstrip(".,!?~")),
            "start": w["start"], "end": w["end"],
            "brk": w["text"].endswith((".", ",", "?", "!"))} for w in words]
    plan = ShortPlan(start=0, end=total, title="", hook_text=" ")
    ass = build_ass(plan, [Part(0, total)], cap, layout="black", total=total, font="", src_w=1920, src_h=1080,
                    related_text="", style=Options().text_style(), pop_in=False)
    ass = "\n".join(l for l in ass.split("\n") if ",Hook," not in l)
    ass = ass.replace(",1449", f",{b.get('sub_y', 1640)}")
    (work / "subs.ass").write_text(ass, encoding="utf-8")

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
