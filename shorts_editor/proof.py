"""자막 검수용 시트: 원본에 박힌 자막(정답)과 우리 자막(음성 인식 + 교정)을 문장마다 위아래로 붙여 보여 줌.

  python -m shorts_editor.proof data/<이름>.plan.json         # 전부
  python -m shorts_editor.proof data/<이름>.plan.json --only 2

→ <workdir>/short_XX_proof.jpg. 두 줄이 다르면 plan.json의 fixes(또는 공통 사전 fixes_ko.json)에 추가.
원본에 자막이 없는 구간이면 위 칸이 비어 보임 — 그때는 대본(transcript.txt)으로만 확인.
"""
import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import FONTS_DIR
from .planfile import apply_fixes, load_fixes, load_plans

ROW_W, CROP_H, TEXT_H = 1000, 90, 56
SUB_BAND = (0.2, 0.86, 0.6, 0.09)  # 원본 화면에서 자막 띠 (x, y, w, h 비율)


def _crop(src: str, t: float, out: Path) -> Image.Image | None:
    x, y, w, h = SUB_BAND
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1",
                        "-vf", f"crop=iw*{w}:ih*{h}:iw*{x}:ih*{y},scale={ROW_W}:{CROP_H}", str(out)])
    return Image.open(out).convert("RGB") if r.returncode == 0 and out.exists() else None


def proof_sheet(src: str, analysis: dict, segments: list[list[float]], out: Path) -> Path:
    font = ImageFont.truetype(str(next(FONTS_DIR.glob("GmarketSans*Bold*.*tf"))), 34)
    rows = []
    for a, b in segments:
        for s in analysis["transcript"]:
            mid = (s["start"] + s["end"]) / 2
            if a - 0.05 <= mid <= b:
                words = [w["text"] for w in s["words"] if a - 0.05 <= (w["start"] + w["end"]) / 2 <= b]
                rows.append((mid, " ".join(words)))
    sheet = Image.new("RGB", (ROW_W, max(1, len(rows)) * (CROP_H + TEXT_H)), "white")
    d = ImageDraw.Draw(sheet)
    tmp = out.with_suffix(".tmp.png")
    for i, (t, text) in enumerate(rows):
        y = i * (CROP_H + TEXT_H)
        im = _crop(src, t, tmp)
        if im:
            sheet.paste(im, (0, y))
        d.text((10, y + CROP_H + 8), f"{t:6.1f}  {text}", fill=(200, 0, 0), font=font)
    tmp.unlink(missing_ok=True)
    sheet.save(out, quality=85)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="자막 검수 시트 만들기")
    ap.add_argument("plan", type=Path)
    ap.add_argument("--only", type=int, nargs="*")
    args = ap.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    base = args.plan.parent
    src = str((base / plan["source"]).resolve())
    work = (base / plan.get("workdir", args.plan.stem)).resolve()
    analysis = json.loads((work / "analysis.json").read_text(encoding="utf-8"))
    apply_fixes(analysis, load_fixes(plan.get("fixes", {})))
    for i, p in enumerate(load_plans(plan, analysis)):
        if args.only and i not in args.only:
            continue
        print(proof_sheet(src, analysis, p.segments, work / f"short_{i + 1:02d}_proof.jpg"))


if __name__ == "__main__":
    main()
