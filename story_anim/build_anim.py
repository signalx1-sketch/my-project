"""애니메이션 설명형 쇼츠: 장면 그림/모션 컷 + 원장님 목소리 내레이션 + 채널 자막 + 상단 문구(표지) + 효과음 + 배경음악.

  python story_anim/build_anim.py data/story/<이름>

<dir>/narration.wav, alignment.json — tts.py 결과
<dir>/build.json — {"hook": ["줄1", "줄2"], "hook_until": 2.7,
                    "scenes": [{"at": "단어 앞부분 또는 초", "img": "img/s1.jpg", "clip": "clips/s1.mp4"}, ...],
                    "bgm": "...mp3", "out": "short_01.mp4"}
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "story_anim"))

from build_dialogue import FONT, ClipReader, loudness, words_from_alignment  # noqa: E402
from shorts_editor.captions import Part, build_ass  # noqa: E402
from shorts_editor.config import FONTS_DIR, Options  # noqa: E402
from shorts_editor.planner import ShortPlan  # noqa: E402
from shorts_editor.sfx import sfx_path  # noqa: E402

W, H, FPS = 1080, 1920, 30


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


def cover_fit(im):
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    l, t = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((l, t, l + W, t + H))


def hook_layer(lines):
    """표지 문구: 위쪽 남색 그라데이션 + 노란 두 줄 (긴 줄이 980px에 닿게 키움)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = Image.new("L", (1, H))
    for y in range(H):
        g.putpixel((0, y), int(255 * .9 * max(0.0, min(1.0, (1000 - y) / 450))))
    shade = Image.new("RGBA", (W, H), (11, 16, 36, 255))
    shade.putalpha(g.resize((W, H)))
    lay.alpha_composite(shade)
    d = ImageDraw.Draw(lay)
    size = 150
    while max(d.textlength(l, font=ImageFont.truetype(FONT, size)) for l in lines) > 980:
        size -= 4
    ft = ImageFont.truetype(FONT, size)
    y = 400 - (size + 20) * len(lines) / 2
    for l in lines:
        d.text((W / 2, y), l, font=ft, fill=(251, 198, 0), anchor="mt", stroke_width=8, stroke_fill=(0, 0, 0))
        y += size + 20
    return lay


def main():
    work = Path(sys.argv[1]).resolve()
    b = json.loads((work / "build.json").read_text(encoding="utf-8"))
    words = words_from_alignment(json.loads((work / "alignment.json").read_text(encoding="utf-8")))
    voice = work / "narration.wav"
    total = dur(voice) + .7

    def when(at):
        if isinstance(at, (int, float)):
            return float(at)
        return next(w["start"] for w in words if w["text"].startswith(at))

    scenes = [dict(s, t=when(s["at"])) for s in b["scenes"]]
    scenes[0]["t"] = 0.0
    imgs = {i: cover_fit(Image.open(work / s["img"]).convert("RGB")) for i, s in enumerate(scenes)}
    hook = hook_layer(b["hook"])
    hook_until = b.get("hook_until", 2.5)

    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                           "-pix_fmt", "yuv420p", str(work / "panel.mp4")], stdin=subprocess.PIPE)
    reader, cur, k0 = None, None, 0
    for n in range(round(total * FPS)):
        t = n / FPS
        si = max(i for i, s in enumerate(scenes) if s["t"] <= t)
        if si != cur:
            if reader:
                reader.close()
            clip = scenes[si].get("clip")
            reader = ClipReader(work / clip) if clip and (work / clip).exists() else None
            cur, k0 = si, n
        fr = None
        if reader:
            raw = reader.frame(n - k0)
            if raw:
                fr = Image.frombytes("RGB", (W, H), raw)
        if fr is None:
            fr = imgs[si]
        if t < hook_until:
            fr = fr.convert("RGBA")
            fr.alpha_composite(hook)
            fr = fr.convert("RGB")
        ff.stdin.write(fr.tobytes())
    if reader:
        reader.close()
    ff.stdin.close()
    ff.wait()

    cap = [{"text": w["text"].strip('"').rstrip(".,!?~"), "start": w["start"], "end": w["end"],
            "brk": w["text"].endswith((".", ",", "?", "!"))} for w in words]
    plan = ShortPlan(start=0, end=total, title="", hook_text=" ")
    ass = build_ass(plan, [Part(0, total)], cap, layout="black", total=total, font="", src_w=1920, src_h=1080,
                    related_text="", style=Options().text_style(), pop_in=False)
    ass = "\n".join(l for l in ass.split("\n") if ",Hook," not in l)
    ass = ass.replace(",1449)", f",{b.get('sub_y', 1449)})")
    (work / "subs.ass").write_text(ass, encoding="utf-8")

    fx = [("pop", .03)] + [("whoosh", s["t"] - .2) for s in scenes[1:]]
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
