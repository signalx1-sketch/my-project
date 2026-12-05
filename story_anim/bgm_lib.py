"""배경음악 라이브러리 받기: python story_anim/bgm_lib.py  → data/story/bgm_lib/"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://ai-music-tracks.s3.us-east-1.amazonaws.com/395b669b-36d9-4540-a250-ccb038042232/"
out = ROOT / "data/story/bgm_lib"
out.mkdir(parents=True, exist_ok=True)
for t in json.loads((ROOT / "story_anim/bgm_lib.json").read_text(encoding="utf-8"))["tracks"]:
    f = out / t["file"]
    if not f.exists():
        subprocess.run(["curl", "-sS", "-o", str(f), BASE + t["id"] + ".mp3"], check=True)
    print(f.name, "-", t["mood"])
