"""정밀 컷: 음절 단위 정렬 결과로 쉼·군말·끄는 말을 잘라 배속까지 입힌 새 원본을 만든다 (2026-12-30 사용자:
'받아쓰기를 더 정밀하게 해서 말 끊어먹는 부분 없애고, 무음과 말 끄는 구간을 더 정밀하게').

편집기는 인식기 낱말 시각으로 클립을 자르고 클립마다 따로 배속을 걸어, 시각이 0.2초 넘게 틀린 곳에서 말끝이 잘리고
긴 쉼은 남았다. 여기서는 소리를 1/48000초 단위로 이어 붙이고(짧은 겹침), 배속은 한 번에 건다. 편집기는 그 뒤에 자르지 않는다.

사용법: precut.py 원본.mp4 a16.wav al.json(align 결과, 군말은 filler) 나올폴더 [배속]
나올폴더에 precut.mov(소리는 무압축), precut.wav, words.json(새 시각), timemap.json([[원본초, 새초], …]), report.json
"""
import json, subprocess, sys, wave
import numpy as np

SR, FPS = 48000, 30
# 남길 쉼(원본 초): 낱말 사이 / 쉼표·절 사이 / 문장 끝
KEEP = {"word": 0.07, "clause": 0.12, "sent": 0.24}
QUIET = 9        # 바닥 잡음 + 이만큼(dB) 아래면 쉼으로 본다
FILLER_V = 15    # 군말 앞뒤 골짜기가 이보다 조용해야 자른다
DRAG_MIN, DRAG_KEEP = 0.40, 0.24   # 한 모음이 이보다 길면 이만큼만 남긴다


def load48(src):
    p = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-vn", "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"],
                       capture_output=True, check=True).stdout
    return np.frombuffer(p, np.int16).reshape(-1, 2).astype(np.float32) / 32768


def env5(x):
    """5ms 간격, 15ms 창 소리 크기 (dB, 바닥=0)."""
    m = x.mean(1)
    h = SR // 200
    c = np.r_[0, np.cumsum(m.astype(np.float64) ** 2)]
    n = len(m) // h
    a = np.maximum(0, np.arange(n) * h - h)
    b = np.minimum(len(m), a + 3 * h)
    e = 10 * np.log10((c[b] - c[a]) / (b - a) + 1e-12)
    return e - np.percentile(e, 8)


def best_join(m, a, b, look):
    """끄는 모음 속 [a,b]를 뺄 때 앞뒤 파형이 가장 비슷하게 이어지는 b를 찾는다 (음 높이 주기에 맞춤)."""
    n = int(0.02 * SR)
    ref = m[a - n:a + n]
    best = (-9, b)
    for k in range(b - look, b + look, 6):
        y = m[k - n:k + n]
        if len(y) < 2 * n:
            break
        r = float((ref * y).sum() / (np.sqrt((ref ** 2).sum() * (y ** 2).sum()) + 1e-9))
        best = max(best, (r, k))
    return best


def main():
    src, _, alf, out = sys.argv[1:5]
    rate = float(sys.argv[5]) if len(sys.argv) > 5 else 1.25
    x = load48(src)
    m = x.mean(1)
    e = env5(x)
    W = json.load(open(alf, encoding="utf-8"))
    holes, fast, rep = [], [], {"pause": 0, "drag": 0, "fast": 0, "filler": 0, "list": []}
    W = [w for w in W if w["syl"]]
    # 0) 군말: 앞뒤 소리 골짜기를 찾아 그 사이를 조용한 곳으로 친다 (쉼과 한 덩이로 빠진다). 골짜기가 없으면 두고 자막에서만 뺀다
    fillers, keepw = [], []

    def valley(t, lo, hi):
        k0, k1 = int((t - lo) * 200), int((t + hi) * 200)
        k = k0 + int(np.argmin(e[k0:k1]))
        return k / 200, float(e[k])
    i = 0
    while i < len(W):
        if not W[i].get("filler"):
            keepw.append(W[i])
            i += 1
            continue
        j = i
        while W[j].get("filler"):
            j += 1
        prev = W[i - 1]["syl"][-1]
        va, la = valley(W[i]["syl"][0][0], min(0.25, W[i]["syl"][0][0] - prev[0] - 0.08), 0.03)
        vb, lb = valley(W[j]["syl"][0][0], min(0.3, W[j]["syl"][0][0] - W[j - 1]["syl"][-1][0] - 0.03), 0.02)
        # 한쪽이 확실히 조용하면 다른 쪽은 울림소리 첫머리(ㅁ·ㅇ)에서 이어도 티가 안 난다
        ok = min(la, lb) < FILLER_V and max(la, lb) <= 20 and la + lb < 27 and vb > va + 0.05
        name = " ".join(w["w"] for w in W[i:j])
        rep["list"].append(["군말 뺌" if ok else "군말 둠", name, round(va, 2), round(vb, 2), round(la), round(lb)])
        if ok:
            fillers.append([va, vb])
            e[int(va * 200):int(vb * 200) + 1] = -20
            rep["filler"] += 1
        i = j
    W = keepw

    def filler_in(a, b):
        return [f for f in fillers if f[0] < b and a < f[1]]
    # 1) 쉼: 앞 낱말 마지막 음절 시작 ~ 뒤 낱말 첫 음절 시작 사이의 조용한 덩이를 줄인다
    marks = []   # 모든 음절 (시작, 다음 음절 시작, 끝 종류)
    syl = [(s, w, k == len(w["syl"]) - 1) for w in W for k, s in enumerate(w["syl"])]
    for i, (s, w, last) in enumerate(syl):
        a = s[0]
        b = syl[i + 1][0][0] if i + 1 < len(syl) else len(m) / SR
        t = w["w"][-1]
        kind = ("sent" if t in ".?!" or w.get("sent") else "clause" if t == "," or w.get("clause") else "word") if last else "in"
        marks.append((a, b, kind))
        i0, i1 = int((a + 0.02) * 200), min(len(e), int(b * 200) + 4)
        runs, r = [], None
        for k in range(i0, i1 + 1):
            q = k < i1 and e[k] < QUIET
            if q and r is None:
                r = k
            if not q and r is not None:
                if k - r >= 8:
                    runs.append([r / 200, k / 200])
                r = None
        if not runs:
            continue
        if len(runs) > 1 and last:
            # 쉼 사이에 낀 숨·쩝 소리: 말이 아니면(작고, 정렬 모델이 글자를 못 찾음) 앞뒤 쉼과 한 덩이로 뺀다
            j = [runs[0]]
            for r2 in runs[1:]:
                p, q = int(j[-1][1] * 200), int(r2[0] * 200)
                breath = q > p and e[p:q].max() < 20 and not any(z - 0.02 < r2[0] and j[-1][1] < z + 0.02 for z in w.get("extra", []))
                if breath:
                    j[-1][1] = r2[1]
                else:
                    j.append(r2)
            runs = j
        for p, q in runs:
            keep = KEEP["word"] if kind == "in" else KEEP[kind]
            if kind == "in" and q - p < 0.16:   # 낱말 안의 짧은 닿소리 막힘(ㄱㄷㅂ·된소리)은 말의 일부다
                continue
            f2 = filler_in(p, q)
            if q - p <= keep + 0.03 and not f2:
                continue
            c0, c1 = p + keep * 0.6, q - keep * 0.4
            if f2:   # 군말 앞뒤 쉼이 짧아도 군말은 남지 않게
                c0, c1 = min(c0, f2[0][0]), max(c1, f2[-1][1])
            holes.append([c0, c1, "pause"])
            rep["pause"] += 1
    # 2) 끄는 말: 한 음절이 고르게 큰 소리로 길게 이어지면 가운데를 음 높이 주기에 맞춰 뺀다
    for (a, b, kind), (s, w, last) in zip(marks, syl):
        i0, i1 = int((a + 0.03) * 200), min(len(e), int(b * 200) - 4)
        k = i0
        while k < i1 and e[k] >= QUIET + 3:
            k += 1
        end = k / 200
        if end - a < DRAG_MIN + 0.03:
            continue
        if any(a + 0.05 < z < end - 0.03 for z in w.get("extra", [])):
            continue   # 받아쓰기에 없는 다른 말이 섞여 있다: 끄는 말이 아니다
        cut = end - a - DRAG_KEEP - 0.03
        c0 = a + 0.03 + DRAG_KEEP * 0.55
        r, bj = best_join(m, int(c0 * SR), int((c0 + cut) * SR), int(0.012 * SR))
        # 잘 안 맞으면 조금씩 덜 자르며 가장 비슷한 자리를 찾는다
        for d in np.arange(0.02, min(0.16, max(0.03, cut - 0.08)), 0.02):
            r2, b2 = best_join(m, int(c0 * SR), int((c0 + cut - d) * SR), int(0.012 * SR))
            if r2 > r + 0.03:
                r, bj = r2, b2
        if r < 0.6 or bj / SR - c0 < 0.06:
            # 이어 붙일 자리가 없으면 그 음절만 빠르게 (최대 2배): 말은 그대로 두고 늘어진 길이만 줄인다
            p, q = a + 0.06, end - 0.03
            f = min(2.0, (q - p) / max(0.12, DRAG_KEEP - 0.04))
            if f > 1.25:
                fast.append([p, q, round(f, 2)])
                rep["fast"] += 1
                rep["list"].append(["끈 말 빠르게", w["w"], round(a, 2), round(end - a, 2), round(f, 2)])
            continue
        holes.append([c0, bj / SR, "drag"])
        rep["drag"] += 1
        rep["list"].append(["끈 말", w["w"], round(a, 2), round(end - a, 2), round(bj / SR - c0, 2), round(r, 2)])
    first = max(0.0, syl[0][0][0] - 0.08)
    holes.append([0.0, first, "pause"])
    holes.sort()
    mg = []
    for h in holes:
        if mg and h[0] <= mg[-1][1] + 0.02:
            mg[-1][1] = max(mg[-1][1], h[1])
        else:
            mg.append(list(h))
    # 이어 붙이기: 8ms(쉼)·12ms(끈 말) 겹쳐 잇는다. 겹친 만큼 소리가 줄지 않게 뒤 조각을 겹침 길이만큼 앞에서 시작한다
    segs, t = [], 0       # [시작, 끝, 앞 조각과 이어지는 종류, 빠르기]
    prev = "start"
    for h in mg + [[len(m) / SR, len(m) / SR, "end"]]:
        a, b = int(h[0] * SR), int(h[1] * SR)
        for p, q, f in sorted(fast):
            p, q = max(t, int(p * SR)), min(a, int(q * SR))
            if q - p < 0.1 * SR:
                continue
            if p > t:
                segs.append([t, p, prev, 1.0])
            segs.append([p, q, "fast", f])
            t, prev = q, "fast"
        if a > t:
            segs.append([t, a, prev, 1.0])
        t, prev = b, h[2]

    def tempo(z, f):
        o = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", f"atempo={f}",
                            "-f", "f32le", "-"], input=z.astype("<f4").tobytes(), capture_output=True, check=True).stdout
        return np.frombuffer(o, "<f4").reshape(-1, 2).copy()
    parts, tm, pos = [], [], 0
    for i, (a, b, k, sp) in enumerate(segs):
        y = x[a:b].copy() if sp == 1.0 else tempo(x[a:b], sp)
        if i:
            f = 576 if k in ("drag", "fast") else 384
            f = min(f, a, len(y), len(parts[-1]))
            pre = x[a - f:a] * np.linspace(0, 1, f)[:, None]
            parts[-1][-f:] = parts[-1][-f:] * np.linspace(1, 0, f)[:, None] + pre
        tm += [[a / SR, pos / SR / rate], [b / SR, (pos + len(y)) / SR / rate]]
        pos += len(y)
        parts.append(y)
    y = np.concatenate(parts)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", f"atempo={rate}",
                    "-c:a", "pcm_s16le", out + "/precut.wav"], input=y.astype("<f4").tobytes(), check=True)
    T = pos / SR / rate
    xs, ys = np.array([p[1] for p in tm]), np.array([p[0] for p in tm])
    fr = np.interp(np.arange(int(T * FPS)) / FPS + 1e-4, xs, ys)
    json.dump([round(float(v), 4) for v in fr], open(out + "/frames.json", "w"))
    json.dump(tm, open(out + "/timemap.json", "w"))
    M = lambda t: float(np.interp(t, ys, xs))
    nw = [dict(w=w["w"], s=round(M(w["syl"][0][0]), 3), e=0) for w in W]
    for i, w in enumerate(W):
        z = w["syl"][-1]
        nx = nw[i + 1]["s"] if i + 1 < len(nw) else T
        nw[i]["e"] = round(max(nw[i]["s"] + 0.04, nx), 3)   # 쉼은 이미 줄였으니 낱말 끝을 다음 낱말 앞까지로 둔다
    for a, b in zip(nw, nw[1:]):
        if a["w"][-1] in ".?!":
            a["e"] = round(max(a["s"] + 0.04, a["e"] - 0.05), 3)
    json.dump(nw, open(out + "/words.json", "w"), ensure_ascii=False)
    rep["길이"] = [round(len(m) / SR, 1), round(pos / SR, 1), round(T, 1)]
    json.dump(rep, open(out + "/report.json", "w"), ensure_ascii=False)
    if "--audio" not in sys.argv:
        fi = [int(v * FPS + 1e-3) for v in fr]
        want = {}
        for f in fi:
            want[f] = want.get(f, 0) + 1
        W0, H0 = 1920, 1080
        dec = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-r", str(FPS), "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"],
                               stdout=subprocess.PIPE, bufsize=10 ** 8)
        enc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W0}x{H0}",
                                "-r", str(FPS), "-i", "-", "-i", out + "/precut.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
                                "-g", "30", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                                "-c:a", "pcm_s16le", "-shortest", out + "/precut.mov"], stdin=subprocess.PIPE)
        n, size, last = 0, W0 * H0 * 3 // 2, max(fi)
        while n <= last:
            buf = dec.stdout.read(size)
            if len(buf) < size:
                break
            for _ in range(want.get(n, 0)):
                enc.stdin.write(buf)
            n += 1
        dec.kill()
        enc.stdin.close()
        enc.wait()
    print(rep["길이"], {k: rep[k] for k in ("pause", "drag", "fast", "filler")})
    print(*rep["list"], sep="\n")


main()
