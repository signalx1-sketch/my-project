"""분석 → 구간 선정 → 렌더링 전체 흐름."""
import json
import subprocess
import logging
from pathlib import Path
from typing import Callable

from . import media
from .captions import build_ass, build_parts, to_output_time
from .inserts import find_pairs, make_card, make_photo
from .igcards import make_comment, make_cover, make_cover_ba, make_point_card, make_save_card
from .config import Options
from .planner import ShortPlan, plan_shorts
from .render import cover_image, render
from .sfx import sfx_events, sfx_path
from .transcribe import transcribe

log = logging.getLogger(__name__)

Progress = Callable[[str, float], None]


def _noop(stage: str, pct: float) -> None:
    log.info("%s (%.0f%%)", stage, pct * 100)


def analyze(src: str, workdir: Path, opts: Options, progress: Progress = _noop) -> dict:
    workdir.mkdir(parents=True, exist_ok=True)
    cache = workdir / "analysis.json"
    if cache.exists():
        analysis = json.loads(cache.read_text(encoding="utf-8"))
        if not (workdir / "transcript.txt").exists():
            write_transcript(analysis, workdir / "transcript.txt")
        return analysis
    progress("영상 정보 확인 중", 0.02)
    info = media.probe(src)
    analysis = {"probe": info, "envelope": [], "silences": [], "scenes": [], "transcript": []}
    if info["has_audio"]:
        progress("음량 분석 중", 0.05)
        analysis["envelope"] = media.audio_envelope(src)
        analysis["silences"] = media.silences(src)
    progress("장면 전환 분석 중", 0.1)
    analysis["scenes"] = media.scene_changes(src)
    if opts.transcribe and info["has_audio"]:
        progress("음성 인식 중 (영상 길이에 따라 몇 분 걸릴 수 있어요)", 0.15)
        analysis["transcript"] = transcribe(src, opts.whisper_model, opts.language)
    cache.write_text(json.dumps(analysis, ensure_ascii=False), encoding="utf-8")
    write_transcript(analysis, workdir / "transcript.txt")
    return analysis


def write_transcript(analysis: dict, path: Path) -> None:
    """구간·문구 기획용 대본: [시작-끝] 문장."""
    lines = [f"[{s['start']:7.2f}-{s['end']:7.2f}] {s['text']}" for s in analysis.get("transcript", [])]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def opening_record(plan: ShortPlan, parts: list, words: list[dict], duration: float) -> dict:
    """첫 2초 기록: 상단 문구, 결과 영상 0~3초에 나오는 말, 말이 시작되는 시각, 길이, 라벨."""
    live = [p for p in parts if not getattr(p, "teaser", False)]
    first = []
    for w in words:
        if not any(p.start <= w["start"] < p.end for p in live):
            continue
        t = to_output_time(parts, w["start"])
        if t is not None and t < 3.0:
            first.append((t, w["text"]))
    first.sort()
    return {"hook": plan.hook_text.replace("\n", " / "),
            "first_3s": " ".join(x for _, x in first).strip(),
            "speech_starts": round(first[0][0], 2) if first else None,
            "duration": round(duration, 1),
            "opening_type": plan.opening_type, "structure": plan.structure, "cover_form": plan.cover_form}


def all_words(analysis: dict) -> list[dict]:
    return [w for s in analysis.get("transcript", []) for w in s["words"]]


def classify_shot(src: str, start: float, end: float) -> str:
    """ig 레이아웃용: 실사(fill)인지, 어두운 바탕의 도표·글자 화면(fit)인지.
    컷 안 세 지점이 모두 실사일 때만 꽉 채움 (글자가 잘리는 것보다 덜 채우는 게 나음)."""
    import numpy as np
    for t in (start + 0.15, (start + end) / 2, end - 0.15):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1",
                              "-vf", "scale=96:54,format=gray", "-f", "rawvideo", "-"],
                             capture_output=True).stdout
        if len(raw) < 96 * 54:
            return "fit"
        px = np.frombuffer(raw[:96 * 54], np.uint8)
        if (px < 40).mean() > 0.5 or (px > 225).mean() > 0.45:  # 어두운 바탕 또는 흰 바탕 슬라이드
            return "fit"
    return "fill"


def render_short(src: str, workdir: Path, analysis: dict, plan: ShortPlan, opts: Options,
                 index: int) -> dict:
    info = analysis["probe"]
    words = all_words(analysis)
    parts = build_parts(plan, words, analysis.get("silences", []),
                        cut_silence=opts.cut_silence, zoom_punch=opts.zoom_punch,
                        tight=opts.tight_cut)
    if opts.layout == "ig":
        for p in parts:
            p.mode = classify_shot(src, p.start, p.end)
            if any(p.start <= t < p.end for t in plan.ig_fit):
                p.mode = "fit"
            elif any(p.start <= t < p.end for t in plan.ig_fill):
                p.mode = "fill"
            if p.mode == "fill" and opts.ig_talk_h:
                p.mode = f"mid{opts.ig_talk_h}x{opts.ig_talk_x}x{opts.ig_talk_bottom}"
    total = sum(p.dur for p in parts)
    out = workdir / f"short_{index + 1:02d}.mp4"
    images, used = [], []
    for k, ins in enumerate(plan.inserts):
        t = to_output_time(parts, float(ins["at"]))
        if t is None:
            continue
        dur = min(max(float(ins.get("duration", opts.photo_min_sec)), opts.photo_min_sec), max(0.5, total - t))
        pairs = find_pairs(ins.get("category", ""))
        pick = ins.get("pick", 0)
        pair = next((p for p in pairs if p["id"] == str(pick)), None) or \
            (pairs[pick % len(pairs)] if pairs and isinstance(pick, int) else None)
        card_path = workdir / f"{out.stem}_ba{k + 1}.png"
        if pair and "image" in pair:
            card = make_photo(pair["image"], card_path)
        else:
            card = make_card(pair and pair["before"], pair and pair["after"], card_path,
                             title=ins.get("title", "실제 치료 전·후"),
                             note=ins.get("note") or (pair or {}).get("note", "") or ins.get("category", ""))
        images.append((card, t, dur))
        used.append({"category": ins.get("category"), "photo": pair["id"] if pair else None,
                     "at": round(t, 2), "duration": dur})
    ding_times = [t for _, t, _ in images]
    tail = 0.0  # 저장 카드를 사진 뒤에 두느라 끝에 덧붙이는 초 (마지막 화면 정지)
    for k, c in enumerate(plan.ig_cards):
        kind = c.get("kind")
        path = workdir / f"{out.stem}_ig{k + 1}_{kind}.png"
        if kind in ("cover", "cover_ba"):
            if kind == "cover_ba":
                make_cover_ba(Path(c["photo"]), path, c.get("box"), gap=float(c.get("gap", 0)), focus_y=float(c.get("focus_y", 0.5)))
            else:
                make_cover(Path(c["photo"]), path, c.get("box"))
            t, dur = 0.0, float(c.get("duration", 1.0))
        elif kind == "save":
            make_save_card(c["title"], c["items"], path, c.get("footer", "저장해 두고 꺼내 보세요"), top=c.get("top", 560))
            dur = float(c.get("duration", 2.6))
            photo_end = max([pt + pd for _, pt, pd in images if pt > 0] + [0.0])
            t = min(max(0.0, total - dur, min(photo_end, total)), total + 2.0 - dur)  # 덧붙이는 건 2초까지
            tail = max(tail, round(t + dur - total, 3))
        elif kind == "point":
            make_point_card(c["title"], c["items"], path, numbered=c.get("numbered", True),
                            y0=int(c.get("y0", 490)))
            t = to_output_time(parts, float(c["at"]))
            if t is None:
                continue
            dur = min(float(c.get("duration", 3.5)), total - t)
        elif kind == "comment":
            make_comment(c["text"], path, c.get("sub", "댓글로 알려 주세요"))
            t = to_output_time(parts, float(c["at"]))
            if t is None:
                continue
            dur = min(float(c.get("duration", 3.0)), total - t)
        else:
            continue
        images.append((path, t, dur))
        if not kind.startswith("cover"):  # 시작은 이미 "톡"이 있음
            ding_times.append(t)
        used.append({"ig_card": kind, "at": round(t, 2), "duration": round(dur, 2)})
    fx = [(sfx_path(name), t) for name, t in sfx_events(parts, ding_times)] if opts.sfx else []
    ass = build_ass(plan, parts, words, layout=opts.layout, total=total + tail, font="",
                    src_w=info["width"], src_h=info["height"] - opts.crop_bottom,
                    cta_text=opts.cta_text, related_text=opts.related_text,
                    related_y=opts.related_y, style=opts.text_style(), pop_in=opts.pop_in)
    render(src, out, parts, ass, layout=opts.layout, src_w=info["width"], src_h=info["height"],
           has_audio=info["has_audio"], progress_bar=opts.progress_bar, crop_bottom=opts.crop_bottom,
           images=images, sfx=fx, sfx_volume_db=opts.sfx_volume_db, pop_in=opts.pop_in, tail=tail)
    cover = out.with_suffix(".jpg")
    cover_image(out, cover, at=min(0.6, total / 2))
    return {
        "opening": opening_record(plan, parts, words, total + tail),
        "index": index,
        "file": out.name,
        "cover": cover.name,
        "duration": round(total + tail, 2),
        "cuts": len(parts),
        "before_after": used,
        "sfx": [(f.stem, round(t, 2)) for f, t in fx],
        "plan": plan.to_dict(),
    }


def make_shorts(src: str, workdir: Path, opts: Options, progress: Progress = _noop) -> dict:
    workdir.mkdir(parents=True, exist_ok=True)
    analysis = analyze(src, workdir, opts, progress)
    progress("쇼츠 구간·문구 고르는 중", 0.6)
    plans, method = plan_shorts(analysis, opts)
    results = []
    for i, plan in enumerate(plans):
        progress(f"쇼츠 {i + 1}/{len(plans)} 렌더링 중", 0.65 + 0.33 * i / max(1, len(plans)))
        results.append(render_short(src, workdir, analysis, plan, opts, i))
    summary = {"method": method, "source_duration": analysis["probe"]["duration"],
               "has_transcript": bool(analysis["transcript"]), "shorts": results}
    (workdir / "result.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    progress("완료", 1.0)
    return summary
