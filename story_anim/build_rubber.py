"""고무줄 스토리 쇼츠 완성본 만들기.

  python story_anim/build_rubber.py

1) 일레븐랩스 내레이션(story_anim/tts.py가 만든 narration.wav + alignment.json)에 반전 지점마다 쉼을 넣고
2) 문장·단어 시각(cues)을 뽑아 애니메이션(rubber.html)을 그 타이밍에 맞춰 렌더링하고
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
from shorts_editor.inserts import make_photo  # noqa: E402
from shorts_editor.planner import ShortPlan  # noqa: E402
from shorts_editor.sfx import sfx_path  # noqa: E402

WORK = ROOT / "data/story/rubber"
HOOK = "빨개진 얼굴이\n안 돌아온다면"
# 전체 화면(1080x1920) 애니메이션. 상단 문구는 첫 표지(썸네일 커버) 구간에만 보이고 사라짐 (2026-12-04 피드백)
COVER_MIN = 2.3                    # 표지(상단 문구) 최소 길이(초) — 첫 문장이 끝나고 다음 문장 직전까지, 최소 이만큼
PAUSES = {1: .25, 4: .2, 5: .4, 10: .3, 13: .15}   # tts.py가 넣은 문장 사이 쉼(0.4/문단 0.6초)에 더 얹는 쉼 — 반전·전환 지점
PHOTO_WORD = "조여"                # 비포앤애프터가 뜨는 단어 ("치료로 조여 주면 됩니다")
PHOTO = ROOT / "before_after/주사피부염·홍조/17.jpg"


def run(*cmd):
    subprocess.run([str(c) for c in cmd], check=True)


def loudness(path) -> float:
    """통합 음량(LUFS)"""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(err.rsplit("I:", 1)[1].split("LUFS")[0])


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
    # 비포앤애프터(4초)가 끝난 뒤에 마지막 문장이 시작되게 13번 문장 뒤 쉼을 늘림 (사진이 마지막 문장을 가리지 않게)
    w_photo = next(w for w in words if w["text"].startswith(PHOTO_WORD))
    need = shift(w_photo["start"]) + 4.0 + .2 - shift(lines[14]["start"])
    if need > 0:
        pauses[13] = pauses.get(13, 0) + need
    # 표지가 너무 짧지 않게 첫 문장 뒤 쉼
    if shift(lines[1]["start"]) < COVER_MIN + .1:
        pauses[0] = pauses.get(0, 0) + COVER_MIN + .1 - shift(lines[1]["start"])
    cuts = [(cut_at(k), p) for k, p in sorted(pauses.items())]
    p0 = round(shift(w_photo["start"]), 3)         # 비포앤애프터 4초 (단어 시각을 옮기기 전 원래 시각으로 계산)
    p1 = p0 + 4.0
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
    panel = WORK / "panel.mp4"
    run("node", ROOT / "story_anim/render.js", ROOT / "story_anim/rubber.html", f"{total:.2f}", panel, 1080, 1920,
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
    # 비포앤애프터: "조여" 부터 4초, 전체 화면 검은 바탕 가운데
    photo = make_photo(PHOTO, WORK / "photo.png", box=(1080, 1920), min_h=1920)
    # 효과음: 시작 pop, 장면 전환 whoosh, "팅"(pop), X 표시 pop, 사진 ding
    fx = [("pop", .05), ("pop", cues["word"]["놓으면"])]
    fx += [("whoosh", cover - .2)]   # 표지 → 고무줄
    fx += [("whoosh", cues["line"][i] - .25) for i in (6, 8, 11, 13)]
    fx += [("pop", cues["word"]["매일"])]
    fx += [("whoosh", cues["word"][k] - .2) for k in ("뜨거운", "사우나,", "술")]
    fx += [("whoosh", p1 - .1)]   # 사진이 사라지고 마무리 그림으로
    fx += [("pop", cues["word2"].get(k, cues["word"].get(k)) + .05) for k in ("뜨거운", "사우나,", "술.")]
    fx += [("ding", p0)]
    inputs, mix = [], []
    for k, (name, t) in enumerate(fx):
        inputs += ["-i", sfx_path(name)]
        ms = int(max(0, t) * 1000)
        mix.append(f"[{k + 4}:a]volume={opts.sfx_volume_db}dB,adelay={ms}|{ms}[f{k}]")
    fc = [
        f"color=c=black:s=1080x1920:r=30:d={total:.2f}[bg]",
        f"[bg][0:v]overlay=0:0[v1]",
        f"[v1][1:v]overlay=0:0:enable='between(t,{p0:.2f},{p1:.2f})'[v2]",
        f"[v2]subtitles={ass_path}:fontsdir={FONTS_DIR}[vout]",
        # 목소리는 음량만 맞춤 (압축·다이내믹 처리 없이 고정 이득), 보정 EQ 없음
        f"[2:a]volume={gain:.2f}dB,aresample=48000[voice]",
        # 배경음악: 말소리보다 약 20dB 작게, 끝 2초 페이드아웃
        f"[3:a]atrim=0:{total:.2f},loudnorm=I=-34:TP=-9,aresample=48000,afade=t=in:d=0.6,afade=t=out:st={total - 2:.2f}:d=2[bgm]",
        *mix,
        "[voice][bgm]" + "".join(f"[f{k}]" for k in range(len(fx))) +
        f"amix=inputs={len(fx) + 2}:normalize=0:duration=first,alimiter=limit=0.89:level=0[aout]",
    ]
    out = WORK / "고무줄_홍조_쇼츠.mp4"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", panel, "-loop", "1", "-i", photo, "-i", voice,
        "-stream_loop", "-1", "-i", WORK / "bgm.mp3", *inputs,
        "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.2f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", out)
    print(out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
