"""내원안내 통합: 원본 v2에서 원장님이 틀어 준 환자 인터뷰(작은 세로 화면) 구간을 인터뷰 유튜브본 화면으로 꽉 채운다.

소리는 combined 그대로 두고, 화면만 인터뷰 유튜브본(드라이브 19XqCAphmmkyGLLGVUF0RVliawvjf6SUf, bGKZDQ6Cs1I '10년된 지루성 한달')을
낱말 시각으로 맞춰 늘이고 줄여 얹는다. 원본은 편집·배속이 달라 소리 상관으로는 못 맞추고, 두 음성 인식의 낱말을 difflib로 짝지어
짝 사이 구간마다 재생 속도를 맞춘다. 유튜브본 아래 구워진 자막 띠와 왼쪽 위 'PREVIEW' 글씨는 잘라낸다 (1422x800, x 249부터: 강조 글씨가 자막 띠보다 위에도 뜬다).

  python examples/내원안내_통합_interview.py combined.mp4 combined_words.json iv.mp4 iv_words.json 시작초 끝초 출력.mp4
"""
import difflib
import os
import json
import re
import subprocess
import sys

CROP = "crop=1422:800:249:0,scale=1280:720:flags=lanczos,setsar=1"


def norm(w):
    return re.sub(r"[^가-힣a-z0-9]", "", w.lower())


SKIP_HEAD = 32.5  # 유튜브본 앞 32초는 미리보기 몽타주라 짝짓지 않는다


def runs(cw, iw):
    """원본 인터뷰는 본편 여러 곳을 이어 붙인 것이다. 낱말 짝을 (원본 시각, 유튜브본 시각)으로 모으고,
    시각 차가 거의 같은 짝끼리 한 조각으로 묶는다 → [(원본 시작, 원본 끝, 시각 차)]."""
    iw = [w for w in iw if w["s"] >= SKIP_HEAD]
    a = [norm(w["w"]) for w in cw]
    b = [norm(w["w"]) for w in iw]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    pts = [(cw[blk.a + k]["s"], cw[blk.a + k]["e"], iw[blk.b + k]["s"])
           for blk in sm.get_matching_blocks() if blk.size >= 2 for k in range(blk.size) if a[blk.a + k]]
    out = []
    for cs, ce, v in pts:
        off = v - cs
        if out and abs(off - out[-1][2]) < 1.6:  # 원본 인터뷰는 1~2초마다 쉼을 잘라 낸 편집본
            out[-1][1] = ce
            out[-1][3].append(off)
        else:
            out.append([cs, ce, off, [off]])
    return [(r[0], r[1], sorted(r[3])[len(r[3]) // 2]) for r in out if len(r[3]) >= 2]


def main(comb, cwj, iv, iwj, t0, t1, out):
    t0, t1 = float(t0), float(t1)
    cw = [w for w in json.load(open(cwj)) if t0 - 0.05 <= w["s"] < t1]
    iw = json.load(open(iwj))
    rs = runs(cw, iw)
    if not rs:
        sys.exit("짝지은 조각이 없다")
    for r in rs:
        print(f"  원본 {r[0]:.1f}-{r[1]:.1f} → 유튜브본 {r[0] + r[2]:.1f}")
    # 조각 사이 빈틈은 가운데에서 나눠 앞뒤 조각을 늘린다. 양 끝은 t0·t1까지
    bounds = [t0] + [(rs[k][1] + rs[k + 1][0]) / 2 for k in range(len(rs) - 1)] + [t1]
    # 조각마다 따로 잘라 잇는다 (한 필터에서 trim을 수십 개 쓰면 원본을 통째로 붙잡고 있어 메모리가 모자란다)
    warp = out + ".warp.mp4"
    pieces = []
    for k, (_, _, off) in enumerate(rs):
        a, b = bounds[k], bounds[k + 1]
        p = f"{out}.p{k:02d}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, a + off):.3f}", "-i", iv, "-t", f"{b - a:.3f}",
                        "-vf", CROP + ",fps=30", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15",
                        "-pix_fmt", "yuv420p", p], check=True)
        pieces.append(p)
    lst = out + ".list.txt"
    with open(lst, "w") as f:
        f.write("".join(f"file '{p}'\n" for p in pieces))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", warp], check=True)
    for p in pieces + [lst]:
        os.remove(p)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", comb, "-i", warp, "-filter_complex",
                    f"[1:v]setpts=PTS-STARTPTS+{t0:.3f}/TB[iv];[0:v][iv]overlay=0:0:eof_action=pass:enable='between(t,{t0:.3f},{t1:.3f})'[v]",
                    "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", out], check=True)
    print("→", out)


if __name__ == "__main__":
    main(*sys.argv[1:8])
