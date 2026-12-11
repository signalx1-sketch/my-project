"""대본 46 「빨리 대답해 보세요」 뒤집힌 날 하나 더 바르기 — 참여 퀴즈형(틀 D) 첫 편. build_chin.py를 복사해 만듦.

  python story_anim/build_quiz.py

1) 일레븐랩스 내레이션(narration.wav + alignment.json)에 반전 지점마다 쉼을 넣고
2) 문장·단어 시각(cues)을 뽑아 애니메이션(quiz.html)을 그 타이밍에 맞춰 렌더링하고
3) 채널 템플릿(상단 문구·자막·효과음·비포앤애프터)으로 합침.
"""
import json
import os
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

WORK = ROOT / "data/story/quiz"
HOOK = "접촉성 피부염\n제일 먼저 할 일은?"
# 전체 화면(1080x1920) 애니메이션. 상단 문구는 첫 표지(썸네일 커버) 구간에만 보이고 사라짐 (2026-12-04 피드백)
COVER_LINES = 2                    # 표지가 덮는 문장 수 (0=질문, 1=빨리 대답해 보세요)
COVER_MIN = 0.0                    # 표지(상단 문구)는 첫 문장 동안만 — 표지 때문에 첫 문장 뒤 쉼을 늘리지 않음 (이탈 지점이라는 지적)
PAUSES = {0: .15, 2: .3, 3: .6, 8: .3}   # 질문 뒤 짧게 + "그다음엔요?" 뒤 + ⏸(함정 질문 — 답을 떠올릴 틈) + 마지막 문장 앞
PHOTO_LINE = 8                     # 규칙 "뒤집힌 날엔, 새로 바르지 않는다" 동안 — 규칙 글자를 사진 카드 위에
PHOTO_WORD = "뒤집힌"
PHOTO = ROOT / "before_after/접촉성피부염/38.jpg"   # 볼의 붉은 반점 → 옅어짐 (가로, 경계 x≈.497, 아래쪽 가운데 빨간 화살표)
CROP = (.494, .503)
SPLIT_V = False
CROP_Y = (0, .72)                  # 아래 화살표 잘라냄
CARD_Y = 330                       # 카드 위에 규칙 두 줄(y 120~230)


HOOK_MAX_W = 980      # 표지 문구를 화면 폭에 가깝게 키움 (2026-12-06 피드백: "폰트가 작다, 채널 레퍼런스처럼 키워")
HOOK_MAX_SCALE = 1.35
HOOK_CY = 400         # 두 줄 가운데 높이


def enlarge_hook(ass: str) -> str:
    """표지 상단 문구(Hook)를 긴 줄이 HOOK_MAX_W에 닿도록 키움 — 팝인 크기·줄 간격도 같은 비율로."""
    from shorts_editor.styles import text_width
    k = min(HOOK_MAX_SCALE, HOOK_MAX_W / max(text_width("GmarketSansBold", 116, l) for l in HOOK.split("\n")))
    rows = [m for m in re.finditer(r"^Dialogue: [^\n]*,Hook,[^\n]*$", ass, flags=re.M)]
    ys = [int(re.search(r"\\pos\(540,(\d+)\)", m[0])[1]) for m in rows]
    gap = (ys[-1] - ys[0]) * k if len(ys) > 1 else 0
    for i, m in enumerate(rows):
        line = m[0]
        y = round(HOOK_CY - gap / 2 + (gap / (len(ys) - 1) * i if len(ys) > 1 else 0))
        line = re.sub(r"\\pos\(540,\d+\)", lambda q: f"\\pos(540,{y})", line)
        line = re.sub(r"\\fsc([xy])(\d+)", lambda q: f"\\fsc{q[1]}{round(int(q[2]) * k)}", line)
        ass = ass.replace(m[0], line)
    return ass


def W2(cues, k):
    return cues["word2"].get(k, cues["word"][k])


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
    # 채널 톤: 아침 창가 마무리 일러스트를 흐리고 어둡게
    bg = ImageOps.fit(Image.open(WORK / "img/7_clear.jpg").convert("RGB"), (1080, 1920))
    bg = bg.filter(ImageFilter.GaussianBlur(36))
    bg = Image.blend(bg, Image.new("RGB", bg.size, (20, 24, 40)), .5)
    bg.save(out_dir / "ba_bg.jpg", quality=92)
    img = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
    # 전·후가 가로로 붙은 사진(가운데 화살표)을 반씩 잘라 위(전)·아래(후)로 크게 — 화살표 부분(가운데 약 14%)은 버리고 새로 그림
    W0 = img.width
    if SPLIT_V:
        H0 = img.height
        halves = [img.crop((0, 0, W0, int(H0 * CROP[0]))), img.crop((0, int(H0 * CROP[1]), W0, H0))]
    else:
        halves = [img.crop((0, 0, int(W0 * CROP[0]), img.height)), img.crop((int(W0 * CROP[1]), 0, W0, img.height))]
    halves = [h.crop((0, int(h.height * CROP_Y[0]), h.width, int(h.height * CROP_Y[1]))) for h in halves]
    # 세로로 긴 사진이면 쌓았을 때 자막을 가림 → 4:3보다 길면 위아래를 잘라 4:3으로
    halves = [h.crop((0, 0, h.width, round(h.width * .75))) if h.height > h.width * .75 else h for h in halves]
    card = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)
    font = ImageFont.truetype(str(FONTS_DIR / "GmarketSansBold.otf"), 50)
    pad, w, y = 16, 760, CARD_Y      # 아래 카드 끝이 자막(y1449) 위(~1340)에 오게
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
    # 비포앤애프터: PHOTO_LINE 문장 시작부터 마지막 문장 직전까지 (사진 때문에 쉼을 늘리지 않음 — 2026-12-04 사용자)
    pw = next(w for w in words if w["line"] == PHOTO_LINE and w["text"] == PHOTO_WORD)
    p0 = round(shift(pw["start"]) - .1, 3)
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
    # 표지(상단 문구)는 질문 + 우화 첫 문장까지 (질문만으로는 2.3초가 안 됨)
    cover = round(max(COVER_MIN, shift(lines[COVER_LINES]["start"]) - .1), 3)
    cues = {"line": [round(shift(l["start"]), 3) for l in lines], "word": {}, "word2": {}, "total": total,
            "cover_end": cover, "photo": [p0, p1]}
    for w in words:
        (cues["word2"] if w["text"] in cues["word"] else cues["word"]).setdefault(w["text"], w["start"])
    (WORK / "cues.json").write_text(json.dumps(cues, ensure_ascii=False, indent=1), encoding="utf-8")
    make_ba_card(PHOTO, WORK / "img")
    panel = WORK / "panel.mp4"
    # 상단 문구만 바꿀 땐 REUSE_PANEL=1 로 애니메이션 렌더를 건너뜀 (상단 문구는 ASS에만 있음)
    if not (os.environ.get("REUSE_PANEL") and panel.exists()):
        run("node", ROOT / "story_anim/render.js", ROOT / "story_anim/quiz.html", f"{total:.2f}", panel, 1080, 1920,
            WORK / "cues.json")
    # 3) 자막·상단 문구 (채널 기본 톤앤매너 그대로, '풀영상확인'은 없음)
    opts = Options()
    cap_words = [{"text": w["text"].strip('"').rstrip(".,"), "start": w["start"], "end": w["end"],
                  "brk": w["text"].rstrip('"').endswith((".", ",", "?"))} for w in words]   # 대사 따옴표는 자막에서 뺌   # 문장·쉼표에서 자막 끊기
    plan = ShortPlan(start=0, end=total, title="", hook_text=HOOK)
    ass = build_ass(plan, [Part(0, total)], cap_words, layout="black", total=total, font="", src_w=1920, src_h=1080,
                    related_text="", style=opts.text_style(), pop_in=True)
    # 상단 문구는 표지 구간에만
    ass = re.sub(r"^(Dialogue: \d+,[^,]+,)[^,]+(,Hook,)", lambda m: m[1] + _ts(cover) + m[2], ass, flags=re.M)
    ass = enlarge_hook(ass)
    ass_path = WORK / "subs.ass"
    ass_path.write_text(ass, encoding="utf-8")
    # 효과음: 행동마다 pop(라벨·펜 표시), 그림이 바뀔 때 whoosh, 꽈당·Z·가려움 pop, 사진 ding
    wd, ln = cues["word"], cues["line"]
    W_ = lambda *ks: next(wd[k] for k in ks if k in wd)  # noqa: E731
    fx = [("pop", .05), ("whoosh", ln[1] - .15), ("pop", ln[1] + .05)]
    fx += [("whoosh", ln[i] - .2) for i in (3, 4, 5, 6, 7, 9)]
    fx += [("pop", ln[2]), ("pop", wd["그다음엔요?"]), ("pop", W2(cues, "그다음엔요?"))]    # 질문마다 째깍(타이머 다시 참)
    fx += [("pop", W_("뭘")), ("pop", W_("빼는")), ("pop", W_("틀립니다.", "틀립니다"))]
    fx += [("pop", W_("진정")), ("pop", W_("앰플,", "앰플")), ("pop", W_("시트팩까지.", "시트팩까지"))]
    fx += [("pop", W_("결제하려고")), ("whoosh", W_("일단") - .15), ("pop", W_("내려놓으세요.", "내려놓으세요"))]
    fx += [("ding", p0), ("pop", W_("보내"))]
    inputs, mix = [], []
    for k, (name, t) in enumerate(fx):
        inputs += ["-i", sfx_path(name)]
        ms = int(max(0, t) * 1000)
        mix.append(f"[{k + 4}:a]volume={opts.sfx_volume_db}dB,adelay={ms}|{ms}[f{k}]")
    fc = [
        f"color=c=black:s=1080x1920:r=30:d={total:.2f}[bg]",
        f"[bg][0:v]overlay=0:0[v2]",
        f"[v2]subtitles={ass_path}:fontsdir={FONTS_DIR}[vout]",
        # 목소리는 음량만 맞춤 (압축·다이내믹 처리 없이 고정 이득), 보정 EQ 없음
        f"[2:a]volume={gain:.2f}dB,aresample=48000[voice]",
        # 배경음악: 말소리보다 약 20dB 작게, 끝 2초 페이드아웃
        f"[3:a]atrim=0:{total:.2f},loudnorm=I=-34:TP=-9,aresample=48000,afade=t=in:d=0.6,afade=t=out:st={total - 2:.2f}:d=2[bgm]",
        *mix,
        "[voice][bgm]" + "".join(f"[f{k}]" for k in range(len(fx))) +
        f"amix=inputs={len(fx) + 2}:normalize=0:duration=first,alimiter=limit=0.89:level=0[aout]",
    ]
    out = WORK / "빨리대답_뒤집힌날_쇼츠.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", panel, "-f", "lavfi", "-i", "nullsrc=s=16x16:d=1", "-i", voice,
        "-stream_loop", "-1", "-i", WORK / "bgm.mp3", *inputs,
        "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.2f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", out)
    print(out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
