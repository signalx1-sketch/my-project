"""원장님 클론 목소리(ElevenLabs)로 문장 하나를 읽혀 wav로 만든다 (2026-12-03).

사용자가 고른 설정: multilingual_v2, stability 0.7, similarity 1.0, style 0, speed 1.1(2026-12-03 사용자 선택: API 속도로 1.1배, 실제 말 빠르기와 비슷), 앞뒤 문장(previous_text/next_text)을 함께 넣어 억양을 잡는다.
생성 목소리는 실제보다 3~4kHz가 5dB, 8~10kHz가 2.5dB 약해 먹먹하게 들려서 EQ로 맞춘다 (실제 녹음과 대역 차이 1dB 안팎).
키는 환경의 프록시가 넣는다 (xi-api-key: proxy-injected).

  python3 scripts/tts_voice.py "읽을 문장" -o out.wav [--prev 앞 문장] [--next 뒤 문장]
"""
import argparse, json, subprocess, tempfile, os

VOICE_ID = "Cztc2D2ngONkUIli32BE"
SETTINGS = {"stability": 0.7, "similarity_boost": 1.0, "style": 0.0, "use_speaker_boost": True, "speed": 1.1}
DEMUFFLE_EQ = ("equalizer=f=3500:width_type=o:w=1:g=4.5,equalizer=f=9000:width_type=o:w=1.2:g=2.5,"
               "equalizer=f=800:width_type=o:w=1:g=-1.5,equalizer=f=16000:width_type=o:w=1:g=-2")


def tts(text, out, prev=None, nxt=None, eq=True):
    body = {"text": text, "model_id": "eleven_multilingual_v2", "voice_settings": SETTINGS}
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
        af = ["-af", DEMUFFLE_EQ] if eq else []
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", mp3, *af, "-ar", "44100", "-ac", "1", out], check=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("text"); ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--prev"); ap.add_argument("--next"); ap.add_argument("--no-eq", action="store_true")
    a = ap.parse_args()
    print(tts(a.text, a.out, a.prev, a.next, not a.no_eq))
