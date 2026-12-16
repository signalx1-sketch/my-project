"""의인화 대화형 파일럿 (레퍼런스: 애니툰스 「요즘 치질 수술 클라스, 항문에 호치키스를?」 41초·6만).

  python story_anim/build_dialogue.py data/story/<이름>

레퍼런스 형식: 영상 내내 위에 고정된 흰 제목 상자(노란 형광펜·분홍 강조), 캐릭터마다 다른 목소리로 주고받는 대사,
행동마다 효과음, 끝에 의사 장면(원장님 목소리), 한 줄 펀치로 마무리.

<dir>/dialogue.json  — dialogue_tts.py 입력 (역·대사, DOCTOR 줄은 원장님)
<dir>/build.json     — 제목·장면 그림·흔들림·효과음·사진·배경음악·결과 파일 이름
<dir>/takes/take<N>_part<K>.mp3/.json — dialogue_tts.py 결과
"""
import json
import random
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shorts_editor.captions import Part, build_ass  # noqa: E402
from shorts_editor.config import FONTS_DIR, Options  # noqa: E402
from shorts_editor.planner import ShortPlan  # noqa: E402
from shorts_editor.sfx import RECIPES, sfx_path  # noqa: E402

W, H, FPS = 1080, 1920, 30
FONT = str(FONTS_DIR / "GmarketSansBold.otf")

# 만화 효과음 (ffmpeg 합성 — 외부 음원 안 씀)
RECIPES.update({
    "bang": ("anoisesrc=d=0.25:c=brown:a=1,lowpass=f=900,afade=t=in:d=0.004,afade=t=out:st=0.02:d=0.23:curve=exp,"
             "volume=2.2"),
    "zap": ("aevalsrc='0.6*sin(2*PI*(1800*t-2600*t*t))':d=0.35,afade=t=out:st=0.05:d=0.3"),
    "alarm": ("aevalsrc='0.35*sin(2*PI*(if(lt(mod(t,0.3),0.15),960,720))*t)':d=0.9,afade=t=out:st=0.7:d=0.2"),
    "boing": ("aevalsrc='0.5*sin(2*PI*(300+180*sin(2*PI*9*t))*t)':d=0.4,afade=t=out:st=0.1:d=0.3"),
    "splash": ("anoisesrc=d=0.4:c=white:a=0.6,highpass=f=1500,afade=t=in:d=0.01,afade=t=out:st=0.05:d=0.35:curve=exp"),
})


def run(*cmd):
    subprocess.run([str(c) for c in cmd], check=True)


def dur(path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(path)], capture_output=True, text=True).stdout)


def loudness(path) -> float:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(err.rsplit("I:", 1)[1].split("LUFS")[0])


def words_from_alignment(al, c0=0, c1=None, t_off=0.0):
    """글자별 시각 → 단어 목록. [sighs] 같은 v3 태그는 뺌."""
    ch, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    c1 = len(ch) if c1 is None else c1
    words, cur, tag = [], None, False
    for i in range(c0, c1):
        c = ch[i]
        if c == "[":
            tag = True
        if tag:
            if c == "]":
                tag = False
            if cur:
                words.append(cur)
                cur = None
            continue
        if c.isspace():
            if cur:
                words.append(cur)
                cur = None
            continue
        if cur is None:
            cur = {"text": "", "start": st[i] + t_off}
        cur["text"] += c
        cur["end"] = en[i] + t_off
    if cur:
        words.append(cur)
    return words


def assemble(work: Path, d: dict, b: dict):
    """대화 조각 + 원장님 줄을 이어 붙여 voice.wav, 줄별 시각·단어."""
    take = b.get("take", 0)
    gap = b.get("part_gap", .3)
    td = work / "takes"
    lines, words, pieces, t = [], [], [], 0.0
    part, cur_dlg = 0, None
    li = 0
    roles = [r for r, _ in d["lines"]]
    k = 0
    while k < len(roles):
        if roles[k] == "DOCTOR":
            text = d["lines"][k][1]
            if text.startswith("src:"):
                a, z = map(float, text[4:].split("-"))
                clip = work / "doctor_src.wav"
                run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a:.3f}", "-to", f"{z:.3f}", "-i",
                    ROOT / "data" / b["doctor_src"], "-vn", "-ac", "2", "-ar", "48000", clip)
                an = json.loads((ROOT / "data" / b["doctor_analysis"]).read_text(encoding="utf-8"))
                ws = [{"text": w["text"], "start": w["start"] - a + t, "end": w["end"] - a + t}
                      for s in an["transcript"] for w in s["words"] if a - .05 <= w["start"] < z]
                fixes = b.get("doctor_fixes", {})
                for w in ws:
                    w["text"] = fixes.get(w["text"], w["text"])
            else:
                clip = td / f"take0_part{part}.mp3"
                al = json.loads(clip.with_suffix(".json").read_text(encoding="utf-8"))
                ws = words_from_alignment(al, t_off=t)
            dd = dur(clip)
            pieces.append((clip, t, 0.0))
            lines.append({"role": "DOCTOR", "start": t, "end": t + dd})
            for w in ws:
                w["line"] = li
            words += ws
            li += 1
            t += dd + gap
            part += 1
            k += 1
            continue
        mp3 = td / f"take{take}_part{part}.mp3"
        meta = json.loads(mp3.with_suffix(".json").read_text(encoding="utf-8"))
        al = meta["alignment"]
        # trim_lead_parts: 첫 단어 앞 숨소리·한숨([sighs])이 잡음처럼 들리는 조각은 첫 단어 직전부터 씀
        ss = 0.0
        if part in b.get("trim_lead_parts", []):
            w0 = words_from_alignment(al, 0, None, 0)
            ss = max(0.0, w0[0]["start"] - .08) if w0 else 0.0
        for seg in meta["voice_segments"]:
            role = meta["roles"][seg["dialogue_input_index"]]
            ws = words_from_alignment(al, seg["character_start_index"], seg["character_end_index"], t - ss)
            s0 = ws[0]["start"] if ws else seg["start_time_seconds"] + t
            lines.append({"role": role, "start": s0, "end": ws[-1]["end"] if ws else seg["end_time_seconds"] + t})
            for w in ws:
                w["line"] = li
            words += ws
            li += 1
        n = len(meta["roles"])
        dd = dur(mp3) - ss
        pieces.append((mp3, t, ss))
        t += dd + gap
        part += 1
        k += n
    total = t - gap + b.get("tail", .7)
    # 조각마다 -14 LUFS로 맞춰 섞음 (원장님 실제 녹음과 생성 음성의 음량 차이 보정)
    ins, fc = [], []
    for n, (p, t0, ss) in enumerate(pieces):
        g = -14.0 - loudness(p)
        ins += ["-i", p]
        ms = int(t0 * 1000)
        d_ = dur(p) - ss
        # 조각 가장자리 딸깍·숨소리 꼬리를 막는 짧은 페이드
        fc.append(f"[{n}:a]atrim=start={ss:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
                  f"afade=t=in:d=0.03,afade=t=out:st={max(0, d_ - .05):.3f}:d=0.05,"
                  f"volume={g:.2f}dB,adelay={ms}|{ms}[p{n}]")
    fc.append("".join(f"[p{n}]" for n in range(len(pieces))) +
              f"amix=inputs={len(pieces)}:normalize=0:duration=longest,apad=whole_dur={total:.3f}[out]")
    voice = work / "voice.wav"
    run("ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(fc), "-map", "[out]",
        "-t", f"{total:.3f}", voice)
    return voice, lines, words, total


# ---------- 그림 ----------

def fit(im, w, h):
    from PIL import ImageOps
    return ImageOps.fit(im.convert("RGB"), (w, h))


def title_box(b):
    """레퍼런스처럼 위에 고정된 흰 제목 상자: 채널 배지 + 두 줄(1줄 핵심어 노란 형광펜, 2줄 핵심어 분홍)."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 40, 96, W - 40, 470
    dr.rounded_rectangle((x0 + 8, y0 + 10, x1 + 8, y1 + 10), 34, fill=(0, 0, 0, 90))
    dr.rounded_rectangle((x0, y0, x1, y1), 34, fill=(255, 255, 255, 255), outline=(20, 20, 20, 255), width=7)
    bf = ImageFont.truetype(FONT, 34)
    badge = b.get("badge", "더마허브 TV")
    bw = dr.textlength(badge, font=bf) + 44
    dr.rounded_rectangle((x0 + 30, y0 + 26, x0 + 30 + bw, y0 + 80), 27, fill=(20, 20, 20, 255))
    dr.text((x0 + 30 + bw / 2, y0 + 54), badge, font=bf, fill=(255, 255, 255), anchor="mm")
    size = b.get("title_size", 96)
    for row, segs in enumerate(b["title"]):
        f = ImageFont.truetype(FONT, size)
        while sum(dr.textlength(s, font=f) for s, _ in segs) > x1 - x0 - 70:
            size -= 2
            f = ImageFont.truetype(FONT, size)
        tw = sum(dr.textlength(s, font=f) for s, _ in segs)
        x = W / 2 - tw / 2
        y = y0 + 150 + row * (size + 34)
        for s, mark in segs:
            sw = dr.textlength(s, font=f)
            if mark == "y":
                dr.rectangle((x - 6, y + size * .18, x + sw + 6, y + size * .62), fill=(255, 214, 0, 255))
            col = (236, 0, 122) if mark == "p" else (20, 20, 20)
            dr.text((x, y), s, font=f, fill=col, anchor="lm")
            x += sw
    return im


def name_tag(text, color):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(FONT, 46)
    dr0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    w = int(dr0.textlength(text, font=f)) + 60
    im = Image.new("RGBA", (w + 12, 88), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((6, 10, w + 6, 84), 37, fill=(0, 0, 0, 110))
    dr.rounded_rectangle((0, 0, w, 76), 37, fill=tuple(color) + (255,), outline=(20, 20, 20, 255), width=5)
    dr.text((w / 2, 39), text, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=3, stroke_fill=(20, 20, 20))
    return im


def shifted(im, dy):
    """제목 상자에 가리는 그림은 아래로 내림 — 위 빈칸은 그림 맨 윗줄 색으로 채움 (위쪽은 단색 배경으로 그렸음)."""
    if not dy:
        return im
    from PIL import Image
    out = Image.new("RGB", im.size)
    out.paste(im.crop((0, 0, W, 8)).resize((W, dy)), (0, 0))
    out.paste(im, (0, dy))
    return out


def doctor_frame(work, b):
    """의사 장면: 가로 그림을 흐린 배경 위 카드로 (세로 화면 가운데)."""
    from PIL import Image, ImageDraw, ImageFilter
    src = Image.open(work / b["doctor_img"]).convert("RGB")
    if src.width / src.height < .7:      # 이미 세로 그림이면 그대로 꽉 채움
        return fit(src, W, H)
    bg = fit(src, W, H).filter(ImageFilter.GaussianBlur(30))
    bg = Image.blend(bg, Image.new("RGB", bg.size, (240, 236, 230)), .35)
    cw = 1000
    card = src.resize((cw, round(src.height * cw / src.width)))
    y = 520
    sh = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((40, y + 14, 40 + cw + 16, y + card.height + 30), 30, fill=(0, 0, 0, 120))
    bg = bg.convert("RGBA")
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    ImageDraw.Draw(bg).rounded_rectangle((32, y - 8, 32 + cw + 16, y + card.height + 8), 30, fill=(255, 255, 255, 255))
    m = Image.new("L", card.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, card.width - 1, card.height - 1), 24, fill=255)
    bg.paste(card, (40, y), m)
    return bg.convert("RGB")


class ClipReader:
    """장면 움직임 컷(AI 영상)을 한 장씩 차례로 읽음 — 컷이 장면보다 짧으면 마지막 장면에서 멈춤."""

    def __init__(self, path):
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(path), "-an", "-vf",
                                   f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL)
        self.n, self.last = -1, None

    def frame(self, k):
        while self.n < k:
            buf = self.p.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            self.last, self.n = buf, self.n + 1
        return self.last

    def close(self):
        self.p.stdout.close()
        self.p.kill()


def photo_frame(base, b):
    """비포앤애프터: 흐린 배경 + 둥근 흰 카드 두 장(위 전·아래 후). '치료 전/후' 글씨는 넣지 않음."""
    from PIL import Image, ImageDraw, ImageFilter, ImageOps
    bg = base.filter(ImageFilter.GaussianBlur(28))
    bg = Image.blend(bg, Image.new("RGB", bg.size, (20, 24, 40)), .45).convert("RGBA")
    img = ImageOps.exif_transpose(Image.open(ROOT / b["photo"])).convert("RGB")
    c0, c1 = b.get("photo_crop", [.494, .503])
    cy = b.get("photo_crop_y", [0, 1])
    if b.get("photo_split_v"):
        halves = [img.crop((0, 0, img.width, int(img.height * c0))), img.crop((0, int(img.height * c1), img.width, img.height))]
    else:
        halves = [img.crop((0, 0, int(img.width * c0), img.height)), img.crop((int(img.width * c1), 0, img.width, img.height))]
    halves = [h.crop((0, int(h.height * cy[0]), h.width, int(h.height * cy[1]))) for h in halves]
    asp = b.get("photo_aspect", .75)
    halves = [h.crop((0, 0, h.width, round(h.width * asp))) if h.height > h.width * asp else h for h in halves]
    dr = ImageDraw.Draw(bg)
    w, pad, y = b.get("photo_w", 760), 16, 500
    for i, h in enumerate(halves):
        h = h.resize((w, round(h.height * w / h.width)))
        x0 = (W - w) // 2 - pad
        box = (x0, y, x0 + w + 2 * pad, y + h.height + 2 * pad)
        dr.rounded_rectangle(box, 36, fill=(255, 255, 255, 255))
        m = Image.new("L", h.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, h.width - 1, h.height - 1), 24, fill=255)
        bg.paste(h, (x0 + pad, y + pad), m)
        y = box[3]
        if i == 0:
            cx = W // 2
            dr.polygon([(cx - 34, y + 6), (cx + 34, y + 6), (cx + 34, y + 24), (cx + 60, y + 24), (cx, y + 58),
                        (cx - 60, y + 24), (cx - 34, y + 24)], fill=(232, 69, 60))
            y += 64
    return bg.convert("RGB")


def main():
    work = Path(sys.argv[1]).resolve()
    d = json.loads((work / "dialogue.json").read_text(encoding="utf-8"))
    b = json.loads((work / "build.json").read_text(encoding="utf-8"))
    voice, lines, words, total = assemble(work, d, b)
    (work / "lines.json").write_text(json.dumps({"lines": lines, "words": words, "total": total},
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    for i, l in enumerate(lines):
        print(i, l["role"], f'{l["start"]:.2f}-{l["end"]:.2f}', " ".join(w["text"] for w in words if w["line"] == i))

    from PIL import Image
    # 장면: 줄 번호 → 그림 (그 줄이 시작될 때 바뀜)
    scene_at = {int(k): v for k, v in b["scenes"].items()}
    imgs = {}
    for v in set(scene_at.values()):
        imgs[v] = doctor_frame(work, b) if v == "DOCTOR" else shifted(fit(Image.open(work / v), W, H),
                                                                     b.get("scene_dy", {}).get(v, 0))
    title = title_box(b)
    tags = {r: name_tag(n, b["colors"][r]) for r, n in b["names"].items()}
    # 사진: 원장님 줄 안에서 photo_word가 나올 때부터 그 줄 끝까지
    p0 = p1 = None
    if b.get("photo"):
        pl = next(i for i, l in enumerate(lines) if l["role"] == "DOCTOR")
        pw = next(w for w in words if w["line"] == pl and w["text"].startswith(b["photo_word"]))
        p0, p1 = pw["start"] - .1, lines[pl]["end"] + .15
        imgs["PHOTO"] = photo_frame(imgs["DOCTOR"], b)
    shake = set(b.get("shake", []))

    def state(t):
        li = max([i for i, l in enumerate(lines) if l["start"] - .08 <= t] or [0])
        key = scene_at[min(scene_at)]
        for k in sorted(scene_at):
            if lines[k]["start"] - .08 <= t:
                key = scene_at[k]
        if p0 is not None and p0 <= t < p1:
            key = "PHOTO"
        return li, key

    rnd = random.Random(7)
    frames = round(total * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                           "-pix_fmt", "yuv420p", str(work / "panel.mp4")], stdin=subprocess.PIPE)
    cache = {}
    clips = {k: work / v for k, v in b.get("clips", {}).items()}
    reader, cur, k0 = None, None, 0
    for n in range(frames):
        t = n / FPS
        li, key = state(t)
        dt = t - lines[li]["start"]
        live = None
        if key != cur:
            if reader:
                reader.close()
            reader = ClipReader(clips[key]) if key in clips else None
            cur, k0 = key, n
        if reader:
            raw = reader.frame(n - k0)
            if raw:
                live = shifted(Image.frombytes("RGB", (W, H), raw), b.get("scene_dy", {}).get(key, 0))
        dx = dy = 0
        if li in shake and 0 <= dt < .45 and key != "PHOTO":
            amp = 16 * (1 - dt / .45)
            dx, dy = rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)
        role = lines[li]["role"]
        ck = (key, role, round(dx), round(dy), 0 <= dt < .12)
        if live is not None:
            ck = ("live", n)
        if ck not in cache:
            fr = live if live is not None else imgs[key].copy()
            if dx or dy:
                fr = fit(fr.crop((int(16 + dx), int(16 + dy), int(W - 16 + dx), int(H - 16 + dy))), W, H)
            fr = fr.convert("RGBA")
            fr.alpha_composite(title)
            if role in tags and key != "PHOTO":
                tg = tags[role]
                if 0 <= dt < .12:       # 이름표 팝인 (한 번만)
                    tg = tg.resize((round(tg.width * .85), round(tg.height * .85)))
                fr.alpha_composite(tg, (W // 2 - tg.width // 2, b.get("tag_y", 1335) - tg.height // 2))
            if len(cache) > 400:
                cache.clear()
            cache[ck] = fr.convert("RGB").tobytes()
        ff.stdin.write(cache[ck])
    if reader:
        reader.close()
    ff.stdin.close()
    ff.wait()

    # 자막 (채널 톤 그대로) — 상단 문구는 제목 상자가 대신하므로 Hook 줄은 지움
    opts = Options()
    cap = [{"text": w["text"].strip('"').rstrip(".,!?~"), "start": w["start"], "end": w["end"],
            "brk": w["text"].endswith((".", ",", "?", "!"))} for w in words]
    plan = ShortPlan(start=0, end=total, title="", hook_text=" ")
    ass = build_ass(plan, [Part(0, total)], cap, layout="black", total=total, font="", src_w=1920, src_h=1080,
                    related_text="", style=opts.text_style(), pop_in=False)
    ass = "\n".join(l for l in ass.split("\n") if ",Hook," not in l)
    ass_path = work / "subs.ass"
    ass_path.write_text(ass, encoding="utf-8")

    # 효과음: 장면 바뀔 때 whoosh, 줄마다 지정한 효과음, 사진 ding
    fx = [("pop", .03)]
    prev = None
    for k in sorted(scene_at):
        if k and scene_at[k] != prev:
            fx.append(("whoosh", lines[k]["start"] - .25))
        prev = scene_at[k]
    for k, name, off in b.get("sfx", []):
        fx.append((name, lines[k]["start"] + off))
    if p0 is not None:
        fx.append(("ding", p0))
    ins, mix = [], []
    for k, (name, t0) in enumerate(fx):
        ins += ["-i", sfx_path(name)]
        ms = int(max(0, t0) * 1000)
        mix.append(f"[{k + 3}:a]volume={b.get('sfx_db', -14)}dB,adelay={ms}|{ms}[f{k}]")
    fc = [f"[0:v]subtitles={ass_path}:fontsdir={FONTS_DIR}[vout]",
          "[1:a]aresample=48000[voice]",
          f"[2:a]atrim=0:{total:.2f},loudnorm=I=-34:TP=-9,aresample=48000,afade=t=in:d=0.6,"
          f"afade=t=out:st={total - 2:.2f}:d=2[bgm]", *mix,
          "[voice][bgm]" + "".join(f"[f{k}]" for k in range(len(fx))) +
          f"amix=inputs={len(fx) + 2}:normalize=0:duration=first,alimiter=limit=0.89:level=0[aout]"]
    out = work / b["out"]
    run("ffmpeg", "-y", "-loglevel", "error", "-i", work / "panel.mp4", "-i", voice, "-stream_loop", "-1",
        "-i", ROOT / "data/story/bgm_lib" / b["bgm"], *ins, "-filter_complex", ";".join(fc),
        "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium",
        "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out)
    print(out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
