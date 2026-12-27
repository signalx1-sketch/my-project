"""원장님 클론 목소리(ElevenLabs)로 문장 하나를 읽혀 wav로 만든다 (2026-12-03).

사용자가 고른 설정: multilingual_v2, stability 0.7, similarity 1.0, style 0, speed 1.1(2026-12-03 사용자 선택: API 속도로 1.1배, 실제 말 빠르기와 비슷), 앞뒤 문장(previous_text/next_text)을 함께 넣어 억양을 잡는다.
생성 목소리는 실제보다 3~4kHz가 5dB, 8~10kHz가 2.5dB 약해 먹먹하게 들려서 EQ로 맞춘다 (실제 녹음과 대역 차이 1dB 안팎).
키는 환경의 프록시가 넣는다 (xi-api-key: proxy-injected).

  python3 scripts/tts_voice.py "읽을 문장" -o out.wav [--prev 앞 문장] [--next 뒤 문장] [--takes 3] [--speed 1.0]
"""
import argparse, json, subprocess, tempfile, os

VOICE_ID = "Cztc2D2ngONkUIli32BE"
SETTINGS = {"stability": 0.7, "similarity_boost": 1.0, "style": 0.0, "use_speaker_boost": True, "speed": 1.1}
DEMUFFLE_EQ = ("equalizer=f=3500:width_type=o:w=1:g=4.5,equalizer=f=9000:width_type=o:w=1.2:g=2.5,"
               "equalizer=f=800:width_type=o:w=1:g=-1.5,equalizer=f=16000:width_type=o:w=1:g=-2")


# 롱폼 낭독 "calm" (2026-12-27 사용자 선택, 코메닥 롱폼03 샘플 D = 예전 설정 A와 쉼 많은 B의 중간): 예전 설정은 쉼이 한 번도 없고 DEMUFFLE_EQ가 3~5kHz를 실제보다 6dB 키워 이질감이 났다.
# 1.05배, 문장 사이 쉼 0.18초, EQ는 절반만. B(안정성 0.45, 1.0배, 쉼 0.35초, EQ 없음)로 만든 v2를 듣고 'A랑 B 중간 정도면 좋겠다'. 신형 eleven_v4는 '내 목소리랑 많이 다르다'고 해서 쓰지 않는다.
CALM = {"stability": 0.58, "similarity_boost": 0.92, "style": 0.0, "use_speaker_boost": True, "speed": 1.05}
CALM_EQ = ("equalizer=f=3500:width_type=o:w=1:g=2.2,equalizer=f=9000:width_type=o:w=1.2:g=1.2,"
           "equalizer=f=800:width_type=o:w=1:g=-0.7,equalizer=f=16000:width_type=o:w=1:g=-1")
CALM_F0 = 141  # 고른 샘플 D의 높이


def with_breaks(text, sec=0.18):
    import re
    return re.sub(r"([.?!]) +", rf'\1 <break time="{sec}s" /> ', text)


TARGET_F0 = 155  # 원장님 가편 22개의 목소리 높이 중간값(127~169Hz, 2026-12-04 측정). 생성은 문장마다 110~196Hz로 들쭉날쭉해서 여러 번 만들어 가까운 것을 고른다.


def median_f0(path):
    import librosa, numpy as np
    y, sr = librosa.load(path, sr=16000)
    if len(y) > 12 * sr:  # 긴 문단은 pyin이 몇 분씩 걸려 yin + 소리 있는 프레임만 쓴다 (중간값은 pyin과 몇 Hz 차이)
        f0 = librosa.yin(y, fmin=60, fmax=300, sr=sr, frame_length=1024, hop_length=256)
        rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=256)[0][:len(f0)]
        return float(np.median(f0[rms > np.percentile(rms, 40)]))
    f0, _, _ = librosa.pyin(y, fmin=60, fmax=300, sr=sr)
    return float(np.nanmedian(f0))


def tts_best(text, out, prev=None, nxt=None, eq=True, takes=3, speed=None, calm=False):
    """takes번 만들어 목소리 높이가 TARGET_F0에 가장 가까운 것을 out에 남긴다 (2026-12-04: 낮게 처진 생성이 섞이면 다른 사람처럼 들린다)."""
    import shutil
    best, goal = None, CALM_F0 if calm else TARGET_F0
    with tempfile.TemporaryDirectory() as d:
        for i in range(takes):
            f = os.path.join(d, f"t{i}.wav")
            tts(text, f, prev, nxt, eq, speed, calm)
            m = median_f0(f)
            if best is None or abs(m - goal) < abs(best[0] - goal):
                best = (m, f)
        shutil.copy(best[1], out)
    return out, round(best[0])


def tts(text, out, prev=None, nxt=None, eq=True, speed=None, calm=False):
    vs = CALM if calm else dict(SETTINGS, **({"speed": speed} if speed else {}))
    if calm:
        text = with_breaks(text)
    body = {"text": text, "model_id": "eleven_multilingual_v2", "voice_settings": vs}
    if prev: body["previous_text"] = prev
    if nxt: body["next_text"] = nxt
    with tempfile.TemporaryDirectory() as d:
        req, mp3 = os.path.join(d, "r.json"), os.path.join(d, "a.mp3")
        json.dump(body, open(req, "w"), ensure_ascii=False)
        code = subprocess.run(["curl", "-sS", "-w", "%{http_code}", "-o", mp3, "-X", "POST",
                               f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}?output_format=mp3_44100_192",
                               "-H", "xi-api-key: proxy-injected", "-H", "Content-Type: application/json",
                               "--data-binary", "@" + req], capture_output=True, text=True, check=True).stdout
        if code != "200":
            raise SystemExit(f"ElevenLabs 오류 {code}: {open(mp3, errors='replace').read()[:300]}")
        af = ["-af", CALM_EQ if calm else DEMUFFLE_EQ] if eq else []
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", mp3, *af, "-ar", "44100", "-ac", "1", out], check=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("text"); ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--prev"); ap.add_argument("--next"); ap.add_argument("--no-eq", action="store_true")
    ap.add_argument("--takes", type=int, default=1, help="여러 번 만들어 원장님 목소리 높이에 가장 가까운 것 고르기 (쇼츠·중요 문장 3)")
    ap.add_argument("--speed", type=float, help="기본 1.1. 쇼츠 이야기체는 1.0")
    ap.add_argument("--calm", action="store_true", help="롱폼 낭독 설정 (쉼 0.18초, EQ 절반)")
    a = ap.parse_args()
    if a.takes > 1:
        print(tts_best(a.text, a.out, a.prev, a.next, not a.no_eq, a.takes, a.speed, a.calm))
    else:
        print(tts(a.text, a.out, a.prev, a.next, not a.no_eq, a.speed, a.calm))
