"""환자 인터뷰 클립 (2026-11-21).

1) 색인: 인터뷰 영상을 음성 인식해 문장 목록을 만든다 (`python -m autoedit.interviews index 영상.mp4 ...`).
   문장 목록을 읽고 쓸 만한 말을 골라 `data/interview_clips.json`에 적는다:
   {"id", "video": 자료 폴더 기준 경로, "start", "end", "text", "label": 화면 아래 이름표, "tags": [...], "topic"}
2) 끼워 넣기: 계획 JSON의 "interviews": [{"at": 문장 번호, "clip": 클립 id}]를 보고, 렌더한 본편의
   그 문장이 시작하기 직전에 환자 목소리 그대로의 클립을 끼워 넣는다 (본편은 멈추고 뒤로 밀린다).
   클립에는 같은 모양의 말 자막(Pretendard 반투명 박스)과 '실제 환자 인터뷰' 이름표를 굽고, 음량은 본편에 맞춘다.
3) 몽타주: {"at": n, "clips": [id, id, {즉석 클립}]}로 여러 환자의 말을 한 자리에 이어 붙인다.
   즉석 클립은 목록에 없는 구간을 대본에서 찾아 {"video", "start", "end", "label"}로 바로 적는다.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from . import cuts, subtitles
from .subtitles import OutWord

FADE = 0.12          # 클립 앞뒤 화면·소리 페이드
LEAD = 0.15          # 문장 시작보다 이만큼 앞에서 자른다 (말 첫소리를 먹지 않게)
LABEL_PREFIX = "실제 환자 인터뷰"
# 인터뷰 음성 인식에 자주 나오는 오인식 (단어 단위로 바꾼다). 클립별 "fix"가 뒤에 덮어쓴다 (2026-11-21)
INTERVIEW_FIX = {
    "자연수액": "자윤수액", "자연수육": "자윤수액", "자연수색": "자윤수액", "자연수행": "자윤수액", "자연책": "자윤수액", "자연색": "자윤수액",
    "자연수에": "자윤수액", "자연수의": "자윤수액",
    "스킨눅스": "스킨룩스", "스킨록스": "스킨룩스", "스킨룹스": "스킨룩스", "스킨롭스": "스킨룩스", "스킨옥스": "스킨룩스",
    "스킨럭스": "스킨룩스", "스킨업스": "스킨룩스", "스킨로스": "스킨룩스", "스킨십스": "스킨룩스",
    "스티로이드": "스테로이드", "스테레이드": "스테로이드", "스테롤드": "스테로이드", "세로이드": "스테로이드",
    "히로이드": "스테로이드",
    "사이포렌": "사이폴엔", "폐혈증": "패혈증", "독시사이클링": "독시사이클린", "술안트라": "수란트라",
    "VBM": "브이빔", "VBIM": "브이빔", "V빔": "브이빔", "LED": "엘리델", "레이더": "레이저", "연골": "연고", "\ufffd": "",  # 음성 인식이 깨진 글자를 낼 때가 있다
}


# ---------- 1) 색인 ----------
def index(video: Path, out_dir: Path) -> Path:
    from .transcribe import transcribe
    out_dir.mkdir(parents=True, exist_ok=True)
    words = transcribe(video, out_dir / f"{video.stem}.words.json")
    sents = cuts.split_sentences(words, max_gap=0.9)
    txt = out_dir / f"{video.stem}.sentences.txt"
    txt.write_text("\n".join(f"[{s.idx}] ({s.start:.1f}-{s.end:.1f}) {s.text}" for s in sents), encoding="utf-8")
    return txt


# ---------- 2) 끼워 넣기 ----------
def _out_time(src_t: float, clips: list[dict]) -> float | None:
    for c in clips:
        if c["kind"] == "body" and c["src_start"] - 0.05 <= src_t < c["src_end"]:
            return c["out_start"] + (max(src_t, c["src_start"]) - c["src_start"]) / c.get("speed", 1.0)
    nxt = [c for c in clips if c["kind"] == "body" and src_t < c["src_start"] < src_t + 3.0]
    return min(nxt, key=lambda c: c["src_start"])["out_start"] if nxt else None


def _quiet_cut(video: Path, t: float, before: float = 0.4, after: float = 0.1, quiet_db: float = 50.0) -> float:
    """문장 시작 t 근처(앞 before, 뒤 after초)에서 쉼(quiet_db 아래)이 있으면 그 가운데를, 없으면 t(낱말 경계)를 돌려준다.
    앞 문장 끝과 다음 문장 첫소리 사이에 쉼이 거의 없으면 고정 LEAD로 자를 때 앞말 끝('보실까요'의 '요')이 잘린다 (2026-11-29)."""
    import numpy as np
    a0 = max(0.0, t - before)
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{a0:.3f}", "-t", f"{t - a0 + after:.3f}", "-i", str(video),
                          "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(float)
    n = 320
    if len(x) < n * 3:
        return t
    db = [20 * np.log10(float(np.sqrt((x[i:i + n] ** 2).mean())) + 1) for i in range(0, len(x) - n, n // 2)]
    quiet = [i for i, v in enumerate(db) if v < quiet_db]
    if not quiet:   # 쉼 없이 이어 말한 곳: 앞말 끝을 먹지 않게 낱말 경계에서 바로 자른다
        return round(t, 3)
    k = min(quiet, key=lambda i: abs(a0 + i * n / 2 / 16000 - t))
    return round(a0 + (k * n / 2 + n / 2) / 16000, 3)


def _seam_cut(video: Path, t: float, tmp: Path, first: str = "") -> float:
    """끼울 자리 t 앞뒤 2초를 다시 받아 적어, t에 가장 가까운 낱말 사이 틈의 가장 조용한 곳을 돌려준다.
    문장 시작 시각은 원본 인식을 배속·컷으로 옮긴 추정치라 0.1초쯤 어긋나 앞말 끝('보실까요'의 '까요')을 먹었다 (2026-11-29)."""
    from . import transcribe
    a0 = max(0.0, t - 2.0)
    seg = tmp / f"seam_{t:.2f}.wav"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-t", "4", "-i", str(video),
                    "-vn", "-ac", "1", "-ar", "16000", str(seg)], check=True)
    try:
        words = transcribe.transcribe(seg, seg.with_suffix(".json"))
    except Exception:
        return _quiet_cut(video, t)
    gaps = [(a0 + words[i]["e"], a0 + words[i + 1]["s"]) for i in range(len(words) - 1)]
    if not gaps:
        return _quiet_cut(video, t)
    g0, g1 = min(gaps, key=lambda g: abs((g[0] + g[1]) / 2 - t))
    # 다음 문장 첫 낱말 바로 앞 틈이 가까이 있으면 그 틈을 쓴다 (2026-12-24: 바짝 붙은 '낫는 게 / 아니죠. 다른 하나는'에서
    # 가장 가까운 틈이 '게'와 '아니죠' 사이라 인터뷰가 문장 가운데 끼었다)
    key = re.sub(r"[^0-9A-Za-z가-힣]", "", first)[:2]
    if key:
        hit = [g for g, w in zip(gaps, words[1:]) if re.sub(r"[^0-9A-Za-z가-힣]", "", w["w"]).startswith(key)
               and abs((g[0] + g[1]) / 2 - t) <= 1.0]
        if hit:
            g0, g1 = min(hit, key=lambda g: abs((g[0] + g[1]) / 2 - t))
    if abs((g0 + g1) / 2 - t) > 0.6:
        return _quiet_cut(video, t)
    mid = (g0 + g1) / 2
    cut = _quiet_cut(video, mid, before=max(0.0, mid - g0), after=max(0.0, g1 - mid), quiet_db=200) if g1 - g0 > 0.04 else round(mid, 3)
    # 바로 뒤에 완전한 무음이 있으면 거기서 자른다: 인식기가 낱말 끝을 일찍 적어 '삽니다'의 '다' 꼬리 0.2초가 인터뷰 뒤로 넘어갔다 (2026-12-27)
    return _quiet_cut(video, cut, before=0.05, after=0.3, quiet_db=28)


def _past_caption(video: Path, work: Path, t: float) -> float:
    """이음매 바로 뒤(0.08초 안)에서 앞 자막이 끝나면 그 뒤로 옮긴다: 인터뷰 다음 첫 프레임에 앞 자막이 비쳤다 (2026-12-27).
    옮긴 자리도 무음일 때만 옮긴다 (말소리를 먹지 않게)."""
    ends = []
    for line in (work / "subs.ass").read_text(encoding="utf-8").splitlines():
        f = line.split(",", 9)
        if line.startswith("Dialogue:") and f[3] == "Cap":
            h, m, x = f[2].split(":")
            ends.append(int(h) * 3600 + int(m) * 60 + float(x))
    e = min((x for x in ends if t - 1e-6 <= x <= t + 0.08), default=None)
    if e is None:
        return t
    new = round(e + 0.01, 3)
    # 옮겨 갈 구간 전체의 가장 큰 소리로 판단한다
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{t:.3f}", "-t", f"{new - t:.3f}", "-i", str(video),
                          "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    import numpy as np
    x = np.abs(np.frombuffer(raw, np.int16).astype(float))
    return new if len(x) and x.max() < 100 else t


def _sentence_starts(work: Path) -> dict[int, float]:
    out = {}
    for line in (work / "sentences.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\[(\d+)\] \(([\d.]+)s\)", line)
        if m:
            out[int(m.group(1))] = float(m.group(2))
    return out


def _loudness(path: Path, start: float = 0, dur: float | None = None) -> float:
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{start}"] + (["-t", f"{dur}"] if dur else []) + \
          ["-i", str(path), "-vn", "-af", "ebur128", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else -16.0


def _clip_ass(clip: dict, words: list[dict], ass_path: Path):
    """클립 구간의 말 자막 + 왼쪽 아래 이름표. 시간은 클립 시작 기준."""
    st = subtitles.CAPTION_STYLES[subtitles.DEFAULT_CAPTION_STYLE]
    ws = [OutWord(subtitles.fix_text(w["w"], {**INTERVIEW_FIX, **clip.get("fix", {})}), w["s"] - clip["start"], w["e"] - clip["start"], "body")
          for w in words if w["s"] >= clip["start"] - 0.05 and w["e"] <= clip["end"] + 0.05]
    lines = subtitles.group_lines(ws, st["max_chars"], st["max_words"])
    if clip.get("subs"):  # 석학 인용: 영어 원음에 한국어 번역 자막을 손으로 적는다 [[시작, 끝, "글"], ...] (클립 시작 기준, 2026-12-15)
        lines = [[OutWord(t, float(a), float(b), "body")] for a, b, t in clip["subs"]]
    head = subtitles.HEADER.format(cap=st["font"], capline=st["line"], big="Pretendard")
    head = head.replace("[Events]", "Style: IvTag,Pretendard,40,&H00FFFFFF,&H00FFFFFF,&H3060A040,&H3060A040,-1,0,0,0,"
                                    "100,100,0,0,3,16,0,7,64,64,60,1\n"
                                    "Style: IvSub,Pretendard,34,&H00FFFFFF,&H00FFFFFF,&H50101010,&H50101010,0,0,0,0,"
                                    "100,100,0,0,3,12,0,7,64,64,128,1\n"
                                    "Style: IvSrc,Pretendard,26,&H00E0E0E0,&H00E0E0E0,&H60101010,&H60101010,0,0,0,0,"
                                    "100,100,0,0,3,8,0,9,48,48,40,1\n\n[Events]")
    dur = clip["end"] - clip["start"]
    # "band": 원본에 구워진 외국어 자막 띠를 어두운 띠(y=band 아래)로 덮고, 그 안 윗줄에 이름표, 아랫줄에 번역 자막을 둔다.
    # 이름표가 왼쪽 위 얼굴을 가리는 영상(AAD)에서 쓴다 (2026-12-21 속건조 편)
    band = int(clip.get("band", 0))
    tag_pos = f"{{\\an7\\pos(64,{band + 30})}}" if band else ""
    lab_pos = f"{{\\an7\\pos({64 + 44 * len(clip.get('tag', LABEL_PREFIX)) + 40},{band + 34})}}" if band else ""
    cap_pos = f"{{\\an2\\pos(960,{min(1056, band + 190)})}}" if band else ""
    ev = [f"Dialogue: 2,{subtitles.ts(0)},{subtitles.ts(dur)},IvTag,,0,0,0,,{tag_pos}{subtitles.esc(clip.get('tag', LABEL_PREFIX))}",
          f"Dialogue: 2,{subtitles.ts(0)},{subtitles.ts(dur)},IvSub,,0,0,0,,{lab_pos}{subtitles.esc(clip.get('label', ''))}"]
    if clip.get("source"):  # 석학 인용 출처 (오른쪽 위)
        ev.append(f"Dialogue: 2,{subtitles.ts(0)},{subtitles.ts(dur)},IvSrc,,0,0,0,,{subtitles.esc('출처: ' + clip['source'])}")
    for i, ln in enumerate(lines):
        text = re.sub(r"(\d) %", r"\1%", " ".join(w.text for w in ln).strip())
        nxt = lines[i + 1][0].s if i + 1 < len(lines) else dur
        end = min(dur, nxt, ln[-1].e + 0.25)  # 다음 줄과 겹쳐 두 줄이 뜨지 않게
        clip.setdefault("srt_lines", []).append((max(0.0, ln[0].s), end, text.rstrip(".,")))   # 유튜브 자막도 화면과 같은 줄로
        ev.append(f"Dialogue: 1,{subtitles.ts(max(0, ln[0].s))},{subtitles.ts(end)},Cap,,0,0,0,,"
                  f"{cap_pos}{subtitles.esc(text.rstrip('.,'))}")
    ass_path.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


def _render_clip(clip: dict, lib: Path, words_dir: Path, gain_db: float, out: Path, tmp: Path, bg_lib: Path | None = None):
    """mode "audio"(기본): 유튜브본은 자막·스톡이 구워져 있고 얼굴도 안 나와서 목소리만 쓴다.
    화면은 문장에 맞는 자료 영상(bg)을 흐리고 어둡게 깔고 초록 파형 + 이름표 + 우리 자막.
    mode "video": 인터뷰 화면을 쓴다. 유튜브본처럼 아래에 자막이 구워져 있으면 keep_h(예 890)로 그 띠를 잘라낸다."""
    if clip.get("mode", "audio") == "audio":
        return _render_audio_clip(clip, lib, words_dir, gain_db, out, tmp, bg_lib)
    src = lib / clip["video"]
    wj = words_dir / f"{Path(clip['video']).stem}.words.json"
    words = json.loads(wj.read_text(encoding="utf-8")) if wj.exists() else []
    ass = tmp / f"{clip['id']}.ass"
    _clip_ass(clip, words, ass)
    dur = clip["end"] - clip["start"]
    # 유튜브본은 아래쪽 띠(높이 83~94%)에 자막이 구워져 있다: 위쪽 keep_h만 남기고 16:9로 키워 자막을 잘라낸다 (2026-11-21)
    kh = int(clip.get("keep_h", 0))
    crop = (f"scale=-2:1080,crop={round(kh * 16 / 9) // 2 * 2}:{kh}:(iw-{round(kh * 16 / 9) // 2 * 2})/2:0,"
            if kh else "")
    # "vstart": 말은 start부터 쓰되 화면은 vstart부터 (원본이 그 사이에 앞 장면에서 넘어가는 중이면, 새 장면 첫 프레임을 멈춰 채운다. 2026-12-02)
    vs = max(0.0, float(clip.get("vstart", clip["start"])) - clip["start"])
    hold = f"trim=start={vs:.3f},setpts=PTS-STARTPTS,tpad=start_mode=clone:start_duration={vs:.3f}," if vs > 0 else ""
    band = int(clip.get("band", 0))
    cover = f"drawbox=x=0:y={band}:w=1920:h={1080 - band}:color=0x101412@1:t=fill," if band else ""
    vf = (f"{hold}{crop}scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,setsar=1,fps=30,{cover}"
          f"ass={ass}:fontsdir={Path(__file__).resolve().parent.parent / 'assets' / 'fonts'},"
          f"fade=t=in:st=0:d={FADE},fade=t=out:st={dur - FADE:.3f}:d={FADE}")
    af = (f"aresample=48000,aformat=channel_layouts=stereo,volume={gain_db:.2f}dB,"
          f"afade=t=in:st=0:d={FADE},afade=t=out:st={dur - FADE:.3f}:d={FADE}")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{clip['start']:.3f}", "-t", f"{dur:.3f}", "-i", str(src),
                    "-vf", vf, "-af", af, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(out)], check=True)


def _render_audio_clip(clip, lib, words_dir, gain_db, out, tmp, bg_lib):
    src = lib / clip["video"]
    wj = words_dir / f"{Path(clip['video']).stem}.words.json"
    words = json.loads(wj.read_text(encoding="utf-8")) if wj.exists() else []
    ass = tmp / f"{clip['id']}.ass"
    _clip_ass(clip, words, ass)
    dur = clip["end"] - clip["start"]
    fonts = Path(__file__).resolve().parent.parent / "assets" / "fonts"
    bg = (bg_lib / clip["bg"]) if bg_lib and clip.get("bg") and (bg_lib / clip["bg"]).exists() else None
    inputs = ["-ss", f"{clip['start']:.3f}", "-t", f"{dur:.3f}", "-i", str(src)]
    if bg:
        inputs += ["-stream_loop", "-1", "-i", str(bg)]
        base = (f"[1:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30,"
                f"trim=duration={dur:.3f},gblur=sigma=18,eq=brightness=-0.22:saturation=0.8[bg]")
    else:
        base = f"color=c=0x101412:s=1920x1080:r=30:d={dur:.3f}[bg]"
    fc = [base,
          # 목소리 파형: 가운데 가로 띠, 초록
          f"[0:a]aresample=48000,showwaves=s=1200x220:mode=cline:rate=30:colors=0x52B788|0x52B788:scale=sqrt,"
          f"format=yuva420p,colorchannelmixer=aa=0.85[wv]",
          f"[bg][wv]overlay=(W-w)/2:(H-h)/2-40:shortest=1,ass={ass}:fontsdir={fonts},"
          f"fade=t=in:st=0:d={FADE},fade=t=out:st={dur - FADE:.3f}:d={FADE},format=yuv420p[v]",
          f"[0:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain_db:.2f}dB,"
          f"afade=t=in:st=0:d={FADE},afade=t=out:st={dur - FADE:.3f}:d={FADE}[a]"]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc),
                    "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(out)], check=True)


EDGE_SNAP = 0.6   # 인터뷰 이음매 앞뒤 이만큼 안에서 화면이 바뀌면 그 짧은 조각은 이웃 화면을 멈춰 채운다


def _screen_edges(work: Path) -> list[float]:
    """본편에서 화면(카드·자료)이 바뀌는 시각들."""
    f = work / "placements.json"
    if not f.exists():
        return []
    xs = set()
    for p in json.loads(f.read_text(encoding="utf-8")):
        xs.add(round(p["start"], 3))
        xs.add(round(p["start"] + p["dur"] + p.get("extend", 0.0), 3))
    return sorted(xs)


def _edge_freeze(a: float, b: float | None, edges: list[float]) -> str:
    """본편 조각 [a, b]의 맨 앞·맨 뒤 0.6초 안에서 화면이 바뀌면, 바뀐 화면이 인터뷰 옆에 한두 프레임 깜빡이지 않게
    그 짧은 부분은 이웃 화면의 프레임을 멈춰 채운다 (2026-12-02: 인터뷰 앞뒤에 다음 카드·앞 자료가 0.1초 비침). 소리는 그대로."""
    out = ""
    head = [x for x in edges if a < x < a + EDGE_SNAP]
    tail = [x for x in edges if b is not None and b - EDGE_SNAP < x < b]
    if tail:
        x = min(tail)
        out += f",trim=end={x - a:.3f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={b - x:.3f}"
    if head:
        x = max(head)
        if b is None or x < (min(tail) if tail else b):
            out += f",trim=start={x - a:.3f},setpts=PTS-STARTPTS,tpad=start_mode=clone:start_duration={x - a:.3f}"
    return out


def insert(video: Path, work: Path, plan: dict, lib: Path, catalog: Path, out: Path, words_dir: Path,
           bg_lib: Path | None = None) -> list[tuple]:
    """본편 video에 plan["interviews"]의 클립을 끼워 out으로 저장. 넣은 (출력 시각, 클립 id, 길이) 목록을 돌려준다."""
    items = plan.get("interviews") or []
    if not items:
        return []
    cat = {c["id"]: c for c in json.loads(catalog.read_text(encoding="utf-8"))}
    clips_tl = json.loads((work / "timeline.json").read_text(encoding="utf-8"))
    starts = _sentence_starts(work)
    firsts = {}
    for line in (work / "sentences.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\[(\d+)\] \([\d.]+s\) (\S+)", line)
        if m:
            firsts[int(m.group(1))] = m.group(2)
    target = _loudness(video)
    cuts_at = []
    for it in items:
        group = _item_clips(it, cat)
        miss = [c["video"] for c in group if not (lib / c["video"]).exists()]
        if miss:  # 석학 원본처럼 아직 못 받은 영상은 빼고 본편을 낸다 (2026-12-15)
            print(f"  [인터뷰] 영상 없음, 건너뜀: {', '.join(miss)}")
            group = [c for c in group if c["video"] not in miss]
        if group and it["at"] == "hook":   # 콜드 오픈 바로 뒤(범퍼 앞)에 넣는다: 하이라이트 말 → 환자 증언 → 본편 (2026-11-29)
            nxt = [c for c in clips_tl if c["kind"] != "hook"]
            if any(c["kind"] == "hook" for c in clips_tl) and nxt:
                # 하이라이트 말 끝소리('아닙니다'의 '다')가 이음매 뒤로 0.03초 넘어가 인터뷰 끝에 '틱' 소리가 났다 (2026-12-02):
                # 하이라이트 끝 바로 뒤의 쉼에서 자른다
                cuts_at.append((_quiet_cut(video, nxt[0]["out_start"], before=0.05, after=0.25), group))
            continue
        if not group or it["at"] not in starts:
            print(f"  [인터뷰] 건너뜀: {it}")
            continue
        t = _out_time(starts[it["at"]], clips_tl)
        if t is None:
            continue
        t = _seam_cut(video, t, Path(tempfile.mkdtemp()), firsts.get(it["at"], ""))   # 실제 낱말 사이 틈에서 자른다 (2026-11-29)
        t = _past_caption(video, work, t)
        if cuts_at and abs(cuts_at[-1][0] - t) < 0.01:   # 같은 자리에 적은 항목은 하나의 몽타주로 잇는다
            cuts_at[-1][1].extend(group)
        else:
            cuts_at.append((t, group))
    cuts_at.sort(key=lambda x: x[0])
    real_dur: dict = {}
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        segs, prev = [], 0.0
        for i, (t, group) in enumerate(cuts_at):
            segs.append(("main", prev, t))
            for j, c in enumerate(group):   # 몽타주: 클립마다 이름표가 바뀌고 앞뒤 짧은 페이드로 이어진다
                gain = target - _loudness(lib / c["video"], c["start"], c["end"] - c["start"])
                cp = tmp / f"iv{i}_{j}.mp4"
                _render_clip(c, lib, words_dir, max(-12, min(12, gain)), cp, tmp, bg_lib)
                segs.append(("clip", cp))
                real_dur[(i, j)] = _duration(cp)
            prev = t
        segs.append(("main", prev, None))
        # 본편 조각과 인터뷰 클립을 한 번에 이어 붙인다 (본편은 다시 인코딩)
        # 본편 조각마다 입력을 따로 연다 (한 입력을 여러 번 trim하면 영상이 통째로 메모리에 쌓여 죽는다)
        edges = _screen_edges(work)
        inputs, fc, labels, k = [], [], [], 0
        for s in segs:
            n = inputs.count("-i")
            if s[0] == "main":
                a, b = s[1], s[2]
                inputs += ["-ss", f"{a:.3f}"] + (["-to", f"{b:.3f}"] if b else []) + ["-i", str(video)]
                fc.append(f"[{n}:v]setpts=PTS-STARTPTS,fps=30,format=yuv420p{_edge_freeze(a, b, edges)}[v{k}]")
                fades = (",afade=t=in:d=0.015" if a > 0 else "") + (f",afade=t=out:st={b - a - 0.015:.3f}:d=0.015" if b else "")
                fc.append(f"[{n}:a]asetpts=PTS-STARTPTS,aresample=48000{fades}[a{k}]")   # 이음매 '틱' 소리 막기
            else:
                inputs += ["-i", str(s[1])]
                fc.append(f"[{n}:v]setpts=PTS-STARTPTS,format=yuv420p[v{k}]")
                fc.append(f"[{n}:a]asetpts=PTS-STARTPTS[a{k}]")
            labels.append(f"[v{k}][a{k}]")
            k += 1
        fc.append("".join(labels) + f"concat=n={k}:v=1:a=1[v][a]")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
    placed, shift = [], 0.0
    for i, (t, group) in enumerate(cuts_at):
        durs = [real_dur.get((i, j), c["end"] - c["start"]) for j, c in enumerate(group)]
        placed.append((round(t + shift, 2), "+".join(c["id"] for c in group), round(sum(durs), 2)))
        shift += sum(durs)
    _write_srt(work, cuts_at, real_dur, out.with_suffix(".srt"))
    return placed


def _duration(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def _write_srt(work: Path, cuts_at: list, real_dur: dict, srt: Path) -> None:
    """유튜브용 SRT를 최종 영상 시각으로 쓴다 (2026-12-11: subs.ass는 인터뷰를 끼우기 전 시각이라
    ass2srt로 만든 SRT가 인터뷰 길이만큼(8~24초) 앞당겨져 있었다). 인터뷰 말도 클립 text로 넣는다."""
    import re
    def sec(t):
        h, m, x = t.split(":")
        return int(h) * 3600 + int(m) * 60 + float(x)
    def fmt(x):
        ms = round(x * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    ivs = []   # (본편 시각, 이 자리에 들어간 클립들 [(길이, 글)])
    for i, (t, group) in enumerate(cuts_at):
        ivs.append((t, [(real_dur.get((i, j), c["end"] - c["start"]), c.get("text", ""), c.get("subs") or c.get("srt_lines") or [])
                        for j, c in enumerate(group)]))
    def out_t(x):   # 본편 시각 → 최종 시각 (그 앞에 들어간 인터뷰 길이만큼 밀림)
        return x + sum(sum(d for d, _, _ in g) for t, g in ivs if t <= x + 1e-6)
    rows = []
    for line in (work / "subs.ass").read_text(encoding="utf-8").splitlines():
        if not line.startswith("Dialogue:"):
            continue
        parts = line.split(",", 9)
        if parts[3] != "Cap":
            continue
        text = re.sub(r"\{[^}]*\}", "", parts[9]).replace("\\N", "\n").replace("\\h", " ").strip()
        if text:
            a, b = sec(parts[1]), sec(parts[2])
            seam = [t for t, _ in ivs if a < t <= min(b, a + 0.5)]
            if seam:   # 자막이 이음매보다 조금 먼저 시작해도 인터뷰 뒤 문장이면 이음매 뒤에서 시작한다 (2026-12-24)
                a = seam[0] + 0.001
            rows.append((out_t(a), out_t(a) + (b - a), text))
    shift = 0.0
    for t, g in ivs:
        at = t + shift
        for d, txt, subs in g:
            if subs:   # 석학 인용: 번역 자막 줄을 그대로 넣는다 (2026-12-21)
                rows += [(at + a, at + min(b, d), s) for a, b, s in subs if a < d]
            elif txt:
                rows.append((at, at + d, txt))
            at += d
        shift += sum(d for d, _, _ in g)
    rows.sort()
    with open(srt, "w", encoding="utf-8") as f:
        for n, (a, b, txt) in enumerate(rows, 1):
            f.write(f"{n}\n{fmt(a)} --> {fmt(b)}\n{txt}\n\n")
    print(f"  유튜브 자막(최종 시각): {srt}")


def _item_clips(it: dict, cat: dict) -> list[dict]:
    """계획 항목의 클립 목록. {"clip": id} 하나, 또는 몽타주 {"clips": [id 또는 즉석 클립, ...]}.
    즉석 클립은 대본(data/interviews/*.sentences.txt)에서 찾은 구간을 목록에 없어도 바로 쓴다:
    {"video", "start", "end", "label"[, "keep_h", "fix", "id"]}. "at": "hook"이면 콜드 오픈 바로 뒤에 넣는다. "bg"는 audio 모드 클립 배경 (2026-11-21)."""
    refs = it.get("clips") or [it["clip"]]
    out = []
    for k, r in enumerate(refs):
        if isinstance(r, str):
            c = cat.get(r)
            if not c:
                print(f"  [인터뷰] 목록에 없는 클립: {r}")
                continue
            c = dict(c)
        else:
            c = {"mode": "video", "keep_h": KEEP_MAX if str(r.get("video", "")).startswith("yt_") else 0,
                 "id": f"at{it['at']}_{k}", **r}
        if it.get("bg") and len(refs) == 1:
            c["bg"] = it["bg"]
        out.append(c)
    return out


def scan_overlays(src: Path, start: float, end: float, fps: float = 2.0) -> dict:
    """유튜브본 클립에 구워진 글자 위치를 잰다 (2026-11-21).

    유튜브본은 아래 자막 말고도 강조 글씨·질문 상자가 높이 72~85%에 뜨거나, 가운데에 질문 상자가 뜬다.
    0.5초마다 프레임을 뽑아 글자 상자를 찾고(RapidOCR 검출만), 아래쪽 글자를 다 잘라낼 keep_h와
    가운데·위쪽 글자가 뜬 프레임 비율을 돌려준다. keep_h가 KEEP_MIN보다 작아야 하면 too_low."""
    import numpy as np
    from rapidocr import RapidOCR   # pip install rapidocr (검출 모델만 쓴다)
    eng = RapidOCR()
    W, H = 960, 540
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", str(src),
                          "-vf", f"fps={fps},scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    top_cut, center, upper = 1.0, 0, 0
    for f in frames:
        boxes = eng(np.ascontiguousarray(f), use_det=True, use_cls=False, use_rec=False).boxes
        boxes = [] if boxes is None else boxes
        c_hit = u_hit = False
        for b in boxes:
            ys = [p[1] / H for p in b]
            y0, y1 = min(ys), max(ys)
            if y1 - y0 < 0.02:
                continue
            cy = (y0 + y1) / 2
            if cy > 0.6:
                top_cut = min(top_cut, y0)
            elif cy < 0.09:
                u_hit = True
            else:
                c_hit = True
        center += c_hit
        upper += u_hit
    n = max(1, len(frames))
    kh = min(KEEP_MAX, int(top_cut * 1080) - 14) // 2 * 2
    return {"keep_h": max(kh, KEEP_MIN), "too_low": kh < KEEP_MIN,
            "center_text": round(center / n, 2), "top_text": round(upper / n, 2)}


KEEP_MAX, KEEP_MIN = 890, 760   # 890 = 자막 띠 위, 760보다 더 자르면 화면이 너무 커져 흐려진다


def main():
    import argparse
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("index", help="인터뷰 영상을 음성 인식해 문장 목록을 만든다")
    a.add_argument("videos", nargs="+")
    a.add_argument("--out", default="data/interviews")
    b = sub.add_parser("insert", help="렌더한 본편에 인터뷰 클립을 끼워 넣는다")
    b.add_argument("video")
    b.add_argument("-o", "--out", required=True)
    b.add_argument("--work", required=True)
    b.add_argument("--plan", required=True)
    b.add_argument("--assets", required=True)
    b.add_argument("--catalog", default="data/interview_clips.json")
    b.add_argument("--words", default="data/interviews")
    b.add_argument("--bg-lib", help="배경으로 깔 자료 영상 폴더 (클립의 bg)")
    c = sub.add_parser("scan", help="클립 목록의 유튜브본 클립마다 구워진 글자를 재서 keep_h·screen 표시를 적는다")
    c.add_argument("--assets", required=True, help="인터뷰 영상 폴더")
    c.add_argument("--catalog", default="data/interview_clips.json")
    c.add_argument("--all", action="store_true", help="이미 잰 클립도 다시 잰다")
    x = ap.parse_args()
    if x.cmd == "index":
        for v in x.videos:
            print("ok", index(Path(v), Path(x.out)))
    elif x.cmd == "scan":
        cat = Path(x.catalog)
        clips = json.loads(cat.read_text(encoding="utf-8"))
        for cl in clips:
            if cl.get("mode") != "video" or not cl["video"].startswith("yt_") or ("screen" in cl and not x.all):
                continue
            r = scan_overlays(Path(x.assets) / cl["video"], cl["start"], cl["end"])
            cl["keep_h"] = r["keep_h"]
            cl["screen"] = r
            print(cl["id"], r, flush=True)
            cat.write_text(json.dumps(clips, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        plan = json.loads(Path(x.plan).read_text(encoding="utf-8"))
        placed = insert(Path(x.video), Path(x.work), plan, Path(x.assets), Path(x.catalog), Path(x.out), Path(x.words),
                        Path(x.bg_lib) if x.bg_lib else None)
        for p in placed:
            print("  인터뷰", p)
        print("ok", x.out)


if __name__ == "__main__":
    sys.exit(main())
