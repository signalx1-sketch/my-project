"""내원안내 통합 v11 (2026-12-23 사용자: '이 영상 보면 우리 병원 오고 싶어서 환장할 정도로, 앞부분에 환자 후기 인터뷰를 강력한 내용으로 더').
v10 위에 환자 인터뷰 두 자리를 더 끼운다 (카드 묶음은 다시 렌더하지 않는다).
  A. 맨 앞(0초, 원장님 인사 앞) 콜드 오픈 몽타주: 고통 → 결과 → '빨리 여기로 오세요'
  B. 1:45.9 '치료 효과가 없었던 분들이 오시는 게 바람직합니다' 바로 뒤: 3주 만에 확 좋아졌다는 증언
SRT는 v10 SRT(examples/내원안내_통합_v10_srt.py)를 밀고 인터뷰 말을 넣는다.
  python3 examples/내원안내_통합_v11.py v10.mp4 인터뷰폴더 v10.srt 출력.mp4"""
import json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from autoedit import interviews as I
sys.path.insert(0, str(ROOT / "examples"))
import importlib
V10 = importlib.import_module("내원안내_통합_v10_srt")

A = [  # 콜드 오픈 (원본 초, 낱말 시각으로 자름)
    {"id": "v11a1", "video": "yt_Ren8RdN-BD0.mp4", "start": 186.40, "end": 190.35, "keep_h": 890,
     "label": "대학병원 연구직 · 주사피부염 5년"},
    {"id": "v11a2", "video": "yt_UJ_cLU-55sE.mp4", "start": 725.15, "end": 733.85, "keep_h": 890,
     "label": "20대 · 지루성 피부염 6년"},
    {"id": "v11a3", "video": "yt_ejjIsZWNx9o.mp4", "start": 129.70, "end": 137.45, "keep_h": 890,
     "label": "31세 변호사 · 대학병원도 포기한 주사피부염",
     # 인식이 '95 %'로 띄어 적어 자막을 손으로 (시각은 낱말 시각 그대로)
     "subs": [[0.08, 2.78, "거의 없어진 것 같고 일상생활에는"], [2.78, 4.56, "당연히 아무런 지장은 없고요"],
              [4.56, 7.75, "95% 이상은 치유됐다고 저는 생각하고 있습니다"]]},
    {"id": "v11a4", "video": "yt_7vi79V6lyvM.mp4", "start": 698.30, "end": 703.55, "keep_h": 770,
     "label": "52세 주부 · 주사피부염 7년"},
]
B_AT = 105.93   # v10 시각: 39번 줄 끝 '…바람직합니다' / 40번 줄 '그리고 스테로이드' 사이
B = [
    {"id": "v11b1", "video": "yt_CztzUrWaZvk.mp4", "start": 334.10, "end": 340.00, "keep_h": 770,
     "label": "29세 · 스테로이드 연고 뒤 주사피부염"},
    {"id": "v11b2", "video": "yt_CztzUrWaZvk.mp4", "start": 342.22, "end": 348.85, "keep_h": 770,
     "label": "29세 · 스테로이드 연고 뒤 주사피부염"},
]
for c in A + B:
    c["mode"] = "video"


def render(group, lib, target, tmp):
    out = []
    for c in group:
        gain = target - I._loudness(lib / c["video"], c["start"], c["end"] - c["start"])
        p = tmp / f"{c['id']}.mp4"
        I._render_clip(c, lib, ROOT / "data" / "interviews", max(-12, min(12, gain)), p, tmp)
        out.append((c, p, I._duration(p)))
    return out


def main(v10, lib, srt_in, out):
    v10, lib, out = Path(v10), Path(lib), Path(out)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        target = I._loudness(v10)
        ra, rb = render(A, lib, target, tmp), render(B, lib, target, tmp)
        cut = I._quiet_cut(v10, B_AT, before=0.25, after=0.25)
        segs = [("clip", p) for _, p, _ in ra] + [("main", 0.0, cut)] + [("clip", p) for _, p, _ in rb] + [("main", cut, None)]
        inputs, fc, labels = [], [], []
        for k, s in enumerate(segs):
            n = inputs.count("-i")
            if s[0] == "main":
                a, b = s[1], s[2]
                inputs += ["-ss", f"{a:.3f}"] + (["-to", f"{b:.3f}"] if b else []) + ["-i", str(v10)]
                fc.append(f"[{n}:v]setpts=PTS-STARTPTS,fps=30,format=yuv420p[v{k}]")
                fades = (",afade=t=in:d=0.015" if a > 0 else "") + (f",afade=t=out:st={b - a - 0.015:.3f}:d=0.015" if b else "")
                fc.append(f"[{n}:a]asetpts=PTS-STARTPTS,aresample=48000{fades}[a{k}]")
            else:
                inputs += ["-i", str(s[1])]
                fc.append(f"[{n}:v]setpts=PTS-STARTPTS,fps=30,format=yuv420p[v{k}]")
                fc.append(f"[{n}:a]asetpts=PTS-STARTPTS,aresample=48000[a{k}]")
            labels.append(f"[v{k}][a{k}]")
        fc.append("".join(labels) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
        # SRT: v10 줄을 밀고 인터뷰 말을 넣는다
        da, db = sum(d for *_, d in ra), sum(d for *_, d in rb)
        rows, at = [], 0.0
        for c, _, d in ra:
            rows += V10.clip_rows(c, at, d, tmp); at += d
        at = da + cut
        for c, _, d in rb:
            rows += V10.clip_rows(c, at, d, tmp); at += d
        for a, b, t in read_srt(Path(srt_in)):
            sh = da + (db if a >= cut - 0.1 else 0.0)
            rows.append((a + sh, b + sh, t))
        V10.write_srt(rows, out.with_suffix(".srt"))
        print(f"앞 몽타주 {da:.2f}초, 1:45 뒤 {db:.2f}초 (이음매 {cut:.2f}), 합계 +{da + db:.2f}초")


def read_srt(p: Path):
    for blk in p.read_text(encoding="utf-8").strip().split("\n\n"):
        ln = blk.split("\n")
        a, b = (V10.sec(x.strip().replace(",", ".")) for x in ln[1].split("-->"))
        yield a, b, "\n".join(ln[2:])


if __name__ == "__main__":
    main(*sys.argv[1:5])
