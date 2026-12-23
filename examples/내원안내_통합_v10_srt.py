"""내원안내 통합 v10 유튜브용 SRT (2026-12-23). v10 영상에는 자막이 구워져 있고, SRT는 이 스크립트로 최종 시각에 맞춰 만든다.
시간축: v7 본편(work5/subs.ass) → v9 가격 수정('25만 원입니다' 클론 목소리 때문에 968.62초 뒤가 0.108초 밀림)
→ 인터뷰 4곳 삽입(v9_main 시각 241.71·271.67·908.01·922.08, 소리 맞춤으로 잰 누적 밀림 10.854·27.600·41.554·57.681초).
인터뷰 말은 interviews._clip_ass로 클립 자막을 다시 만들어 넣는다.
  python3 examples/내원안내_통합_v10_srt.py subs25.ass 출력.srt"""
import json, re, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from autoedit import interviews as I

OLD_END, EXT = 968.62, 0.108
CUTS = [241.71, 271.67, 908.01, 922.08]
SHIFTS = [10.854, 27.600, 41.554, 57.681]
# 2026-12-11 사용자: 국내에서 파는 약·장비는 국내 상품명 한글로 (v10 영상에 구운 자막은 그 전 판이라 영어로 남아 있다)
NAMES = {"Elidel": "엘리델", "Protopic": "프로토픽", "Dupixent": "듀피젠트", "Rinvoq": "린버크",
         "V-beam": "브이빔", "Synergy": "시너지", "Genesis": "제네시스", "사이폴 이소티논": "사이폴, 이소티논"}


def sec(t):
    h, m, x = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(x)


def fmt(x):
    ms = round(x * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def cap_lines(ass_text):
    for line in ass_text.splitlines():
        if line.startswith("Dialogue:"):
            p = line.split(",", 9)
            if p[3] == "Cap":
                t = re.sub(r"\{[^}]*\}", "", p[9]).replace("\\N", "\n").replace("\\h", " ").strip()
                if t:
                    yield sec(p[1]), sec(p[2]), t


def v10_rows(ass_path: Path):
    def to_v10(t):
        t = t + EXT if t >= OLD_END - 0.05 else t
        sh = 0.0
        for c, s in zip(CUTS, SHIFTS):
            if t >= c - 0.1:     # 이음매 바로 앞에서 시작하는 줄은 인터뷰 뒤에 나온다 (seam_cut이 낱말 틈으로 옮김)
                sh = s
        return t + sh
    rows = []
    for a, b, t in cap_lines(ass_path.read_text(encoding="utf-8")):
        if a < OLD_END <= b + 0.05:
            b += EXT
        rows.append((to_v10(a), to_v10(a) + (b - a), t))
    plan = json.loads((ROOT / "examples" / "내원안내_통합_v8.interviews.json").read_text(encoding="utf-8"))
    prev = 0.0
    with tempfile.TemporaryDirectory() as td:
        for it, c, s in zip(plan["interviews"], CUTS, SHIFTS):
            real, at, prev = s - prev, c + prev, s
            clips = I._item_clips(it, {})
            nominal = sum(x["end"] - x["start"] for x in clips)
            for x in clips:
                d = (x["end"] - x["start"]) * real / nominal
                rows += clip_rows(x, at, d, Path(td))
                at += d
    return rows


def clip_rows(clip, at, dur, tmp: Path):
    words = json.loads((ROOT / "data" / "interviews" / f"{Path(clip['video']).stem}.words.json").read_text(encoding="utf-8"))
    ap = tmp / f"{clip['id']}.ass"
    I._clip_ass(clip, words, ap)
    return [(at + a, at + min(b, dur), t) for a, b, t in cap_lines(ap.read_text(encoding="utf-8"))]


def write_srt(rows, out: Path):
    rows = sorted(rows)
    with open(out, "w", encoding="utf-8") as f:
        for n, (a, b, t) in enumerate(rows, 1):
            if n < len(rows):
                b = min(b, rows[n][0])      # 다음 줄과 겹치지 않게
            for k, v in NAMES.items():
                t = t.replace(k, v)
            f.write(f"{n}\n{fmt(a)} --> {fmt(b)}\n{t}\n\n")


if __name__ == "__main__":
    write_srt(v10_rows(Path(sys.argv[1])), Path(sys.argv[2]))
