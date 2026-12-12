"""스토리 쇼츠 인스타판 (2026-12-12 원장님: "같은 원본이라도 릴스용·쇼츠용 두 버전으로").

유튜브판을 만든 build_*.py가 남긴 panel.mp4(애니메이션)·subs.ass(상단 문구·자막)와 완성본 소리를 그대로 쓰고,
화면 위 글자층·카드만 인스타에 맞게 다시 합성한다 (내레이션·연출·길이·음악은 유튜브판과 같음).

    python story_anim/ig_story.py data/story/<이름>

data/story/<이름>/ig.json:
  {"yt": "프라이팬_찜질방홍조_쇼츠.mp4", "out": "프라이팬_찜질방홍조_인스타.mp4",
   "cover": {"photo": "img/ig_cover.jpg", "box": [x0,y0,x1,y1], "focus_y": .5, "dur": 1.0},
   "comment": {"text": "...", "sub": "댓글로 알려 주세요", "line": 7, "dur": 3.0},
   "save": {"title": "...", "items": ["...", "...", "..."], "dur": 2.6}}

인스타판이 유튜브판과 다른 점
- 0초 첫 프레임 = 인스타 커버 (vidIQ 예약 도구엔 커버 칸이 없고, 커버를 안 주면 0초 프레임이 커버가 됨):
  실제 피부 접사를 화면 가득 + 상단 문구 (12/11 인사이트: 3초 이탈 59~68%, 국내 상위 릴스는 첫 장면이 접사).
- 상단 문구를 조금 내림 (프로필 그리드가 3:4로 가운데만 보여 줌 → 글자를 세로 240~1680 안에).
- 자막을 y 1449 → 1300으로 올림 (아래쪽은 캡션·계정명이 덮음).
- 중간 댓글 유도 말풍선, 끝 저장용 체크 카드 (저장·공유 신호). 저장 카드가 뜨면 자막은 숨김.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shorts_editor.captions import _ts  # noqa: E402
from shorts_editor.config import FONTS_DIR, Options  # noqa: E402
from shorts_editor.igcards import H, W, make_comment, make_save_card, shade_top  # noqa: E402
from shorts_editor.sfx import sfx_path  # noqa: E402

CAP_Y = 1300
HOOK_DY = 60


def _sec(ts: str) -> float:
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def make_fill_cover(photo: Path, out: Path, box=None, focus_y: float = 0.5) -> Path:
    im = Image.open(photo).convert("RGB")
    if box:
        x0, y0, x1, y1 = box
        im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    l, t = (im.width - W) // 2, round((im.height - H) * focus_y)
    img = im.crop((l, t, l + W, t + H)).convert("RGBA")
    shade_top(img, 900, 0.88, (11, 16, 36))   # 상단 문구가 읽히게
    img.save(out)
    return out


def main(work: Path) -> None:
    spec = json.loads((work / "ig.json").read_text(encoding="utf-8"))
    cues = json.loads((work / "cues.json").read_text(encoding="utf-8"))
    total = cues["total"]
    yt = work / spec["yt"]
    cards = work / "ig_cards"
    cards.mkdir(exist_ok=True)
    over = []   # (png, start, end)
    c = spec["cover"]
    make_fill_cover(work / c["photo"], cards / "cover.png", c.get("box"), c.get("focus_y", .5))
    over.append((cards / "cover.png", 0.0, c.get("dur", 1.0)))
    ding = []
    if "comment" in spec:
        m = spec["comment"]
        t0 = cues["line"][m["line"]]
        make_comment(m["text"], cards / "comment.png", m.get("sub", "댓글로 알려 주세요"), y_bottom=CAP_Y - 90)
        over.append((cards / "comment.png", t0, t0 + m.get("dur", 3.0)))
        ding.append(t0)
    s = spec["save"]
    t_save = total - s.get("dur", 2.6)
    make_save_card(s["title"], s["items"], cards / "save.png", s.get("footer", "저장해 두고 꺼내 보세요"))
    over.append((cards / "save.png", t_save, total + 1))
    ding.append(t_save)
    # 자막층: 자막 위로, 상단 문구 조금 아래로, 저장 카드 동안 자막 숨김
    ass = (work / "subs.ass").read_text(encoding="utf-8")
    out_lines = []
    for ln in ass.splitlines():
        if ln.startswith("Dialogue:") and ",Caption," in ln:
            f = ln.split(",", 3)
            if _sec(f[1]) >= t_save:
                continue
            if _sec(f[2]) > t_save:
                ln = ",".join([f[0], f[1], _ts(t_save), f[3]])
            ln = ln.replace("\\pos(540,1449)", f"\\pos(540,{CAP_Y})")
        elif ln.startswith("Dialogue:") and ",Hook," in ln:
            ln = re.sub(r"\\pos\((\d+),(\d+)\)", lambda mm: f"\\pos({mm[1]},{int(mm[2]) + HOOK_DY})", ln)
            # 0초 프레임이 커버라 팝인 없이 처음부터 최종 크기로
            sc = re.findall(r"\\fscx(\d+)", ln)
            if sc:
                ln = re.sub(r"\\t\([^)]*\)", "", ln)
                ln = re.sub(r"\\fscx\d+\\fscy\d+", lambda _m: f"\\fscx{sc[-1]}\\fscy{sc[-1]}", ln, count=1)
        out_lines.append(ln)
    ass_path = work / "subs_ig.ass"
    ass_path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    # 합성
    opts = Options()
    inputs = ["-i", str(work / "panel.mp4")]
    for png, _, _ in over:
        inputs += ["-loop", "1", "-t", f"{total + 1:.2f}", "-i", str(png)]
    inputs += ["-i", str(yt)]
    ai = 1 + len(over)
    for _ in ding:
        inputs += ["-i", str(sfx_path("ding"))]
    fc, prev = [], "0:v"
    for k, (_, a, b) in enumerate(over):
        fc.append(f"[{prev}][{k + 1}:v]overlay=0:0:enable='between(t,{a:.3f},{b:.3f})'[o{k}]")
        prev = f"o{k}"
    fc.append(f"[{prev}]subtitles={ass_path}:fontsdir={FONTS_DIR}[vout]")
    mix = [f"[{ai}:a]anull[base]"]
    for k, t in enumerate(ding):
        ms = int(t * 1000)
        mix.append(f"[{ai + 1 + k}:a]volume={opts.sfx_volume_db}dB,adelay={ms}|{ms}[d{k}]")
    mix.append("[base]" + "".join(f"[d{k}]" for k in range(len(ding))) +
               f"amix=inputs={len(ding) + 1}:normalize=0:duration=first,alimiter=limit=0.89:level=0[aout]")
    out = work / spec["out"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc + mix),
                    "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                    str(out)], check=True)
    print(out, f"{total:.1f}s")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
