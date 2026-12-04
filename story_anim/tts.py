"""일레븐랩스 내레이션 생성 — 여러 번 만들어 원장님 목소리 높이에 가장 가까운 것을 고름.

설정은 사용자가 확정한 값 (docs/TTS_원장님목소리.md, 브랜치 claude/video-editor-dev-bxjigr 의 scripts/tts_voice.py와 같게):
multilingual_v2, stability 0.7, similarity 1.0, style 0, speaker boost, speed 1.1 + 먹먹함 보정 EQ(DEMUFFLE_EQ, 합성 단계에서 적용).

  python story_anim/tts.py data/story/rubber [--takes 3]
→ <dir>/narration.mp3, alignment.json (script.txt를 읽음)
"""
import argparse
import base64
import json
import subprocess
import urllib.request
from pathlib import Path

VOICE = "Cztc2D2ngONkUIli32BE"     # 전문 클론 "내 음성"
TARGET_HZ = 152.0                  # 원장님 실제 녹음 3개를 이 함수(median_pitch)로 잰 값 (143·154·158Hz)
SETTINGS = {"stability": 0.7, "similarity_boost": 1.0, "style": 0.0, "use_speaker_boost": True, "speed": 1.1}
# 생성 목소리는 실제 녹음보다 3~4kHz가 약 5dB, 8~10kHz가 약 2.5dB 약해 먹먹함 → 항상 보정
DEMUFFLE_EQ = ("equalizer=f=3500:width_type=o:w=1:g=4.5,equalizer=f=9000:width_type=o:w=1.2:g=2.5,"
               "equalizer=f=800:width_type=o:w=1:g=-1.5,equalizer=f=16000:width_type=o:w=1:g=-2")


def tts(text: str) -> dict:
    body = {"text": text, "model_id": "eleven_multilingual_v2", "voice_settings": SETTINGS}
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_192",
        data=json.dumps(body).encode(), headers={"xi-api-key": "dummy", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))


def median_pitch(mp3: Path) -> float:
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, dtype=np.float32)
    sr, n, hop = 16000, 1024, 256
    f0 = []
    for i in range(0, len(x) - n, hop):
        fr = x[i:i + n] * np.hanning(n)
        if np.sqrt((fr ** 2).mean()) < 0.02:
            continue
        ac = np.fft.irfft(np.abs(np.fft.rfft(fr, 2 * n)) ** 2)[:n]
        lo, hi = sr // 400, sr // 70                     # 70~400Hz
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.35 * ac[0]:
            f0.append(sr / k)
    return float(np.median(f0)) if f0 else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("--takes", type=int, default=3)
    ap.add_argument("--keep", action="store_true", help="이미 만든 take*.mp3도 후보에 포함")
    a = ap.parse_args()
    text = (a.dir / "script.txt").read_text(encoding="utf-8").strip()
    best, start = None, 0
    if a.keep:
        for old in sorted(a.dir.glob("take*.mp3")):
            n = int(old.stem[4:]); hz = median_pitch(old); start = max(start, n)
            print(f"take{n}: {hz:.0f}Hz (기존)")
            if best is None or abs(hz - TARGET_HZ) < abs(best[1] - TARGET_HZ):
                best = (n, hz)
    for k in range(start, start + a.takes):
        d = tts(text)
        mp3 = a.dir / f"take{k + 1}.mp3"
        mp3.write_bytes(base64.b64decode(d["audio_base64"]))
        (a.dir / f"take{k + 1}.json").write_text(json.dumps(d["alignment"], ensure_ascii=False), encoding="utf-8")
        hz = median_pitch(mp3)
        print(f"take{k + 1}: {hz:.0f}Hz")
        if best is None or abs(hz - TARGET_HZ) < abs(best[1] - TARGET_HZ):
            best = (k + 1, hz)
    k = best[0]
    (a.dir / "narration.mp3").write_bytes((a.dir / f"take{k}.mp3").read_bytes())
    (a.dir / "alignment.json").write_text((a.dir / f"take{k}.json").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"선택: take{k} ({best[1]:.0f}Hz, 목표 {TARGET_HZ:.0f}Hz)")


if __name__ == "__main__":
    main()
