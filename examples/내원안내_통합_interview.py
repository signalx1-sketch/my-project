"""내원안내 통합: 원본 v2에서 원장님이 틀어 준 환자 인터뷰(작은 세로 화면) 구간을 인터뷰 유튜브본 화면으로 꽉 채운다.

소리는 combined 그대로 두고, 화면만 인터뷰 유튜브본(드라이브 19XqCAphmmkyGLLGVUF0RVliawvjf6SUf, bGKZDQ6Cs1I '10년된 지루성 한달')을
낱말 시각으로 맞춰 늘이고 줄여 얹는다. 원본은 편집·배속이 달라 소리 상관으로는 못 맞추고, 두 음성 인식의 낱말을 difflib로 짝지어
짝 사이 구간마다 재생 속도를 맞춘다. 유튜브본 아래 구워진 자막 띠와 왼쪽 위 'PREVIEW' 글씨는 잘라낸다 (1582x890, x 169부터).

  python examples/내원안내_통합_interview.py combined.mp4 combined_words.json iv.mp4 iv_words.json 시작초 끝초 출력.mp4
"""
import difflib
import json
import re
import subprocess
import sys

CROP = "crop=1582:890:169:0,scale=1280:720:flags=lanczos,setsar=1"


def norm(w):
    return re.sub(r"[^가-힣a-z0-9]", "", w.lower())


def anchors(cw, iw):
    a = [norm(w["w"]) for w in cw]
    b = [norm(w["w"]) for w in iw]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    pts = []
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            c, v = cw[blk.a + k], iw[blk.b + k]
            if a[blk.a + k]:
                pts.append((c["s"], v["s"]))
    out = []
    for c, v in pts:  # 앞뒤로 계속 커지는 짝만, 속도 0.6~1.7배 안
        if out and (c <= out[-1][0] + 0.15 or v <= out[-1][1] + 0.15):
            continue
        if out and not 0.6 <= (v - out[-1][1]) / (c - out[-1][0]) <= 1.7:
            continue
        out.append((c, v))
    return out


def main(comb, cwj, iv, iwj, t0, t1, out):
    t0, t1 = float(t0), float(t1)
    cw = [w for w in json.load(open(cwj)) if t0 - 0.05 <= w["s"] < t1]
    iw = json.load(open(iwj))
    pts = anchors(cw, iw)
    if len(pts) < 4:
        sys.exit(f"짝지은 낱말이 {len(pts)}개뿐이라 맞출 수 없다")
    print(f"  짝 {len(pts)}개: 첫 {pts[0]}, 끝 {pts[-1]}")
    # 양 끝은 같은 속도로 늘린다
    c0, v0 = pts[0]
    pts = [(t0, max(0.0, v0 - (c0 - t0)))] + pts
    cl, vl = pts[-1]
    pts.append((t1, vl + (t1 - cl)))
    chains, labels = [], []
    for k in range(len(pts) - 1):
        (ca, va), (cb, vb) = pts[k], pts[k + 1]
        r = (cb - ca) / max(0.05, vb - va)
        chains.append(f"[0:v]trim=start={va:.3f}:end={vb:.3f},setpts=(PTS-STARTPTS)*{r:.4f},{CROP},fps=30[s{k}]")
        labels.append(f"[s{k}]")
    fc = ";".join(chains) + ";" + "".join(labels) + f"concat=n={len(labels)}:v=1:a=0[w]"
    warp = out + ".warp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", iv, "-filter_complex", fc, "-map", "[w]", "-t", f"{t1 - t0:.3f}",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-pix_fmt", "yuv420p", warp], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", comb, "-i", warp, "-filter_complex",
                    f"[1:v]setpts=PTS-STARTPTS+{t0:.3f}/TB[iv];[0:v][iv]overlay=0:0:eof_action=pass:enable='between(t,{t0:.3f},{t1:.3f})'[v]",
                    "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", out], check=True)
    print("→", out)


if __name__ == "__main__":
    main(*sys.argv[1:8])
