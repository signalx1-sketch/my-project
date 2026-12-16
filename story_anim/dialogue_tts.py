"""의인화 대화형(파일럿) 여러 목소리 대사 생성 — 일레븐랩스 text-to-dialogue(eleven_v3).

  python story_anim/dialogue_tts.py data/story/<이름> [--takes 3]
dialogue.json: {"voices": {역: voice_id}, "lines": [[역, 대사], ...]}
  역이 "DOCTOR"인 줄은 원장님 목소리 — "src:<시작>-<끝>"이면 롱폼 원본 실제 음성(source.mp4)에서 잘라 쓰고,
  그 밖의 글이면 원장님 클론(multilingual_v2)으로 만든다. 대화 생성은 DOCTOR 줄 앞뒤로 나눠서 함.
→ takes/take<N>_part<K>.mp3 + .json(alignment, voice_segments)
"""
import argparse
import base64
import json
import urllib.request
from pathlib import Path

API = "https://api.elevenlabs.io/v1"


def post(path, body):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode(),
                                 headers={"xi-api-key": "dummy", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))


def dialogue(inputs, seed=None):
    body = {"inputs": inputs, "model_id": "eleven_v3", "settings": {"stability": 0.5}}
    if seed is not None:
        body["seed"] = seed
    return post("/text-to-dialogue/with-timestamps?output_format=mp3_44100_192", body)


def doctor_tts(text):
    from tts import V2_SETTINGS, VOICE
    return post(f"/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_192",
                {"text": text, "model_id": "eleven_multilingual_v2", "voice_settings": V2_SETTINGS})


def parts(d):
    out, cur = [], []
    for role, text in d["lines"]:
        if role == "DOCTOR":
            if cur:
                out.append(("dlg", cur))
                cur = []
            out.append(("doc", text))
        else:
            cur.append({"text": text, "voice_id": d["voices"][role], "role": role})
    if cur:
        out.append(("dlg", cur))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("--takes", type=int, default=3)
    ap.add_argument("--only-part", type=int)
    a = ap.parse_args()
    d = json.loads((a.dir / "dialogue.json").read_text(encoding="utf-8"))
    td = a.dir / "takes"
    td.mkdir(exist_ok=True)
    for k, (kind, x) in enumerate(parts(d)):
        if a.only_part is not None and k != a.only_part:
            continue
        if kind == "doc":
            if x.startswith("src:"):
                continue
            r = doctor_tts(x)
            (td / f"take0_part{k}.mp3").write_bytes(base64.b64decode(r["audio_base64"]))
            (td / f"take0_part{k}.json").write_text(json.dumps(r.get("alignment"), ensure_ascii=False))
            continue
        for t in range(a.takes):
            r = dialogue([{"text": i["text"], "voice_id": i["voice_id"]} for i in x], seed=1000 + t)
            (td / f"take{t}_part{k}.mp3").write_bytes(base64.b64decode(r["audio_base64"]))
            r.pop("audio_base64")
            r["roles"] = [i["role"] for i in x]
            (td / f"take{t}_part{k}.json").write_text(json.dumps(r, ensure_ascii=False))
            print("part", k, "take", t, "ok")


if __name__ == "__main__":
    main()
