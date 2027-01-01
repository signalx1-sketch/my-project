"""롱폼 낭독: 쉼 표시 없이 여러 번 읽히고, 문장마다 말끝이 자연스러운 것을 골라 잇는다 (2026-12-28 코메닥 롱폼03 v5).

<break> 쉼 표시를 넣으면 문장마다 '말을 다 끝낸' 것처럼 읽어 끝이 푹 꺼지고 갈라지고 늘어진다 (사용자: '말투 끝이 왜 이렇게 이상해').
그래서 문단 + 다음 문단 첫 문장을 이어서 읽히고(문단 끝도 덜 처진다), 무음 자리에서 문장으로 나눠 고른 뒤 쉼을 따로 넣는다.

  python3 scripts/tts_sentences.py script.txt 작업폴더 [--takes 6] [--force 고름.json]
  → 작업폴더/tts/pNN.wav (이미 있으면 건너뜀). 이어서 scripts/tts_episode.py script.txt 작업폴더 --calm 이 raw.mp4로 묶는다.
고름.json 예: {"3.9": "p03_2"} (문단 3의 9번째 문장은 p03_2 테이크로). 물음표가 붙거나 대본과 다르게 들린 문장은 벌점을 받는다.
다 만든 뒤 문단마다 받아쓰기로 대본과 맞추고, 사용자에게 초반 1분을 먼저 들려준다.
"""
import argparse, collections, json, os, pickle, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import librosa
import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tts_voice  # noqa: E402

SR = 44100
PAUSE = [.36, .30, .34, .42, .32, .36, .30, .40]  # 문장 사이 쉼(초). 똑같으면 기계처럼 들려 조금씩 다르게
F0_LOW, F0_HIGH = 118, 178
sents = lambda p: re.split(r"(?<=[.?!]) +", p)  # noqa: E731
norm = lambda s: re.sub(r"[^가-힣0-9]", "", s)  # noqa: E731


def make(a):
    f, text = a
    if not os.path.exists(f):
        tts_voice.tts(text, f, eq=False, vs=tts_voice.CALM)


def asr(files):
    from faster_whisper import WhisperModel
    m = WhisperModel("large-v3-turbo", compute_type="int8", cpu_threads=2)
    return {f: [(w.word.strip(), w.start, w.end) for s in m.transcribe(librosa.load(f, sr=16000)[0], language="ko", beam_size=2,
            word_timestamps=True)[0] for w in s.words] for f in files}


def cut(a):
    """테이크를 문장으로 나누고 말끝을 잰다. a 시작, e 말끝, q 가장 조용한 곳, on 다음 소리, fry 갈라지거나 푹 꺼진 비율, wl 끝 낱말 음절 길이."""
    f, ws, S = a
    y = librosa.load(f, sr=16000)[0]
    db = 20 * np.log10(librosa.feature.rms(y=y, frame_length=400, hop_length=160)[0] * 32768 + 1)
    ref, res, i, a0 = np.percentile(db, 85), [], 0, 0
    for s in S:
        last = norm(s.split()[-1])
        c = sum(norm(w).endswith(last[-3:]) for w in s.split()) - 1  # 끝 낱말이 문장 안에 또 나오면 그만큼 건너뛴다 ('~건가, ~건가')
        m = [j for j in range(i, min(len(ws), i + len(s.split()) * 2)) if norm(ws[j][0]).endswith(last[-3:])]
        m = [j for j in m[c:] if j - i >= int(len(s.split()) * .45)] or [j for j in range(i, len(ws)) if norm(ws[j][0]).endswith(last[-3:]) and j - i >= int(len(s.split()) * .45)]
        j = m[0] if m else None
        if j is None:
            break
        nx = ws[j + 1][1] if j + 1 < len(ws) else len(y) / 16000
        lo, hi = int((ws[j][2] - .15) * 100), min(len(db) - 1, int((nx + .2) * 100))
        e = q = on = lo + int(np.argmin(db[lo:hi]))
        while e > 0 and db[e] < ref - 30: e -= 1
        while on < len(db) - 1 and db[on + 1] < ref - 30: on += 1
        f0 = librosa.pyin(y[int(a0 * 100) * 160:(e + 1) * 160], fmin=60, fmax=350, sr=16000, frame_length=1024, hop_length=160)[0]
        med = float(np.nanmedian(f0[:-35])); t = 12 * np.log2(f0[-30:] / med)
        res.append(dict(a=a0, e=(e + 1) / 100, q=q / 100, on=on / 100, depth=float(ref - db[q]), med=med, fry=float(np.mean(~np.isfinite(t) | (t < -9))),
                        wl=(e / 100 - ws[j][1]) / len(last), txt=norm("".join(w[0] for w in ws[i:j + 1])), ask=ws[j][0].endswith("?") and s[-1] != "?"))
        a0, i = q / 100, j + 1
    return f, res


def choose(T, n):
    """문장마다 점수가 가장 낮은 테이크. 테이크를 바꾸는 자리는 무음이 깊고 높이가 비슷해야 한다."""
    maj = [collections.Counter(T[t][k]["txt"] for t in T).most_common(1)[0][0] for k in range(n)]
    def cost(t, k):
        x = T[t][k]
        return (x["fry"] + max(0, x["wl"] - .12) * 8 + 2 * (x["txt"] != maj[k]) + x["ask"]
                + .15 * max(0, 12 * np.log2(F0_LOW / x["med"]), 12 * np.log2(x["med"] / F0_HIGH)))
    def switch(u, t, k):
        if u == t: return 0
        p, c = T[u][k - 1], T[t][k]
        return .12 + .12 * max(0, abs(12 * np.log2(p["med"] / c["med"])) - 2) + 9 * (min(p["depth"], T[t][k - 1]["depth"]) < 30)
    best = {t: (cost(t, 0), [t]) for t in T}
    for k in range(1, n):
        m = {t: min(((best[u][0] + switch(u, t, k), best[u][1]) for u in T), key=lambda z: z[0]) for t in T}
        best = {t: (m[t][0] + cost(t, k), m[t][1] + [t]) for t in T}
    return min(best.values(), key=lambda z: z[0])[1]


def join(T, L, out):
    parts = []
    for k, t in enumerate(L):
        x = T[t][k]; y = librosa.load(t, sr=SR)[0]
        s = y[int(max(0, x["a"] - .02) * SR):int(min(x["e"] + .07, max(x["on"], x["e"])) * SR)].copy()
        a, b = int(.008 * SR), int(.03 * SR)
        s[:a] *= np.linspace(0, 1, a); s[-b:] *= np.linspace(1, 0, b)
        s *= np.clip(.09 / np.sqrt((s[np.abs(s) > .01] ** 2).mean()), .7, 1.4)
        parts += [s, np.zeros(int((PAUSE[k % 8] if k < len(L) - 1 else .12) * SR))]
    tmp = out[:-4] + ".tmp.wav"
    sf.write(tmp, np.concatenate(parts), SR)
    r = subprocess.run(["ffmpeg", "-nostdin", "-i", tmp, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    gain = -19 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", tmp, "-af", f"volume={gain}dB,alimiter=limit=0.95:level=false",
                    "-ar", str(SR), "-ac", "1", out], check=True)
    os.remove(tmp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("work"); ap.add_argument("--takes", type=int, default=6); ap.add_argument("--force")
    a = ap.parse_args()
    P = [l.strip() for l in open(a.script, encoding="utf-8") if l.strip() and l[0] != "#"]
    d, td = os.path.join(a.work, "tts"), os.path.join(a.work, "takes")
    os.makedirs(d, exist_ok=True); os.makedirs(td, exist_ok=True)
    todo = [k for k in range(len(P)) if not os.path.exists(f"{d}/p{k:02d}.wav")]
    text = lambda k: P[k] + (" " + sents(P[k + 1])[0] if k + 1 < len(P) else "")  # noqa: E731
    F = {k: [f"{td}/p{k:02d}_{i}.wav" for i in range(a.takes)] for k in todo}
    with ThreadPoolExecutor(4) as e:
        list(e.map(make, [(f, text(k)) for k in todo for f in F[k]]))
    pk = os.path.join(td, "asr.pkl")
    A = pickle.load(open(pk, "rb")) if os.path.exists(pk) else {}
    new = [f for k in todo for f in F[k] if f not in A]
    if new:
        with ProcessPoolExecutor(2) as e:
            for r in e.map(asr, [new[::2], new[1::2]]): A.update(r)
        pickle.dump(A, open(pk, "wb"))
    with ProcessPoolExecutor(4) as e:
        R = dict(e.map(cut, [(f, A[f], sents(P[k])) for k in todo for f in F[k]]))
    force = json.load(open(a.force)) if a.force else {}
    for k in todo:
        S = sents(P[k]); T = {f: R[f] for f in F[k] if len(R[f]) == len(S)}
        if not T:
            raise SystemExit(f"문단 {k}: 문장으로 나눌 수 있는 테이크가 없다. --takes를 늘린다")
        L = [f"{td}/{force[f'{k}.{i}']}.wav" if f"{k}.{i}" in force else t for i, t in enumerate(choose(T, len(S)))]
        join(T, L, f"{d}/p{k:02d}.wav")
        for i, t in enumerate(L):
            x = T[t][i]
            print(f"{k}.{i} {os.path.basename(t)[:-4]} {x['med']:.0f}Hz 갈라짐 {x['fry']:.2f} 끝음절 {x['wl']:.2f}초{' 물음처럼 올라감' if x['ask'] else ''} {x['txt']}")


if __name__ == "__main__":
    main()
