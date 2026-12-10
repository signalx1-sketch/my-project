"""일레븐랩스 내레이션 생성.

  python story_anim/tts.py data/story/<이름>              ← 기본: 2차본 방식 (대본 전체를 한 번에, V2_SETTINGS, 3번 중 높이 가장 가까운 것)
  python story_anim/tts.py data/story/<이름> --sentences  ← 문장별 생성 (3~7차본에서 쓴 방식, 아래 설명은 이 방식 기준)
→ <dir>/narration.wav(보정·가공 없는 원음) + alignment.json(글자별 시각, 문장 사이 "\n") + takes/ 후보들

설정은 사용자가 확정한 값 (브랜치 claude/video-editor-dev-bxjigr 의 docs/TTS_원장님목소리.md):
multilingual_v2, stability 0.7, similarity 1.0, style 0, speaker boost, 앞뒤 문장(previous_text/next_text).
speed 1.1 (2026-12-04 사용자 확정: 1.0 느림, 1.2는 해 봤다가 다시 1.1). 문장 사이 쉼은 짧게, 특히 첫 문장 뒤는 아주 짧게(이탈 지점).
한 번에 대본 전체를 만들면 앞부분이 125Hz대로 처지는 일이 있어 문장 단위로 만들고 고른다.
먹먹함 보정 EQ(DEMUFFLE_EQ)는 쇼츠에서는 걸지 않는다: with-timestamps 원음이 이미 실제 녹음과 대역이 같음
(voice_check.py로 확인, EQ를 걸면 3~4kHz가 5dB 쨍해짐). 다른 용도로 쓸 때도 voice_check.py로 재 보고 정할 것.
"""
import argparse
import base64
import json
import subprocess
import urllib.request
from pathlib import Path

VOICE = "Cztc2D2ngONkUIli32BE"     # 전문 클론 "내 음성"
# 원장님 실제 녹음(학습 샘플 3개, 각 90초)을 median_pitch(pyin)로 잰 값: 142·148·156Hz.
# (다른 세션 분석 도구로는 같은 목소리가 약 182Hz로 나옴 — 재는 방법이 달라 숫자만 다름)
TARGET_HZ = 149.0
SETTINGS = {"stability": 0.7, "similarity_boost": 1.0, "style": 0.0, "use_speaker_boost": True, "speed": 1.1}
DEMUFFLE_EQ = ("equalizer=f=3500:width_type=o:w=1:g=4.5,equalizer=f=9000:width_type=o:w=1.2:g=2.5,"
               "equalizer=f=800:width_type=o:w=1:g=-1.5,equalizer=f=16000:width_type=o:w=1:g=-2")
GAP = 0.3             # 문장 사이 쉼 (2026-12-04 사용자: 0.4→0.3)
TOL = 8.0             # 목표 높이에서 이만큼(Hz) 안에 들면 그만 생성 (최소 MIN_TAKES번)
MIN_TAKES, MAX_TAKES = 2, 10
FIRST_GAP = 0.1      # 첫 문장 뒤 쉼 — 길면 여기서 쇼츠 이탈이 난다는 지적 (2026-12-04)
PARA_GAP = 0.4        # 문단(대본의 빈 줄) 사이 쉼 (0.6→0.4)
SR = 44100


def tts(text: str, prev: str | None = None, nxt: str | None = None) -> dict:
    body = {"text": text, "model_id": "eleven_multilingual_v2", "voice_settings": SETTINGS}
    if prev:
        body["previous_text"] = prev
    if nxt:
        body["next_text"] = nxt
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_192",
        data=json.dumps(body).encode(), headers={"xi-api-key": "dummy", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))


def load_pcm(path: Path):
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32)


def pitch_stats(path: Path) -> tuple[float, float]:
    """(중앙 높이 Hz, 높낮이 폭 반음 표준편차)"""
    import librosa
    import numpy as np
    y = librosa.resample(load_pcm(path), orig_sr=SR, target_sr=22050)
    f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=400, sr=22050, frame_length=1024)
    f0 = f0[voiced]
    if len(f0) < 5:
        return 0.0, 0.0
    med = float(np.median(f0))
    return med, float((12 * np.log2(f0 / med)).std())


# 2차본 방식 (2026-12-04 사용자 확정 "오디오는 2차본으로"): 대본 전체를 한 번에 생성 → 억양이 이야기처럼 이어지고
# 문장 사이가 거의 붙음(0.1~0.2초). 쉼은 build에서 반전 지점(⏸)에만 넣는다. 여러 번 만들어 높이가 가장 가까운 것 선택.
# 2026-12-10 소방관 편: .5/.05는 억양 폭이 좁아 "AI스럽다" → .45/.1로 기본 변경 (사용자 "이거는 좋네")
V2_SETTINGS = {"stability": 0.45, "similarity_boost": 0.85, "style": 0.1, "use_speaker_boost": True, "speed": 1.05}


def main_whole(a):
    text = (a.dir / "script.txt").read_text(encoding="utf-8").strip()
    text = "\n".join(l.strip() for l in text.replace("⏸", "").split("\n") if l.strip())   # 빈 줄·쉼 표시 제거
    global SETTINGS
    SETTINGS = V2_SETTINGS
    td = a.dir / "takes_whole"
    td.mkdir(exist_ok=True)
    best = None
    for k in range(max(3, a.takes)):
        d = tts(text)
        mp3 = td / f"take{k}.mp3"
        mp3.write_bytes(base64.b64decode(d["audio_base64"]))
        (td / f"take{k}.json").write_text(json.dumps(d["alignment"], ensure_ascii=False), encoding="utf-8")
        hz, sd = pitch_stats(mp3)
        print(f"take{k}: {hz:.0f}Hz {sd:.1f}st", flush=True)
        if best is None or abs(hz - TARGET_HZ) < abs(best[1] - TARGET_HZ):
            best = (k, hz)
    k = best[0]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(td / f"take{k}.mp3"), str(a.dir / "narration.wav")], check=True)
    (a.dir / "alignment.json").write_text((td / f"take{k}.json").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"선택: take{k} ({best[1]:.0f}Hz)")


def main():
    import numpy as np
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("--takes", type=int, default=MIN_TAKES, help="최소 생성 횟수")
    ap.add_argument("--sentences", action="store_true", help="문장별 생성(예전 방식). 기본은 2차본 방식(전체 한 번에)")
    a = ap.parse_args()
    if not a.sentences:
        return main_whole(a)
    raw = (a.dir / "script.txt").read_text(encoding="utf-8").strip().split("\n")
    lines, para_end = [], []
    for i, l in enumerate(raw):
        if l.strip():
            lines.append(l.strip())
            para_end.append(i + 1 < len(raw) and not raw[i + 1].strip())
    td = a.dir / "takes"
    td.mkdir(exist_ok=True)
    out, chars, starts, ends, t, report = [], [], [], [], 0.0, []
    for i, line in enumerate(lines):
        prev = " ".join(lines[max(0, i - 2):i]) or None
        nxt = lines[i + 1] if i + 1 < len(lines) else None
        best = None
        for k in range(MAX_TAKES):
            mp3, js = td / f"l{i:02d}_t{k}.mp3", td / f"l{i:02d}_t{k}.json"
            if mp3.exists() and js.exists() and json.loads(js.read_text(encoding="utf-8"))["text"] == line:
                al = json.loads(js.read_text(encoding="utf-8"))["alignment"]      # 이미 만든 후보 재사용
            else:
                d = tts(line, prev, nxt)
                mp3.write_bytes(base64.b64decode(d["audio_base64"]))
                al = d["alignment"]
                js.write_text(json.dumps({"text": line, "alignment": al}, ensure_ascii=False), encoding="utf-8")
            hz, sd = pitch_stats(mp3)
            score = abs(hz - TARGET_HZ) - 1.5 * sd   # 높이가 가깝고, 억양 폭이 넓은 쪽
            if best is None or score < best[0]:
                best = (score, mp3, al, hz, sd)
            if k + 1 >= max(MIN_TAKES, a.takes) and abs(best[3] - TARGET_HZ) <= TOL:
                break
        _, mp3, al, hz, sd = best
        report.append(f"{i:2d} {hz:5.0f}Hz {sd:.1f}st  {line}")
        print(report[-1], flush=True)
        # 앞뒤 무음 잘라 붙이기
        x = load_pcm(mp3)
        s0 = max(0.0, al["character_start_times_seconds"][0] - 0.03)       # 문장 앞뒤 여백은 최소로 (템포)
        s1 = min(len(x) / SR, al["character_end_times_seconds"][-1] + 0.08)
        out.append(x[int(s0 * SR):int(s1 * SR)])
        for c, cs, ce in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
            chars.append(c)
            starts.append(round(t + cs - s0, 3))
            ends.append(round(t + ce - s0, 3))
        t += s1 - s0
        if i + 1 < len(lines):
            gap = FIRST_GAP if i == 0 else PARA_GAP if para_end[i] else GAP
            out.append(np.zeros(int(gap * SR), dtype=np.float32))
            chars.append("\n")
            starts.append(round(t, 3))
            ends.append(round(t + gap, 3))
            t += gap
    pcm = np.concatenate(out)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    str(a.dir / "narration.wav")], input=pcm.tobytes(), check=True)
    (a.dir / "alignment.json").write_text(json.dumps(
        {"characters": chars, "character_start_times_seconds": starts, "character_end_times_seconds": ends},
        ensure_ascii=False), encoding="utf-8")
    (a.dir / "takes_report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    hz, sd = pitch_stats(a.dir / "narration.wav")
    n = sum(len(l.replace(" ", "")) for l in lines)
    print(f"전체: {hz:.0f}Hz (목표 {TARGET_HZ:.0f}), 억양 폭 {sd:.1f}st, {len(pcm) / SR:.1f}초, "
          f"초당 {n / (len(pcm) / SR):.1f}글자")


if __name__ == "__main__":
    main()
