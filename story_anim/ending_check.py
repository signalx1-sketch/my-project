"""마지막 문장 억양 확인: 생성본마다 '영상 보내 주세요' 구간의 높이 흐름(반음, 그 생성본 중앙값 기준)을 찍음.

  python story_anim/ending_check.py data/story/<이름>/takes_*/take*.mp3

끝말("주세요")이 앞말("보내")보다 낮게 내려앉아야 자연스러움. 끝에서 다시 올라가면(예: -4 → -1)
"억양이 이상하다"는 피드백을 받음 (2026-12-08 기미 편).
"""
import json
import sys

import librosa
import numpy as np

for f in sys.argv[1:]:
    a = json.load(open(f.replace(".mp3", ".json")))
    ch, st, en = a["characters"], a["character_start_times_seconds"], a["character_end_times_seconds"]
    txt = "".join(ch).rstrip()
    i = txt.rindex("\n") + 1
    y, sr = librosa.load(f, sr=22050)
    f0 = librosa.yin(y, fmin=80, fmax=320, sr=sr, frame_length=1024, hop_length=256)
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=256)[0][: len(f0)]
    t = librosa.times_like(f0, sr=sr, hop_length=256)
    ok = rms > np.percentile(rms, 40)
    s = 12 * np.log2(f0 / np.median(f0[ok]))
    m = (t >= st[max(i, len(txt) - 12)]) & (t < en[len(txt) - 1] + .05)
    seq = [f"{round(v):+d}" if o and abs(v) < 8 else "." for v, o in zip(s[m], ok[m])]
    print(f, " ".join(seq[::2]))
