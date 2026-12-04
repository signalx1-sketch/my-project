"""대본 16 「좋은 재료 다 넣은 찌개」 스토리 쇼츠 (K안 키네틱 타이포).

  python story_anim/build_jjigae.py

1) 일레븐랩스 내레이션(story_anim/tts.py가 만든 narration.wav + alignment.json)에 반전 지점마다 쉼을 넣고
2) 문장·단어 시각(cues)을 뽑아 애니메이션(jjigae.html)을 그 타이밍에 맞춰 렌더링하고
3) 채널 템플릿(검은 배경, 상단 노란 문구, 하단 자막, 효과음, 비포앤애프터)으로 합침.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shorts_editor.captions import Part, _ts, build_ass  # noqa: E402
from shorts_editor.config import FONTS_DIR, Options  # noqa: E402
from shorts_editor.planner import ShortPlan  # noqa: E402
from shorts_editor.sfx import sfx_path  # noqa: E402

WORK = ROOT / "data/story/jjigae"
HOOK = "좋은 거 다 써도\n더 예민해졌다면"
# 전체 화면(1080x1920) 애니메이션. 상단 문구는 첫 표지(썸네일 커버) 구간에만 보이고 사라짐 (2026-12-04 피드백)
COVER_MIN = 0.0                    # 표지(상단 문구)는 첫 문장 동안만 — 표지 때문에 첫 문장 뒤 쉼을 늘리지 않음 (이탈 지점이라는 지적)
PAUSES = {1: .35, 3: .45, 6: .5, 8: .4, 9: .45, 11: .3}   # 2차본 방식: 대본의 ⏸(반전 지점)에만 쉼 + 마지막 문장 앞 짧게
PHOTO_LINE = 11                    # 비포앤애프터: "이 세 가지면 충분합니다"의 "이"부터 마지막 문장 직전까지
PHOTO = ROOT / "before_after/접촉성피부염/15.jpg"   # 볼의 붉은 반점 → 깨끗 (대비가 더 큰 사진, 2026-12-04)
CROP = (.49, .50)                  # 앞 사진 끝, 뒤 사진 시작 (가로 비율)
CROP_Y = (0, .75)                  # 아래쪽 가운데 화살표를 버림 (세로 비율)
# 원장님 실제 출연 컷 (2026-12-04 "내 사진 중간에 아주 잠깐, 직접 찍은 것처럼"): 롱폼 끝 인사 장면을 세로로 잘라
# 조언 문장 앞부분("피부가 예민해졌다면,") 동안만 — 위에 큰 글씨·구독 배너가 없는 구간, 아래 박힌 자막은 잘라냄
DR_SRC, DR_AT = ROOT / "data/src/이소티논_치료편.mp4", 324.9
DR_CROP = "crop=506:900:800:60,scale=1080:1920"
DR_LINE, DR_UNTIL = None, "더하지"   # None = 안 넣음 (2026-12-04 사용자: "내 사진 빼자")


def run(*cmd):
    subprocess.run([str(c) for c in cmd], check=True)


def loudness(path) -> float:
    """통합 음량(LUFS)"""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(err.rsplit("I:", 1)[1].split("LUFS")[0])


def make_ba_card(photo: Path, out_dir: Path):
    """비포앤애프터를 화면 톤에 맞춘 카드로: 흐린 일러스트 배경(ba_bg.jpg) + 둥근 흰 테두리·그림자 사진 카드 2장(전/후, ba_card.png), 둘 다 1080x1920."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
    _im = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
    bg = ImageOps.fit(_im.crop((0, 0, _im.width, int(_im.height * CROP_Y[1]))), (1080, 1920))   # 화살표 없는 부분만   # 키네틱 타이포라 일러스트가 없음 → 사진 자체를 흐리게
    bg = bg.filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", bg.size, (12, 40, 36)), .6)
    bg.save(out_dir / "ba_bg.jpg", quality=92)
    img = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
    # 전·후가 가로로 붙은 사진(가운데 화살표)을 반씩 잘라 위(전)·아래(후)로 크게 — 화살표 부분(가운데 약 14%)은 버리고 새로 그림
    W0 = img.width
    halves = [img.crop((0, 0, int(W0 * CROP[0]), img.height)), img.crop((int(W0 * CROP[1]), 0, W0, img.height))]
    halves = [h.crop((0, int(h.height * CROP_Y[0]), h.width, int(h.height * CROP_Y[1]))) for h in halves]
    # 세로로 긴 사진이면 쌓았을 때 자막을 가림 → 4:3보다 길면 위아래를 잘라 4:3으로
    halves = [h.crop((0, 0, h.width, round(h.width * .75))) if h.height > h.width * .75 else h for h in halves]
    card = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)
    font = ImageFont.truetype(str(FONTS_DIR / "GmarketSansBold.otf"), 50)
    pad, w, y = 16, 760, 40          # 아래 카드 끝이 자막(y1449) 위(~1340)에 오게
    for i, (h, name) in enumerate(zip(halves, ("치료 전", "치료 후"))):
        h = h.resize((w, round(h.height * w / h.width)), Image.LANCZOS)
        x0 = (1080 - w) // 2 - pad
        box = (x0, y, x0 + w + pad * 2, y + h.height + pad * 2)
        sh = Image.new("RGBA", card.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((box[0], box[1] + 16, box[2], box[3] + 16), 36, fill=(30, 15, 5, 140))
        card.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)))
        draw.rounded_rectangle(box, 36, fill=(255, 255, 255, 255))
        mask = Image.new("L", h.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, h.width - 1, h.height - 1), 24, fill=255)
        card.paste(h, (x0 + pad, y + pad), mask)
        col = (43, 43, 51) if i == 0 else (232, 69, 60)
        tw = draw.textlength(name, font=font) + 70
        draw.rounded_rectangle((box[0] + 30, box[1] + 30, box[0] + 30 + tw, box[1] + 120), 45, fill=col)
        draw.text((box[0] + 30 + tw / 2, box[1] + 77), name, font=font, fill=(255, 255, 255), anchor="mm")
        y = box[3]
        if i == 0:                                    # 아래로 향하는 빨간 화살표
            cx = 540
            draw.polygon([(cx - 40, y + 8), (cx + 40, y + 8), (cx + 40, y + 34), (cx + 70, y + 34), (cx, y + 84),
                          (cx - 70, y + 34), (cx - 40, y + 34)], fill=(232, 69, 60))
            y += 92
    card.save(out_dir / "ba_card.png")


def lines_and_words(al):
    ch, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    lines, words, i = [], [], 0
    for li, line in enumerate("".join(ch).split("\n")):
        if line.strip():
            lines.append({"i": len(lines), "text": line, "start": st[i], "end": en[i + len(line) - 1], "c0": i})
            j = i
            for tok in line.split(" "):
                if tok:
                    words.append({"text": tok, "start": st[j], "end": en[j + len(tok) - 1], "line": len(lines) - 1})
                j += len(tok) + 1
        i += len(line) + 1
    return lines, words


def main():
    al = json.loads((WORK / "alignment.json").read_text(encoding="utf-8"))
    lines, words = lines_and_words(al)
    # 1) 쉼 넣기: 문장 사이 공백의 가운데에서 자르고 무음 삽입
    pauses = dict(PAUSES)
    cut_at = lambda k: (lines[k]["end"] + lines[k + 1]["start"]) / 2  # noqa: E731
    shift = lambda t: t + sum(p for k, p in pauses.items() if t > cut_at(k))  # noqa: E731
    # 표지가 너무 짧지 않게 첫 문장 뒤 쉼
    if shift(lines[1]["start"]) < COVER_MIN + .1:
        pauses[0] = pauses.get(0, 0) + COVER_MIN + .1 - shift(lines[1]["start"])
    cuts = [(cut_at(k), p) for k, p in sorted(pauses.items())]
    # 비포앤애프터: 13번 문장 시작부터 마지막 문장 직전까지 (사진 때문에 쉼을 늘리지 않음 — 2026-12-04 사용자)
    p0 = round(shift(next(w for w in words if w["line"] == PHOTO_LINE and w["text"] == "이")["start"]) - .1, 3)
    p1 = round(shift(lines[PHOTO_LINE + 1]["start"]) - .1, 3)
    src = WORK / "narration.wav"
    pieces, prev, filt = [], 0.0, []
    for n, (c, p) in enumerate(cuts + [(1e9, 0)]):
        end = "" if c > 1e8 else f":end={c:.3f}"
        filt.append(f"[0:a]atrim=start={prev:.3f}{end},asetpts=PTS-STARTPTS,apad=pad_dur={p:.3f}[a{n}]")
        pieces.append(f"[a{n}]")
        prev = c
    filt.append("".join(pieces) + f"concat=n={len(pieces)}:v=0:a=1[out]")
    # 먹먹함 보정 EQ는 걸지 않음: with-timestamps로 받은 원음이 이미 실제 녹음과 대역이 같음
    # (3~4kHz -22.2dB vs 실제 -22.5dB, 8~10kHz -48.8 vs -48.8 — story_anim/voice_check.py). EQ를 걸면 5dB 쨍해짐.
    voice = WORK / "voice_paced.wav"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", src, "-filter_complex", ";".join(filt), "-map", "[out]",
        "-ar", "48000", "-ac", "2", voice)
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                  str(voice)], capture_output=True, text=True).stdout) + 0.6
    gain = -14.0 - loudness(voice)      # 목소리를 -14 LUFS로 (고정 이득)
    for w in words:
        w["start"], w["end"] = round(shift(w["start"]), 3), round(shift(w["end"]), 3)
    # 2) 큐
    cover = round(max(COVER_MIN, shift(lines[1]["start"]) - .1), 3)
    cues = {"line": [round(shift(l["start"]), 3) for l in lines], "word": {}, "word2": {}, "total": total,
            "cover_end": cover, "photo": [p0, p1]}
    for w in words:
        (cues["word2"] if w["text"] in cues["word"] else cues["word"]).setdefault(w["text"], w["start"])
    (WORK / "cues.json").write_text(json.dumps(cues, ensure_ascii=False, indent=1), encoding="utf-8")
    make_ba_card(PHOTO, WORK / "img")
    panel = WORK / "panel.mp4"
    run("node", ROOT / "story_anim/render.js", ROOT / "story_anim/jjigae.html", f"{total:.2f}", panel, 1080, 1920,
        WORK / "cues.json")
    # 3) 자막·상단 문구 (채널 기본 톤앤매너 그대로, '풀영상확인'은 없음)
    opts = Options()
    cap_words = [{"text": w["text"].rstrip(".,"), "start": w["start"], "end": w["end"],
                  "brk": w["text"].endswith((".", ",", "?"))} for w in words]   # 문장·쉼표에서 자막 끊기
    plan = ShortPlan(start=0, end=total, title="", hook_text=HOOK)
    ass = build_ass(plan, [Part(0, total)], cap_words, layout="black", total=total, font="", src_w=1920, src_h=1080,
                    related_text="", style=opts.text_style(), pop_in=True)
    # 상단 문구는 표지 구간에만
    ass = re.sub(r"^(Dialogue: \d+,[^,]+,)[^,]+(,Hook,)", lambda m: m[1] + _ts(cover) + m[2], ass, flags=re.M)
    ass_path = WORK / "subs.ass"
    ass_path.write_text(ass, encoding="utf-8")
    # 효과음: 레퍼런스(뱀과 톱)처럼 행동마다 — 뱉기·투하·블록 착지·흔들림·강조 원, 그림이 바뀔 때 whoosh, 사진 ding
    wd, ln = cues["word"], cues["line"]
    fx = [("pop", .05), ("whoosh", wd["뱉어"] - .1), ("pop", wd["뱉어"])]
    fx += [("whoosh", ln[i] - .2) for i in (2, 3, 4, 5, 7, 9, 10, 11)]
    fx += [("pop", wd[k]) for k in ("인삼,", "전복,", "마늘,", "블루베리까지")]
    fx += [("pop", wd["너무"])]
    fx += [("pop", wd[k] + .32) for k in ("레티놀,", "비타민C,", "살리실산,", "앰플.")]       # 블록 착지
    fx += [("pop", wd["자극이"]), ("pop", wd["진정"]), ("pop", wd["재생"]), ("pop", wd["뒤집힙니다."])]
    fx += [("pop", wd["손이었죠."]), ("whoosh", wd["빼셔야"])]
    fx += [("pop", wd[k]) for k in ("세안제,", "보습제,", "선크림.")]
    fx += [("ding", p0), ("whoosh", p1 - .15), ("pop", wd["보내"])]
    # 원장님 컷 구간
    d0, d1 = (ln[DR_LINE] - .05, wd[DR_UNTIL] - .05) if DR_LINE is not None else (0, 0)
    if DR_LINE is not None:
        fx += [("whoosh", d1 - .1)]
    dr_clip = WORK / "dr_clip.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{DR_AT}", "-t", f"{max(d1 - d0, .1):.3f}", "-i", DR_SRC, "-an",
        "-vf", DR_CROP + ",fps=30", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", dr_clip)
    inputs, mix = [], []
    for k, (name, t) in enumerate(fx):
        inputs += ["-i", sfx_path(name)]
        ms = int(max(0, t) * 1000)
        mix.append(f"[{k + 4}:a]volume={opts.sfx_volume_db}dB,adelay={ms}|{ms}[f{k}]")
    fc = [
        f"color=c=black:s=1080x1920:r=30:d={total:.2f}[bg]",
        f"[bg][0:v]overlay=0:0[v2]",
        f"[{len(fx) + 4}:v]setpts=PTS-STARTPTS+{d0:.3f}/TB[dr]",
        f"[v2][dr]overlay=0:0:eof_action=pass:enable='between(t,{d0:.3f},{d1:.3f})'[v3]" if DR_LINE is not None else "[v2][dr]overlay=0:0:enable=0[v3]",
        f"[v3]subtitles={ass_path}:fontsdir={FONTS_DIR}[vout]",
        # 목소리는 음량만 맞춤 (압축·다이내믹 처리 없이 고정 이득), 보정 EQ 없음
        f"[2:a]volume={gain:.2f}dB,aresample=48000[voice]",
        # 배경음악: 말소리보다 약 20dB 작게, 끝 2초 페이드아웃
        f"[3:a]atrim=0:{total:.2f},loudnorm=I=-34:TP=-9,aresample=48000,afade=t=in:d=0.6,afade=t=out:st={total - 2:.2f}:d=2[bgm]",
        *mix,
        "[voice][bgm]" + "".join(f"[f{k}]" for k in range(len(fx))) +
        f"amix=inputs={len(fx) + 2}:normalize=0:duration=first,alimiter=limit=0.89:level=0[aout]",
    ]
    out = WORK / "찌개_예민피부_쇼츠.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", panel, "-f", "lavfi", "-i", "nullsrc=s=16x16:d=1", "-i", voice,
        "-stream_loop", "-1", "-i", WORK / "bgm.mp3", *inputs, "-i", dr_clip,
        "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.2f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", out)
    print(out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
