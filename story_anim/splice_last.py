"""본문은 A 생성본, 마지막 문장만 B 생성본으로 이어 붙임 (2026-12-10 화분 편: 본문이 가장 고른 생성본은 끝말이 평평했음).

  python story_anim/splice_last.py data/story/<이름> takes_c/take0 takes_b/take1

→ <이름>/narration.wav + alignment.json (build가 그대로 씀). 두 생성본 평균 높이가 비슷한 것끼리(±3Hz) 붙일 것.
자르는 곳은 마지막 줄 앞 문장 사이 공백의 가운데라 이음새가 들리지 않음.
"""
import json
import subprocess
import sys
from pathlib import Path

d, ta_name, tb_name = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
A = json.loads((d / f"{ta_name}.json").read_text())
B = json.loads((d / f"{tb_name}.json").read_text())


def cut(a):
    txt = "".join(a["characters"])
    i = txt.rstrip().rindex("\n")
    return i, (a["character_end_times_seconds"][i - 1] + a["character_start_times_seconds"][i + 1]) / 2


ia, ta = cut(A)
ib, tb = cut(B)
assert "".join(A["characters"][ia:]) == "".join(B["characters"][ib:]), "마지막 문장이 다름"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", d / f"{ta_name}.mp3", "-i", d / f"{tb_name}.mp3", "-filter_complex",
                f"[0]atrim=0:{ta},asetpts=N/SR/TB[a];[1]atrim={tb},asetpts=N/SR/TB[b];[a][b]concat=n=2:v=0:a=1",
                "-ar", "44100", d / "narration.wav"], check=True)
off = ta - tb
out = {"characters": A["characters"][:ia + 1] + B["characters"][ib + 1:]}
for k in ("character_start_times_seconds", "character_end_times_seconds"):
    out[k] = A[k][:ia + 1] + [x + off for x in B[k][ib + 1:]]
(d / "alignment.json").write_text(json.dumps(out, ensure_ascii=False))
print(f"{ta_name} 0~{ta:.2f}s + {tb_name} {tb:.2f}s~ → narration.wav, alignment.json")
