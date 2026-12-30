"""편집 계획을 실제 클립 순서(타임라인)로 바꾼다.

결과 순서: 콜드 오픈(hooks) → 인트로 범퍼 → 본편
모든 경계는 프레임 단위로 맞춰서 영상과 오디오 길이가 어긋나지 않게 한다.
"""
from dataclasses import dataclass, field

from .cuts import PAD_END, Sentence, keep_ranges

FPS = 30
END_TAIL = 0.6  # 영상 마지막 말("고맙습니다") 뒤에 남기는 여운
BUMPER_SEC = 1.4

# 줌은 꼭 필요한 곳에만: 콜드 오픈은 문장마다 한 번 바꾸고, 본편은 계획의 punch 문장에서만 당긴다.
# 화면 전환은 슬라이드와 자료 화면이 맡는다.
ZOOM_WIDE = 1.0
ZOOM_TIGHT = 1.10
HOOK_ZOOMS = (1.0, 1.12)
SHOT_MIN = 8.0        # 긴 구간은 문장 경계에서 클립을 나눈다 (줌 지정 단위)
SHOT_MAX = 14.0


def snap(t: float) -> float:
    return round(round(t * FPS) / FPS, 4)


@dataclass
class Clip:
    kind: str            # "hook" | "bumper" | "body"
    src_start: float
    src_end: float
    zoom: float = 1.0
    out_start: float = 0.0
    joined: bool = False  # 원본에서 앞 클립과 바로 이어지면 True (오디오 페이드를 넣지 않는다)
    chapter: int | None = None  # 이 클립에서 챕터가 시작되면 챕터 번호
    speed: float = 1.0   # 배속 (대본에 [1.25배속]처럼 적힌 구간)

    @property
    def src_dur(self) -> float:
        return round(self.src_end - self.src_start, 4)

    @property
    def dur(self) -> float:
        """출력 영상에서의 길이 (배속이면 짧아진다). 프레임에 맞춘다."""
        return snap(self.src_dur / self.speed) if self.speed != 1.0 else self.src_dur

    def to_out(self, src_t: float) -> float:
        """이 클립 안의 원본 시각을 출력 시각으로."""
        return self.out_start + (src_t - self.src_start) / self.speed


@dataclass
class Timeline:
    clips: list[Clip] = field(default_factory=list)

    @property
    def duration(self) -> float:
        return self.clips[-1].out_start + self.clips[-1].dur if self.clips else 0.0


def _sentence_span(sentences: list[Sentence], a: int, b: int) -> tuple[float, float]:
    a, b = max(0, a), min(len(sentences) - 1, b)
    return sentences[a].start, sentences[b].end


def _shots(a: float, b: float, sentence_starts: list[float], word_starts: list[float],
           shot_min: float = SHOT_MIN, shot_max: float = SHOT_MAX) -> list[tuple[float, float]]:
    """하나로 이어진 구간 [a, b]를 줌을 바꿀 샷들로 나눈다. 문장 경계를 우선으로 쓴다."""
    cands = sorted({(t, True) for t in sentence_starts if a + 1.0 < t < b - 1.0}
                   | {(t, False) for t in word_starts if a + 1.0 < t < b - 1.0})
    shots, cur = [], a
    for t, at_sentence in cands:
        held = t - cur
        if held >= shot_min and (at_sentence or held >= shot_max):
            shots.append((cur, t))
            cur = t
    shots.append((cur, b))
    return shots


def build(words: list[dict], sentences: list[Sentence], plan: dict,
          silences: list[tuple[float, float]] = ()) -> Timeline:
    tl = Timeline()
    sentence_starts = [s.start for s in sentences]
    word_starts = [w["s"] for w in words]

    speed_at: dict[int, float] = {}
    for sp in plan.get("speed", []):
        for i in range(sp["from"], sp["to"] + 1):
            speed_at[i] = float(sp["rate"])

    # 1. 콜드 오픈 (본편과 같은 배속으로: 하이라이트만 느리게 들리면 어색하다)
    for k, h in enumerate(plan["hooks"]):
        s, e = _sentence_span(sentences, h["from"], h["to"])
        for a, b in keep_ranges(words, s, e, silences):
            tl.clips.append(Clip("hook", a, b, zoom=HOOK_ZOOMS[k % 2], speed=speed_at.get(h["from"], 1.0)))

    # 2. 인트로 범퍼 (콜드 오픈이 있을 때만)
    if tl.clips:
        first = sentences[0].start if sentences else 0.0
        tl.clips.append(Clip("bumper", first, first + BUMPER_SEC))

    # 3. 본편: skip 구간을 빼고, 챕터 시작 문장을 표시한다
    skipped = set()
    for sk in plan["skip"]:
        skipped.update(range(sk["from"], sk["to"] + 1))
    chapter_at = {c["from"]: n for n, c in enumerate(plan["chapters"])}

    # 문장 옮기기 (2026-12-07): "move": [{"from": a, "to": b, "before": c}] → a~b 문장을 c 문장 바로 앞으로
    # (시청 지속을 위해 '이 영상을 참조해 주세요' 같은 CTA를 끝으로 보낼 때). 원본 시각 순서가 바뀐다
    order = list(sentences)
    for mv in plan.get("move", []):
        chunk = [x for x in order if mv["from"] <= x.idx <= mv["to"]]
        order = [x for x in order if not (mv["from"] <= x.idx <= mv["to"])]
        k = next((n for n, x in enumerate(order) if x.idx == mv["before"]), len(order))
        order[k:k] = chunk

    body: list[list] = []  # [시작, 끝, 챕터번호, 배속]
    for s in order:
        if s.idx in skipped:
            continue
        rate = speed_at.get(s.idx, 1.0)
        # 문장 끝 단어의 여운이 잘리지 않게 끝에 여유를 둔다 (영상 마지막 문장은 조금 더)
        tail = END_TAIL if s.idx == order[-1].idx else PAD_END
        rngs = keep_ranges(words, s.start, s.end + tail, silences)
        if rngs and s.idx == order[-1].idx:
            rngs[-1] = (rngs[-1][0], max(rngs[-1][1], s.end + END_TAIL))
        for i, (a, b) in enumerate(rngs):
            chapter = chapter_at.get(s.idx) if i == 0 else None
            if body and body[-1][0] <= a <= body[-1][1] + 0.05:
                # 원본에서 바로 이어지는 구간: 챕터/배속 경계가 아니면 합치고, 경계면 겹침만 없앤다
                if chapter is None and rate == body[-1][3]:
                    body[-1][1] = max(body[-1][1], b)
                    continue
                body[-1][1] = min(body[-1][1], a)
            body.append([a, b, chapter, rate])

    punch = [(sentences[i].start, sentences[i].end) for i in plan.get("punch", []) if 0 <= i < len(sentences)]
    for a, b, chapter, rate in body:
        for j, (sa, sb) in enumerate(_shots(a, b, sentence_starts, word_starts)):
            mid = (sa + sb) / 2
            zoom = ZOOM_TIGHT if any(ps <= mid < pe for ps, pe in punch) else ZOOM_WIDE
            tl.clips.append(Clip("body", sa, sb, zoom=zoom, chapter=chapter if j == 0 else None, joined=j > 0,
                                 speed=rate))

    # 문장 단위로 따로 잘라서 생긴 겹침을 정리하고 프레임에 맞춘다
    t = 0.0
    for c in tl.clips:
        c.src_start, c.src_end = snap(c.src_start), snap(c.src_end)
        if c.src_end - c.src_start < 1 / FPS:
            c.src_end = c.src_start + 1 / FPS
        c.out_start = snap(t)
        t += c.dur
    return tl


TAIL_MAX = 0.40   # 말끝 여운을 되살리는 최대 길이 (초)


TAIL_THR = 5      # 바닥 잡음보다 이만큼(dB) 위까지를 말끝 여운으로 본다 (2026-12-26 '끄트머리 잘리는 것 살려 달라': 8 → 5)
TAIL_PAD = 0.08   # 여운이 잦아든 뒤 더 남기는 길이 (0.04 → 0.08)
TAIL_REST = 0.05  # 조용한 데서 끝난 클립 뒤에 남기는 길이


JOIN_GAP = 0.10   # 클립 사이 틈이 이보다 짧으면 자르지 않고 잇는다


def trim_skips(tl: "Timeline", sentences: list, skips: list) -> int:
    """계획 skip으로 뺀 문장의 첫·끝소리가 앞뒤 클립 여유분에 묻어 들어오지 않게 한다
    (2026-12-30 냄새·두피염 짧은 판: '냄새 / 있지만' 자투리가 소리와 자막에 남았다)."""
    n, out = 0, {i for sk in skips for i in range(sk["from"], sk["to"] + 1)}
    for x in (x for x in sentences if x.idx in out):
        for c in tl.clips:
            if c.kind != "body":
                continue
            if c.src_start < x.start < c.src_end <= x.end:
                c.src_end = max(c.src_start + 1 / FPS, int((x.start - 0.05) * FPS) / FPS)
                n += 1
            elif x.start <= c.src_start < x.end < c.src_end:
                c.src_start = -int(-x.end * FPS // 1) / FPS
                n += 1
    t = 0.0
    for c in tl.clips:
        c.out_start = snap(t)
        t += c.dur
    return n


def close_small_gaps(tl: "Timeline", hard_holes: list) -> int:
    """낱말 사이 0.03~0.1초짜리 틈은 잘라 봐야 길이는 안 줄고, 말 한가운데에 페이드만 생겨 말끝이 먹힌다
    (2026-12-26 모낭염 재발편 '똑같죠 / 근데', '올라오거든요' 7곳). 계획 컷·군말 구간이 아니면 그대로 잇는다."""
    n = 0
    for c, nxt in zip(tl.clips, tl.clips[1:]):
        if c.kind != "body" or nxt.kind != "body" or nxt.joined:
            continue
        gap = nxt.src_start - c.src_end
        if abs(gap) < 0.005 and c.speed == nxt.speed:
            nxt.joined = True   # 원본에서 바로 이어지는데(줌·챕터만 바뀜) 소리 페이드가 들어가 말이 눌렸다
            n += 1
            continue
        if nxt.chapter is not None:
            continue
        if 0 < gap <= JOIN_GAP and c.speed == nxt.speed and c.zoom == nxt.zoom \
                and not any(a < nxt.src_start and z > c.src_end for a, z in hard_holes):
            c.src_end = nxt.src_start
            nxt.joined = True
            n += 1
    t = 0.0
    for c in tl.clips:
        c.out_start = snap(t)
        t += c.dur
    return n


def extend_tails(tl: "Timeline", env, hop: float, floor_db: float, hard_holes: list, nonspeech: list,
                 words: list | None = None) -> int:
    """말끝 여운 살리기 (2026-12-12 사용자: '말끝이 조금 잘린 것들이 있다').
    인식기 단어 끝 시각이 이르고 무음 기준(-42dB)보다 작은 '-요/-다' 꼬리는 무음으로 잘렸다.
    클립 끝 뒤 소리가 바닥 잡음+8dB 위로 남아 있다가 TAIL_MAX 안에 잦아들면 그만큼 늘린다.
    계속 소리가 이어지는 곳(군말·끈 모음)이나 군말·계획 컷·숨소리 구간, 다음에 쓰는 원본 구간에는 들어가지 않는다."""
    import numpy as np
    thr = floor_db + TAIL_THR
    starts = sorted(c.src_start for c in tl.clips if c.kind in ("body", "hook"))
    n = 0
    for i, c in enumerate(tl.clips):
        if c.kind not in ("body", "hook"):
            continue
        nxt = tl.clips[i + 1] if i + 1 < len(tl.clips) else None
        if nxt is not None and nxt.joined:
            continue
        b = c.src_end
        # 클립 끝이 이미 계획 컷·군말 구간 안에 들어가 있으면 (낱말 끝 시각이 컷 시작보다 조금 늦을 때) 구간 시작으로 당기고
        # 늘리지 않는다 (2026-12-25: 여운 늘리기가 컷 안의 '좀'을 0.2~0.3초 도로 살렸다)
        inside = [a for a, z in hard_holes if a < b <= z + 0.01 and a > c.src_start + 0.1]
        if inside:
            c.src_end = snap(max(inside))
            continue
        later = [x for x in starts if x >= b - 0.01]
        limit = min(later[0] - 0.03 if later else 1e9, b + TAIL_MAX)
        for a, z in list(hard_holes) + list(nonspeech):
            if a >= b - 0.01:
                limit = min(limit, a)
        if c.kind == "hook" and not (i + 1 < len(tl.clips) and tl.clips[i + 1].kind == "hook"):
            # 훅 끝은 바로 뒤 문장 첫말('이런 얘기를')까지 딸려 오지 않게 한다 (2026-12-29)
            limit = min([limit] + [w["s"] for w in words or [] if w["s"] >= b - 0.05])
        k = int(round(b / hop))
        t = b
        decayed = False
        while t < limit and k < len(env):
            if env[k] <= thr:
                decayed = True
                break
            k += 1
            t += hop
        if decayed and t - b >= 0.04:
            c.src_end = snap(min(limit, t + TAIL_PAD))
            n += 1
        elif decayed and limit - b >= 0.03:
            # 이미 조용한 데서 끝난 클립도 숨 한 번만큼 남긴다 (말끝이 바짝 잘린 느낌, 2026-12-26)
            c.src_end = snap(min(limit, b + TAIL_REST))
    t = 0.0
    for c in tl.clips:
        c.out_start = snap(t)
        t += c.dur
    return n


SNAP_FWD = 0.5    # 클립 끝을 소리 골짜기까지 미는 최대 길이 (초)
SNAP_BACK = 0.3   # 클립 시작을 소리 골짜기까지 당기는 최대 길이
SNAP_LOUD = 18    # 바닥 잡음보다 이만큼(dB) 크면 '소리 한가운데서 잘렸다'고 본다
SNAP_JOIN = 0.8   # 골짜기가 없으면 다음 클립까지 이만큼 안이면 이어 붙인다
SNAP_DROP = 8     # 골짜기가 지금 자리보다 이만큼 작아야 옮긴다


def snap_quiet(tl: "Timeline", env, hop: float, floor_db: float, hard_holes: list) -> int:
    """소리 한가운데서 잘린 이음매를 가까운 소리 골짜기(단어 사이)로 옮긴다 (2026-12-16 사용자: '왜 말을 다 잘라먹지').
    전체 인식이 '이제·뭐' 같은 말을 빼먹으면 단어 사이 공백 컷이 그 말 한가운데에 떨어져 앞 단어 끝까지 잘렸다
    (v1 이음매 69곳이 바닥+20dB 넘는 소리 위에서 끊김). 끝은 앞으로, 시작은 뒤로 골짜기를 찾되
    다음에 쓰는 원본 구간과 계획 컷·군말 구간(0.12초 넘게)에는 들어가지 않는다."""
    import numpy as np
    env = np.asarray(env)
    loud = floor_db + SNAP_LOUD
    body = [c for c in tl.clips if c.kind in ("body", "hook")]
    n = 0

    def lvl(t):
        k = int(round(t / hop))
        return float(env[max(0, k - 1):k + 2].max()) if 0 <= k < len(env) else -120.0

    for i, c in enumerate(tl.clips):
        if c.kind not in ("body", "hook"):
            continue
        nxt = tl.clips[i + 1] if i + 1 < len(tl.clips) else None
        if not (nxt is not None and nxt.joined) and lvl(c.src_end) > loud:
            b = c.src_end
            lim = b + SNAP_FWD
            for x in body:
                if x is not c and x.src_start >= b - 0.01:
                    lim = min(lim, x.src_start - 0.03)
            for a, z in hard_holes:
                if a >= b - 0.01:
                    lim = min(lim, a + 0.12)
            k0, k1 = max(0, int(round(b / hop))), min(len(env), int(round(lim / hop)))
            if c.kind == "hook" and not (nxt is not None and nxt.kind == "hook"):
                # 훅의 맨 끝은 앞으로 가면 다음 문장 첫말('이런 얘기를')이 딸려 온다: 바로 앞 골짜기에서 끊는다 (2026-12-29)
                k0, k1 = max(0, int(round((b - 0.2) / hop))), min(len(env), int(round((b + 0.03) / hop)))
            k = k0 + int(np.argmin(env[k0:k1])) if k1 > k0 + 1 else -1
            if k >= 0 and env[k] < lvl(b) - SNAP_DROP:
                c.src_end = snap(k * hop + 0.02)
                n += 1
            elif nxt is not None and nxt.kind == c.kind and 0 < nxt.src_start - b <= SNAP_JOIN \
                    and not any(a < nxt.src_start and b < z for a, z in hard_holes):
                # 쉼 없이 이어 말한 짧은 말('이제·뭐')을 빼면 앞 단어 끝이 잘린다: 빼지 않고 이어 붙인다
                c.src_end = nxt.src_start
                nxt.joined = True
                n += 1
        if not c.joined and lvl(c.src_start) > loud:
            a0 = c.src_start
            lim = a0 - SNAP_BACK
            for x in body:
                if x is not c and x.src_end <= a0 + 0.01:
                    lim = max(lim, x.src_end + 0.03)
            for a, z in hard_holes:
                if z <= a0 + 0.01:
                    lim = max(lim, z - 0.12)
            k0, k1 = max(0, int(round(lim / hop))), min(len(env), int(round(a0 / hop)))   # 0초 앞·끝 뒤로 나가면 빈 구간 (2026-12-24)
            if k1 > k0 + 1:
                k = k0 + int(np.argmin(env[k0:k1]))
                if env[k] < lvl(a0) - SNAP_DROP:
                    c.src_start = snap(k * hop)
                    n += 1
    t = 0.0
    for c in tl.clips:
        c.out_start = snap(t)
        t += c.dur
    return n
