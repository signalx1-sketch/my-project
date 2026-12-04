"""생성 목소리를 원장님 실제 녹음과 비교: 높이, 억양 폭, 대역별 밝기(3~4kHz '쨍함', 8~10kHz).

  python story_anim/voice_check.py <생성.wav|mp4> <실제1.mp3> [실제2 ...]
대역 값은 200~2000Hz 평균 대비 dB (전체 음량 차이는 빼고 음색만 비교).
"""
import subprocess
import sys

import numpy as np

SR = 44100


def pcm(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-t", "120", "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def bands(x):
    n = 4096
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::n // 2] * np.hanning(n)
    fr = fr[np.sqrt((fr ** 2).mean(1)) > 0.02]                    # 말소리 구간만
    p = (np.abs(np.fft.rfft(fr, axis=1)) ** 2).mean(0)
    f = np.fft.rfftfreq(n, 1 / SR)
    db = lambda a, b: 10 * np.log10(p[(f >= a) & (f < b)].mean())  # noqa: E731
    ref = db(200, 2000)
    return {"3-4k": db(3000, 4000) - ref, "8-10k": db(8000, 10000) - ref}


def pitch(x):
    import librosa
    y = librosa.resample(x[:SR * 60], orig_sr=SR, target_sr=22050)
    f0, v, _ = librosa.pyin(y, fmin=70, fmax=400, sr=22050, frame_length=1024)
    f0 = f0[v]
    med = np.median(f0)
    return med, (12 * np.log2(f0 / med)).std()


if __name__ == "__main__":
    for path in sys.argv[1:]:
        x = pcm(path)
        b, (hz, sd) = bands(x), pitch(x)
        print(f"{path.split('/')[-1][:40]:40s} {hz:4.0f}Hz  억양폭 {sd:.1f}st  3-4kHz {b['3-4k']:+.1f}dB  8-10kHz {b['8-10k']:+.1f}dB")
