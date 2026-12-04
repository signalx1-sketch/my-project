"""고무줄 스토리 쇼츠 완성본 만들기.

  python story_anim/build_rubber.py

1) 일레븐랩스 내레이션(data/story/rubber/narration.mp3 + alignment.json)에 반전 지점마다 쉼을 넣고
2) 문장·단어 시각(cues)을 뽑아 애니메이션(rubber.html)을 그 타이밍에 맞춰 렌더링하고
3) 채널 템플릿(검은 배경, 상단 노란 문구, 하단 자막, 효과음, 비포앤애프터)으로 합침.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shorts_editor.captions import Part, build_ass  # noqa: E402
from shorts_editor.config import FONTS_DIR, Options  # noqa: E402
from shorts_editor.inserts import make_photo  # noqa: E402
from shorts_editor.planner import ShortPlan  # noqa: E402
from shorts_editor.sfx import sfx_path  # noqa: E402
from story_anim.tts import DEMUFFLE_EQ  # noqa: E402

WORK = ROOT / "data/story/rubber"
HOOK = "빨개진 얼굴이\n안 돌아온다면"
PANEL_Y = 545                      # 1080x850 애니메이션 패널 위치 (상단 문구와 하단 자막 사이)
PAUSES = {1: .35, 4: .45, 5: .7, 10: .55, 13: .3}   # 이 문장 뒤에 쉼(초) — 반전·전환 지점
PHOTO = ROOT / "before_after/주사피부염·홍조/17.jpg"


def run(*cmd):
    subprocess.run([str(c) for c in cmd], check=True)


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
    cuts = []  # (자를 원본 시각, 넣을 쉼)
    for k, p in PAUSES.items():
        cuts.append(((lines[k]["end"] + lines[k + 1]["start"]) / 2, p))
    shift = lambda t: t + sum(p for c, p in cuts if t > c)  # noqa: E731
    src = WORK / "narration.mp3"
    pieces, prev, filt = [], 0.0, []
    for n, (c, p) in enumerate(cuts + [(1e9, 0)]):
        end = "" if c > 1e8 else f":end={c:.3f}"
        filt.append(f"[0:a]atrim=start={prev:.3f}{end},asetpts=PTS-STARTPTS,apad=pad_dur={p:.3f}[a{n}]")
        pieces.append(f"[a{n}]")
        prev = c
    filt.append("".join(pieces) + f"concat=n={len(pieces)}:v=0:a=1,{DEMUFFLE_EQ}[out]")   # 먹먹함 보정
    voice = WORK / "voice_paced.wav"
    run("ffmpeg", "-y", "-loglevel", "error", "-i", src, "-filter_complex", ";".join(filt), "-map", "[out]",
        "-ar", "48000", "-ac", "2", voice)
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                  str(voice)], capture_output=True, text=True).stdout) + 0.6
    for w in words:
        w["start"], w["end"] = round(shift(w["start"]), 3), round(shift(w["end"]), 3)
    # 2) 큐
    cues = {"line": [round(shift(l["start"]), 3) for l in lines], "word": {}, "word2": {}, "total": total}
    for w in words:
        (cues["word2"] if w["text"] in cues["word"] else cues["word"]).setdefault(w["text"], w["start"])
    (WORK / "cues.json").write_text(json.dumps(cues, ensure_ascii=False, indent=1), encoding="utf-8")
    panel = WORK / "panel.mp4"
    run("node", ROOT / "story_anim/render.js", ROOT / "story_anim/rubber.html", f"{total:.2f}", panel, 1080, 850,
        WORK / "cues.json")
    # 3) 자막·상단 문구 (채널 기본 톤앤매너 그대로, '풀영상확인'은 없음)
    opts = Options()
    cap_words = [{"text": w["text"].rstrip(".,"), "start": w["start"], "end": w["end"],
                  "brk": w["text"].endswith((".", ",", "?"))} for w in words]   # 문장·쉼표에서 자막 끊기
    plan = ShortPlan(start=0, end=total, title="", hook_text=HOOK)
    ass = build_ass(plan, [Part(0, total)], cap_words, layout="black", total=total, font="", src_w=1920, src_h=1080,
                    related_text="", style=opts.text_style(), pop_in=True)
    ass_path = WORK / "subs.ass"
    ass_path.write_text(ass, encoding="utf-8")
    # 비포앤애프터: "치료로 조여 주면 됩니다" 시작부터 4초
    photo = make_photo(PHOTO, WORK / "photo.png", box=(1080, 850), min_h=850)
    p0 = cues["line"][13] + .15
    p1 = p0 + 4.0
    # 효과음: 시작 pop, 장면 전환 whoosh, "팅"(pop), X 표시 pop, 사진 ding
    fx = [("pop", .05), ("pop", cues["word"]["놓으면"])]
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
        f"[bg][0:v]overlay=0:{PANEL_Y}[v1]",
        f"[v1][1:v]overlay=0:{PANEL_Y}:enable='between(t,{p0:.2f},{p1:.2f})'[v2]",
        f"[v2]subtitles={ass_path}:fontsdir={FONTS_DIR}[vout]",
        f"[2:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[voice]",
        # 배경음악: 말소리보다 약 20dB 작게, 끝 2초 페이드아웃
        f"[3:a]atrim=0:{total:.2f},loudnorm=I=-34:TP=-9,aresample=48000,afade=t=in:d=0.6,afade=t=out:st={total - 2:.2f}:d=2[bgm]",
        *mix,
        "[voice][bgm]" + "".join(f"[f{k}]" for k in range(len(fx))) +
        f"amix=inputs={len(fx) + 2}:normalize=0:duration=first,alimiter=limit=0.95[aout]",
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
