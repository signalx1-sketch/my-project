"""내원안내 통합 핵심판 (2026-12-24 사용자 '핵심판도 만들고').

22분 v15에서 문장 단위로 25조각을 골라 7분대로 붙인다. 상담 전화를 한 번 한 분이 끝까지 보도록
몽타주 → 원장 답 → 이런 분이 오시면 좋다 → 여기선 낫는 이유 → 스테로이드 → 치료 기간(실제 사례 두 명)
→ 비대면 → 성공률 → 완치·재발 → 비용·책임 지원제 → 전화 번호 순서.
v15 화면(자막·카드·사진이 이미 구워진 것)을 그대로 잘라 쓰고, 이음매는 근처에서 소리가 가장 작은 곳으로 옮긴다.
전화 상담 띠는 v15 것을 피하고(조각 밖) 새로 두 번 띄운다.

사용법: python examples/내원안내_핵심판.py v15.mp4 v15.srt 출력.mp4
"""
import re, subprocess, sys, tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from autoedit import subtitles  # noqa: E402

FONTS = ROOT / "assets" / "fonts"
PHONE = "02-547-0175"

# (v15 시작, 끝, 챕터 이름 또는 None)
PIECES = [
    (0.00, 44.40, "실제 환자 후기 · 원장이 직접 답합니다"),
    (44.47, 46.14, None),        # 안녕하세요 스킨룩스 대표원장입니다
    (78.33, 87.23, "이런 분이 오시면 좋습니다"),
    (104.93, 117.38, None),      # 인터뷰: 3주 지나고 확 좋아졌다
    (117.43, 133.36, None),      # 약을 끊고 싶은 분
    (144.53, 154.70, None),      # 30대 이후 아토피
    (187.69, 197.99, "다른 곳에서 안 나았는데 여기선 낫는 이유"),
    (277.49, 291.86, None),      # 한약, 완전 무자극
    (313.77, 323.43, None),      # 인터뷰: 자극 하나 없이
    (323.48, 334.23, None),      # 혈관 억제 한약재
    (405.68, 426.76, None),      # 먹고 뿌리고 내원 치료
    (445.55, 460.72, "스테로이드는 끊어야 하나요"),
    (539.70, 541.38, "치료 기간은 얼마나 걸리나요", "ab"),  # '걸릴까요?' 끝까지 (소리 골짜기로 옮기면 끝이 잘렸다)
    (592.40, 615.58, None, "a"),  # 사례: 2010.5 → 2010.9 (앞을 소리로 옮기면 '이 환자'의 '이'가 잘렸다)
    (620.84, 628.21, None),      # 빠르면 3개월
    (635.55, 669.38, None, "ab"),  # '그리고 내가 좀 중증이다'부터 사례 2017.2 → 2018.1 '볼 수 있고'까지 (단어 시각으로)
    (682.37, 689.70, None),      # 인터뷰: 한 달쯤부터 계단식
    (750.26, 766.30, "비대면 · 지방 환자"),
    (819.20, 842.69, "치료 성공률 92~95%"),
    (842.74, 859.42, None),      # 인터뷰: 80% 가라앉았다
    (890.76, 915.53, "완치와 재발", "a"),  # '그럼' 앞 (소리로 옮기면 '그럼'이 잘렸다)
    (1015.92, 1076.43, "치료 비용"),
    (1076.43, 1108.52, "책임 지원제"),
    (1305.24, None, None),       # 끝인사 + 전화 번호 끝 화면
]
PHONE_AT = [17, 20]
# 조각 끝에 걸려 반만 들리는 자막 줄은 들리는 말만 남긴다 (SRT만, 화면에 구운 자막은 v15 그대로)
SRT_FIX = {"한 몇 개월 정도 그리고 내가 좀 중증이다라고 하거나": "그리고 내가 좀 중증이다라고 하거나",
           "이 정도까지 좋아진다고 볼 수 있고 이 환자는 그래서": "이 정도까지 좋아진다고 볼 수 있고"}   # 이 조각이 시작할 때 전화 상담 띠 (비대면, 완치·재발)


def pcm(src):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(src), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32)


def snap(x, t, win=0.3, hop=0.01):
    """t 근처 ±win에서 20ms 소리 크기가 가장 작은 곳."""
    sr = 8000
    best, bt = None, t
    for c in np.arange(t - win, t + win + 1e-9, hop):
        i = int(c * sr)
        if i < 80 or i + 80 > len(x):
            continue
        e = float(np.sqrt(np.mean(x[i - 80:i + 80] ** 2)))
        if best is None or e < best - 1e-6 or (abs(e - best) < 1e-6 and abs(c - t) < abs(bt - t)):
            best, bt = e, c
    return round(bt, 2)


def read_srt(p):
    out = []
    for b in Path(p).read_text(encoding="utf-8").strip().split("\n\n"):
        l = b.split("\n")
        a, e = (sum(float(v) * m for v, m in zip(x.replace(",", ".").split(":"), (3600, 60, 1))) for x in l[1].split(" --> "))
        out.append((a, e, "\n".join(l[2:])))
    return out


def ts_srt(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main(src, srt_in, out):
    src, out = Path(src), Path(out)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                               capture_output=True, text=True, check=True).stdout)
    x = pcm(src)
    segs = []
    for k, (a, b, ch, *ex) in enumerate(PIECES):
        ex = ex[0] if ex else ""   # "a"·"b": 그 끝은 단어 시각으로 정한 그대로 (소리 골짜기로 옮기지 않음)
        a2 = 0.0 if a == 0 else (a if "a" in ex else snap(x, a))
        b2 = dur - 0.04 if b is None else (b if "b" in ex else snap(x, b))
        # 프레임 단위로 맞춘다: 조각마다 화면이 소리보다 한 프레임씩 길어져 끝에서 0.2초 밀렸다
        a2, b2 = round(a2 * 30) / 30, round(b2 * 30) / 30
        segs.append((a2, b2, ch))
    # 출력 시각
    t, rows, chapters, starts = 0.0, [], [], []
    for a, b, ch in segs:
        starts.append(t)
        if ch:
            chapters.append((t, ch))
        t += b - a
    total = t
    print(f"핵심판 {total:.2f}초 ({int(total // 60)}:{total % 60:04.1f}), 조각 {len(segs)}")
    for (a, b, _), o in zip(segs, starts):
        print(f"  {o:7.2f}  v15 {a:7.2f}-{b:7.2f}")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        evs = []
        for k in PHONE_AT:
            o = starts[k] + 0.4
            evs.append(f"Dialogue: 8,{subtitles.ts(o)},{subtitles.ts(o + 7)},Hook,,0,0,0,,"
                       "{\\an3\\pos(1868,872)\\fs46\\bord0\\shad0\\fad(200,250)\\3c&H0088B752&\\4a&HFF&}"
                       "{\\p1\\1c&H0088B752&\\an3}m 0 0 l 660 0 660 92 0 92{\\p0}")
            evs.append(f"Dialogue: 9,{subtitles.ts(o)},{subtitles.ts(o + 7)},Hook,,0,0,0,,"
                       "{\\an3\\pos(1840,862)\\fs44\\bord0\\shad0\\fad(200,250)}전화 상담  {\\fs50}" + PHONE)
        st = subtitles.CAPTION_STYLES[subtitles.DEFAULT_CAPTION_STYLE]
        ass = tmp / "over.ass"
        ass.write_text(subtitles.HEADER.format(cap=st["font"], capline=st["line"], big="Pretendard ExtraBold")
                       + "\n".join(evs) + "\n", encoding="utf-8")
        inputs, fc = [], []
        for i, (a, b, _) in enumerate(segs):
            inputs += ["-ss", f"{a:.3f}", "-t", f"{b - a + 0.2:.3f}", "-i", str(src)]
            d = b - a
            nf = round(d * 30)
            fc.append(f"[{i}:v]fps=30,setpts=PTS-STARTPTS,trim=end_frame={nf},tpad=stop_mode=clone:stop={nf},trim=end_frame={nf}[v{i}]")
            fc.append(f"[{i}:a]asetpts=PTS-STARTPTS,atrim=0:{d:.3f},afade=t=in:d=0.02,"
                      f"afade=t=out:st={max(0, d - 0.03):.3f}:d=0.03,apad=whole_dur={d:.3f}[a{i}]")
        fc.append("".join(f"[v{i}][a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[cv][ca]")
        fc.append(f"[cv]ass={ass}:fontsdir={FONTS}[v]")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc),
                        "-map", "[v]", "-map", "[ca]", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)

    # SRT: 조각 안에 들어온 자막을 새 시각으로 (조각 끝을 넘는 줄은 조각 끝에서 자른다)
    n, lines = 0, []
    for a0, b0, txt in read_srt(srt_in):
        for (a, b, _), o in zip(segs, starts):
            mid = (a0 + b0) / 2
            if a - 0.05 <= mid <= b:
                s, e = max(a0, a), min(b0, b)
                if e - s > 0.2:
                    n += 1
                    lines.append(f"{n}\n{ts_srt(o + s - a)} --> {ts_srt(o + e - a)}\n{SRT_FIX.get(txt, txt)}\n")
                break
    out.with_suffix(".srt").write_text("\n".join(lines), encoding="utf-8")
    ch_txt = "\n".join(f"{int(t // 60)}:{int(t % 60):02d} {c}" for t, c in chapters)
    (out.parent / "챕터_핵심판.txt").write_text(ch_txt + "\n", encoding="utf-8")
    print(ch_txt)


if __name__ == "__main__":
    main(*sys.argv[1:4])
