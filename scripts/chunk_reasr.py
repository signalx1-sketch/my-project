"""가편 없는 원본에서 다시 말한 곳을 찾으려고 무음마다 끊어 조각별로 다시 인식한다 (2026-12-11).

전체 인식은 두 번 말한 테이크를 한 낱말로 합쳐 버린다 (CLAUDE.md '컷'). 소리 크기로 무음(-35dB, 0.25초)을 찾아
그 사이 조각마다 따로 인식하면 앞 테이크·씹힌 말·군말이 조각으로 드러난다.

사용법: python3 scripts/chunk_reasr.py 원본.mp4 결과.tsv [--db -35] [--min-sil 0.25]
결과: 조각마다 '시작<TAB>끝<TAB>길이<TAB>인식 글자' 한 줄. 길이 0.4초 미만 조각은 숨·입소리일 때가 많다.
"""
import argparse
import re
import subprocess

import numpy as np


def silences(path, db, min_sil):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af", f"silencedetect=n={db}dB:d={min_sil}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    return list(zip(st, en))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--db", type=float, default=-35)
    ap.add_argument("--min-sil", type=float, default=0.25)
    ap.add_argument("--model", default="large-v3-turbo")
    a = ap.parse_args()

    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         check=True, capture_output=True).stdout
    audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    dur = len(audio) / 16000
    sil = silences(a.video, a.db, a.min_sil)
    chunks, t = [], 0.0
    for s, e in sil:
        if s - t > 0.08:
            chunks.append((t, s))
        t = e
    if dur - t > 0.08:
        chunks.append((t, dur))

    from faster_whisper import WhisperModel
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    with open(a.out, "w", encoding="utf-8") as fp:
        for s, e in chunks:
            seg = audio[int(max(0, s - 0.05) * 16000):int((e + 0.05) * 16000)]
            segs, _ = model.transcribe(seg, language="ko", condition_on_previous_text=False, vad_filter=False)
            text = " ".join(x.text.strip() for x in segs).strip()
            line = f"{s:.2f}\t{e:.2f}\t{e - s:.2f}\t{text}"
            print(line, flush=True)
            fp.write(line + "\n")


if __name__ == "__main__":
    main()
