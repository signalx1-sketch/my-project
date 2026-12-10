"""문장별 높이 검사 — 생성본마다 문장별 높이(중앙값 Hz)/말 속도(글자/초)/문장 안 최대 공백을 한 줄로.

  python story_anim/line_check.py data/story/<이름>/script.txt data/story/<이름>/takes_*/take*.mp3

전체 평균 높이는 비슷해도 문장끼리 6~7반음씩 오르내리면 "음성이 이상하다"는 평을 받음 (2026-12-10 벽지 편).
문장 사이 높이가 고르게 이어지는 생성본을 고를 것.
"""
import json, sys, librosa, numpy as np
lines = [l.replace("⏸", "").strip() for l in open(sys.argv[1]).read().strip().split("\n")]
for mp3 in sys.argv[2:]:
    a = json.load(open(mp3[:-4] + ".json")); al = a.get("alignment", a)
    ch, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    y, sr = librosa.load(mp3, sr=16000)
    f0, vf, _ = librosa.pyin(y, fmin=70, fmax=300, sr=sr, frame_length=1024, hop_length=160)
    text = "".join(ch); pos = 0; out = []
    for l in lines:
        i = text.find(l[:6], pos); j = i + len(l); pos = j
        t0, t1 = st[i], en[j - 1]
        seg = f0[int(t0 * 100):int(t1 * 100)]; seg = seg[~np.isnan(seg)]
        med = np.median(seg) if len(seg) else 0
        gaps = [st[k + 1] - en[k - 1] for k in range(i + 1, j - 1) if ch[k] == " "]
        out.append(f"{med:4.0f}/{len(l.replace(' ',''))/(t1-t0):4.1f}/{max(gaps or [0]):.2f}")
    print(mp3.split("/")[-2][-1] + mp3.split("/")[-1][4], " ".join(out))
