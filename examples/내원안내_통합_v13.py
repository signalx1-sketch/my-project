"""내원안내 통합 v13 (2026-12-23 사용자: '내원하고 싶어서 안달 날 정도로', 개선안 1~5 전부. 전화 상담을 한 번 한 사람에게 보내는 영상).
v10 위에 한 번에 다시 만든다 (v12 = 몽타주+질문 문구+인터뷰 6자리). v13은 그 위에
  1. 몽타주 '95% 나았다고?' 동안 실제 치료 사례 전후 사진 (아토피 2017.2→2018.1, 주사 2010.5→9)
  2. 몽타주 바로 뒤 원장님 약속 화면: '완치는 충분히 가능합니다' + '다 나을 때까지 … 무제한으로 별도 비용을 받지 않고'
     (v10에서 원장님 목소리를 가져온다) + 큰 글자 '무제한 내원 / 추가 비용 없음 / 효과 없으면 전액 환불'
  3. 원장 소개·채널 소개를 줄인다: '경희대 한의대 졸업'과 '2008년부터 만 16년'만 남김 (약 45초)
  4. 전화 상담 02-547-0175: 성공률 인터뷰 뒤·책임 지원제 설명 뒤 오른쪽 아래 카드, 끝인사 동안 끝 화면 + 3초 멈춤
  5. 영상에 구운 영어 약 이름 자막(Elidel, V-beam …)을 한글 자막으로 덮는다. 설명란 챕터는 `챕터.txt`로
시각은 모두 v10 기준.
  python3 examples/내원안내_통합_v13.py v10.mp4 인터뷰폴더 v10.srt subs25.ass 사례사진폴더 출력.mp4"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "examples"))
import importlib
from autoedit import interviews as I, subtitles
V10 = importlib.import_module("내원안내_통합_v10_srt")
V11 = importlib.import_module("내원안내_통합_v11")
V12 = importlib.import_module("내원안내_통합_v12")

PHONE = "02-547-0175"
FONTS = ROOT / "assets" / "fonts"
SFX = ROOT / "assets" / "sfx"
GREEN, YELLOW, RED = "&H0088B752&", "&H0000E5FF&", "&H004040FF&"

# v10에서 뺄 구간 (원장 소개 줄이기): [시작, 끝) — 낱말 시각은 v10을 다시 인식해 잼
INTRO_CUTS = [(26.91, 32.20),    # 원장 소개를 네이버에 제 이름 치면 나오는 내용 갖고 왔습니다
              (34.94, 42.42),    # 중앙대학교 … 화장품학 석사를 했습니다
              (47.70, 79.35)]    # 더마허브인 경우에는 … 유튜브 … 참조하시면 좋을 것 같습니다
PROMISE = [(885.33, 886.70), (1061.45, 1068.84)]   # 완치는 충분히 가능합니다 / 다 나을 때까지 … 해드리고 있습니다
CTA_AT = [(847.35, "after"), (1087.66, "at")]      # 성공률 인터뷰 뒤, '따로 별도의 치료비를 받지 않습니다' 끝
END_FROM = 1309.47                                 # '추가로 궁금하신 부분은 유선으로'부터 끝 화면
END_HOLD = 3.0
CROSS_FIX = {"만 16년 더마허브인 경우에는 제가 환자를 보면서": "만 16년"}
ENGLISH = {"Elidel": "엘리델", "Protopic": "프로토픽", "Dupixent": "듀피젠트", "Rinvoq": "린버크",
           "V-beam": "브이빔", "Synergy": "시너지", "Genesis": "제네시스"}
CHAPTERS = [  # (v10 자막 줄 머리, 제목)
    ("우선 저희 병원 치료 적응증에", "이런 분이 오시면 좋습니다"), ("저희 병원 치료 부적응증", "이런 분은 오지 않으셔도 됩니다"),
    ("저희 병원 치료가 효과가 있는 이유", "다른 곳에서 안 나았는데 여기선 낫는 이유"), ("먹는 약은 이제 한약이죠", "치료 방법: 한약 · 환제 · 자윤수액"),
    ("간혹 스테로이드 관련해서", "스테로이드는 끊어야 하나요"), ("내원 관리 치료에 대해서", "내원 관리 치료"),
    ("치료 기간은 얼마나 걸릴까요", "치료 기간은 얼마나 걸리나요"), ("비대면 환자분들이나", "비대면 · 지방 환자 치료 기간"),
    ("치료가 과연 되나요", "치료 성공률 92~95%"), ("그리고 치료 불가능한 질환이", "치료가 안 되는 질환"),
    ("그럼 이제 완치는 되냐", "완치와 재발"), ("건 치료 비용인데", "치료 비용"), ("책임 지원제라는 게", "책임 지원제: 나을 때까지 무제한"),
    ("일상 관리에 대해서", "일상 관리"), ("화장품 관련해서 문의가", "화장품은 써도 되나요")]


def ass_header():
    st = subtitles.CAPTION_STYLES[subtitles.DEFAULT_CAPTION_STYLE]
    return subtitles.HEADER.format(cap=st["font"], capline=st["line"], big="Pretendard ExtraBold")


def ev(layer, a, b, style, text):
    return f"Dialogue: {layer},{subtitles.ts(a)},{subtitles.ts(b)},{style},,0,0,0,,{text}"


def em(text, color):
    return re.sub(r"\*\*(.+?)\*\*", lambda m: "{\\c" + color + "}" + m.group(1) + "{\\c&H00FFFFFF&}", text)


# ---------- 사례 전후 사진 ----------
def case_panel(before: Path, after: Path, crop_w: int, labels, title: str, out: Path):
    from PIL import Image, ImageDraw, ImageFont
    H, pad, lab_h = 500, 14, 58
    ims = []
    for p in (before, after):
        im = Image.open(p).convert("RGB")
        im = im.crop((0, 0, crop_w, im.height))
        ims.append(im.resize((round(im.width * H / im.height), H), Image.LANCZOS))
    w = sum(i.width for i in ims) + pad * 3
    h = H + pad * 2 + lab_h + 62
    can = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(can)
    d.rounded_rectangle((0, 62, w - 1, h - 1), 18, fill=(255, 255, 255, 255))
    f_lab = ImageFont.truetype(str(FONTS / "Pretendard-ExtraBold.otf"), 34)
    f_tit = ImageFont.truetype(str(FONTS / "Pretendard-ExtraBold.otf"), 36)
    tw = d.textlength(title, font=f_tit)
    d.rounded_rectangle(((w - tw) / 2 - 22, 0, (w + tw) / 2 + 22, 56), 12, fill=(82, 183, 136, 255))
    d.text((w / 2, 28), title, font=f_tit, fill="white", anchor="mm")
    x = pad
    for im, (lab, col) in zip(ims, labels):
        can.paste(im, (x, 62 + pad))
        d.rounded_rectangle((x, 62 + pad + H + 8, x + im.width, 62 + pad + H + lab_h), 10, fill=col)
        d.text((x + im.width / 2, 62 + pad + H + 8 + (lab_h - 8) / 2), lab, font=f_lab, fill="white", anchor="mm")
        x += im.width + pad
    can.save(out)
    return w, h


# ---------- 원장님 약속 화면 ----------
def promise_bg(out: Path):
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("RGB", (1920, 1080), (14, 17, 16))
    glow = Image.new("RGB", (1920, 1080), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((560, 160, 1360, 920), fill=(30, 80, 58))
    glow = glow.filter(ImageFilter.GaussianBlur(220))
    im = Image.blend(im, Image.eval(glow, lambda v: v), 0.55)
    ImageDraw.Draw(im).rectangle((0, 0, 1919, 1079), outline=(82, 183, 136), width=10)
    im.save(out)


def render_promise(v10: Path, tmp: Path, target: float):
    """원장님 약속 두 문장 + 큰 글자 세 줄. 길이와 자막 줄을 돌려준다."""
    parts, dur, rows = [], [], []
    for k, (a, b) in enumerate(PROMISE):
        a2, b2 = I._quiet_cut(v10, a, before=0.2, after=0.15), I._quiet_cut(v10, b, before=0.1, after=0.2)
        p = tmp / f"promise_{k}.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{a2:.3f}", "-to", f"{b2:.3f}", "-i", str(v10),
                        "-vn", "-ac", "2", "-ar", "48000", "-af", "afade=t=in:d=0.02,areverse,afade=t=in:d=0.03,areverse", str(p)], check=True)
        parts.append(p)
        dur.append(I._duration(p))
    gap, tail = 0.45, 1.8
    s2 = dur[0] + gap
    total = s2 + dur[1] + tail
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(parts[0]), "-i", str(parts[1]), "-filter_complex",
                    f"[0]apad=pad_dur={gap}[x];[x][1]concat=n=2:v=0:a=1,apad=pad_dur={tail}[a]", "-map", "[a]", "-t", f"{total:.3f}",
                    str(tmp / "promise.wav")], check=True)
    o = PROMISE[1][0]
    rows = [(0.02, dur[0], "완치는 충분히 가능합니다"),
            (s2, s2 + 1064.62 - o, "다 나을 때까지 환자분들이 이 정도면 됐다"),
            (s2 + 1064.62 - o, s2 + 1067.56 - o, "할 때까지 무제한으로 별도 비용을 받지 않고"),
            (s2 + 1067.56 - o, s2 + dur[1], "치료를 해드리고 있습니다")]
    rows = [(a, min(b, rows[i + 1][0]) if i + 1 < len(rows) else b, t) for i, (a, b, t) in enumerate(rows)]
    big = [(0.0, 300, 92, "완치, **충분히 가능합니다**", GREEN),
           (s2 + 1065.20 - o, 520, 84, "나을 때까지 **무제한 내원**", YELLOW),
           (s2 + 1066.26 - o, 640, 84, "상한 넘으면 **추가 비용 없음**", YELLOW),
           (s2 + dur[1] - 0.1, 760, 84, "효과 없으면 **전액 환불**", YELLOW)]
    evs = [ev(3, 0, total, "Hook", "{\\an8\\pos(960,150)\\fs44\\bord5\\c" + GREEN + "}스킨룩스 한의원 원장의 약속")]
    for t0, y, fs, txt, col in big:
        evs.append(ev(4, t0, total, "Hook", f"{{\\an5\\pos(960,{y})\\fs{fs}\\fad(120,0)\\fscx125\\fscy125\\t(0,150,\\fscx100\\fscy100)}}" + em(txt, col)))
    evs.append(ev(4, s2 + dur[1] - 0.1, total, "Hook", "{\\an5\\pos(960,850)\\fs34\\bord3\\fad(120,0)}* 2년 프로그램 · 책임 지원제 기준"))
    for a, b, t in rows:
        evs.append(ev(2, a, b, "Cap", subtitles.esc(t)))
    ass = tmp / "promise.ass"
    ass.write_text(ass_header() + "\n".join(evs) + "\n", encoding="utf-8")
    promise_bg(tmp / "promise_bg.png")
    out = tmp / "promise.mp4"
    gain = target - I._loudness(tmp / "promise.wav")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", f"{total:.3f}", "-i", str(tmp / "promise_bg.png"),
                    "-i", str(tmp / "promise.wav"), "-vf", f"ass={ass}:fontsdir={FONTS},format=yuv420p,fade=t=in:d=0.2",
                    "-af", f"volume={max(-6, min(6, gain)):.2f}dB", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", str(out)], check=True)
    pops = [t0 for t0, *_ in big[1:]]
    return out, total, rows, pops


# ---------- 구운 영어 약 이름 덮기 ----------
def box_of(text: str, tmp: Path, k: int):
    """Cap 자막 상자가 화면에서 차지하는 범위 (libass로 그려서 잰다)."""
    import numpy as np
    a = tmp / f"m{k}.ass"
    a.write_text(ass_header() + ev(0, 0, 1, "Cap", subtitles.esc(text)) + "\n", encoding="utf-8")
    png = tmp / f"m{k}.png"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=white:s=1920x1080:d=1",
                    "-vf", f"ass={a}:fontsdir={FONTS}", "-frames:v", "1", str(png)], check=True)
    from PIL import Image
    x = np.asarray(Image.open(png).convert("L"))
    ys, xs = np.where(x < 250)
    return xs.min(), ys.min(), xs.max(), ys.max()


def patch_events(rows, tmp: Path):
    evs = []
    for k, (a, b, old, *given) in enumerate(rows):
        new = given[0] if given else old
        for e, kr in ENGLISH.items():
            new = new.replace(e, kr)
        new = new.replace("사이폴 이소티논", "사이폴, 이소티논")
        o, n = box_of(old.replace("\n", " "), tmp, 2 * k), box_of(new.replace("\n", " "), tmp, 2 * k + 1)
        x0, y0, x1, y1 = min(o[0], n[0]) - 3, min(o[1], n[1]) - 3, max(o[2], n[2]) + 3, max(o[3], n[3]) + 3
        evs.append(ev(6, a, b, "Cap", f"{{\\an7\\pos({x0},{y0})\\p1\\bord0\\shad0\\1c&H141414&\\1a&H00&}}"
                                       f"m 0 0 l {x1 - x0} 0 {x1 - x0} {y1 - y0} 0 {y1 - y0}{{\\p0}}"))
        evs.append(ev(7, a, b, "Cap", "{\\3a&HFF&\\4a&HFF&}" + subtitles.esc(new)))
    return evs


def main(v10, lib, srt_in, subs25, case_dir, out):
    v10, lib, out, case_dir = Path(v10), Path(lib), Path(out), Path(case_dir)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        wd = tmp / "words"
        V12.merged_words(ROOT / "data" / "interviews", wd)
        target = I._loudness(v10)
        # 인터뷰 클립
        groups = []
        for at, clips in V12.GROUPS:
            rs = []
            for c in clips:
                gain = target - I._loudness(lib / c["video"], c["start"], c["end"] - c["start"])
                p = tmp / f"{c['id']}.mp4"
                I._render_clip(c, lib, wd, max(-12, min(12, gain)), p, tmp)
                rs.append((c, p, I._duration(p)))
            groups.append((at, rs))
        promise, pdur, prow, ppops = render_promise(v10, tmp, target)
        snap = lambda t: I._quiet_cut(v10, t, before=0.2, after=0.2)
        # 순서: 몽타주 → 약속 → 본편(소개 줄임, 인터뷰 끼움)
        segs = [("clip", p, d, c) for c, p, d in groups[0][1]] + [("promise", promise, pdur, None)]
        keep, prev = [], 0.0
        cut_starts = {snap(a) for a, b in INTRO_CUTS}
        for a, b in INTRO_CUTS:
            keep.append((prev, snap(a)))
            prev = snap(b)
        keep.append((prev, None))
        ins = {snap(at): rs for at, rs in groups[1:]}
        marks = sorted(ins)
        for a, b in keep:
            cur = a
            for m in marks:
                if a <= m and (b is None or m < b):
                    segs.append(("main", cur, m))
                    segs += [("clip", p, d, c) for c, p, d in ins[m]]
                    cur = m
            segs.append(("main", cur, b))
        # 출력 시각 계산
        vdur = I._duration(v10)
        t, timeline = 0.0, []
        for s in segs:
            d = s[2] if s[0] != "main" else ((s[2] or vdur) - s[1])
            timeline.append((s, t, d))
            t += d
        total = t + END_HOLD

        def out_t(x):   # v10 시각 → 출력 시각 (빠진 구간이면 None)
            for s, o, d in timeline:
                if s[0] == "main" and s[1] - 0.1 <= x < (s[2] or vdur) - 0.05:
                    return o + max(0.0, x - s[1])
            return None

        # ---- 겹쳐 쓰는 글자 (출력 시각) ----
        mont = [(o, d, s[3]) for s, o, d in timeline if s[0] == "clip" and s[3]["id"].startswith("v11a")]
        hook1_end = mont[2][0]
        mont_end = mont[-1][0] + mont[-1][1]
        evs = [ev(4, 0, hook1_end, "Hook", "{\\an5\\pos(960,330)\\fs116\\fad(0,150)\\fscx118\\fscy118\\t(0,160,\\fscx100\\fscy100)}"
                  "피부과·대학병원 다 다녀도\\N{\\c" + RED + "}안 나았다면?"),
               ev(4, hook1_end, mont_end, "Hook", "{\\an5\\pos(960,215)\\fs104\\fad(0,150)\\fscx118\\fscy118\\t(0,160,\\fscx100\\fscy100)}"
                  "그런데 여기서\\N{\\c" + YELLOW + "}95% 나았다고?")]
        # 전화 상담 카드 (오른쪽 아래)
        cta_times = []
        for at, how in CTA_AT:
            if how == "after":
                o = next(o + d for (s, o, d) in timeline if s[0] == "clip" and s[3]["id"] == "v12e2")
            else:
                o = out_t(at)
            cta_times.append(o)
            evs.append(ev(8, o, o + 7, "Hook", "{\\an3\\pos(1868,872)\\fs46\\bord0\\shad0\\fad(200,250)\\3c&H0088B752&\\4a&HFF&}"
                          "{\\p1\\1c&H0088B752&\\an3}m 0 0 l 660 0 660 92 0 92{\\p0}"))
            evs.append(ev(9, o, o + 7, "Hook", "{\\an3\\pos(1840,862)\\fs44\\bord0\\shad0\\fad(200,250)}전화 상담  {\\fs50}" + PHONE))
        # 끝 화면
        e0 = out_t(END_FROM)
        evs.append(ev(8, e0, total, "Hook", "{\\an7\\pos(0,0)\\p1\\bord0\\shad0\\1c&H0A0D0C&\\1a&H00&\\fad(300,0)}m 0 0 l 1920 0 1920 1080 0 1080{\\p0}"))
        evs.append(ev(9, e0, total, "Hook", "{\\an5\\pos(960,330)\\fs56\\bord4\\fad(300,0)}궁금한 점은 전화로 편하게 물어보세요"))
        evs.append(ev(9, e0 + 0.3, total, "Hook", "{\\an5\\pos(960,500)\\fs150\\bord8\\fad(250,0)\\fscx120\\fscy120\\t(0,180,\\fscx100\\fscy100)\\c"
                      + YELLOW + "}" + PHONE))
        evs.append(ev(9, e0 + 0.6, total, "Hook", "{\\an5\\pos(960,660)\\fs48\\bord4\\fad(250,0)}스킨룩스 한의원 · {\\c" + GREEN + "}비대면 진료 상담 가능"))
        # 영어 약 이름 덮기
        burned = sorted(V10.v10_rows(Path(subs25)))
        prow_out = []
        for i, (a, b, txt) in enumerate(burned):
            oa = out_t(a)
            if oa is None:
                continue
            seg = next((s, o, d) for s, o, d in timeline if s[0] == "main" and s[1] - 0.1 <= a < (s[2] or vdur) - 0.05)
            s_end = seg[0][2]
            if s_end is not None and s_end in cut_starts and b > s_end + 0.05:
                # 원장 소개를 줄인 이음매를 넘는 구운 줄: 남긴 말만 (곧 잘리는 줄이 잠깐 비치면 앞 줄을 그대로)
                new = CROSS_FIX.get(txt, burned[i - 1][2] if s_end - a < 0.3 else txt)
                prow_out.append((oa, seg[1] + seg[2], txt, new))
            elif any(e in txt for e in ENGLISH):
                ob = out_t(b - 0.02)
                prow_out.append((oa, ob if ob is not None else oa + (b - a), txt))
        evs += patch_events(prow_out, tmp)
        # 끝 화면이 덮는 원장님 말 자막은 끝 화면 위에 다시
        for a, b, txt in V11.read_srt(Path(srt_in)):
            if a >= END_FROM - 0.05:
                evs.append(ev(10, out_t(a), out_t(a) + (b - a), "Cap", subtitles.esc(txt)))
        ass = tmp / "over.ass"
        ass.write_text(ass_header() + "\n".join(evs) + "\n", encoding="utf-8")

        # ---- 사례 사진 ----
        pa = tmp / "case_a.png"
        case_panel(case_dir / "case2_raw_before.jpg", case_dir / "case2_raw_after.jpg", 510,
                   [("치료 전 2017.2", (200, 60, 60, 255)), ("치료 후 2018.1", (60, 150, 100, 255))], "실제 치료 사례 · 성인 아토피", pa)
        pb = tmp / "case_b.png"
        case_panel(case_dir / "case1_raw_before.jpg", case_dir / "case1_raw_after.jpg", 570,
                   [("치료 전 2010.5", (200, 60, 60, 255)), ("치료 후 2010.9", (60, 150, 100, 255))], "실제 치료 사례 · 스테로이드 쓴 주사", pb)
        case_spans = [(pa, mont[2][0] + 0.3, mont[2][0] + mont[2][1]), (pb, mont[3][0] + 0.1, mont_end)]

        # ---- ffmpeg ----
        inputs, fc, labels = [], [], []
        for k, (s, o, d) in enumerate(timeline):
            n = inputs.count("-i")
            if s[0] == "main":
                a, b = s[1], s[2]
                inputs += ["-ss", f"{a:.3f}"] + (["-to", f"{b:.3f}"] if b else []) + ["-i", str(v10)]
                fades = (",afade=t=in:d=0.015" if a > 0 else "") + (f",afade=t=out:st={b - a - 0.015:.3f}:d=0.015" if b else "")
            else:
                inputs += ["-i", str(s[1])]
                fades = ""
            fc.append(f"[{n}:v]setpts=PTS-STARTPTS,fps=30,format=yuv420p,setsar=1[v{k}]")
            fc.append(f"[{n}:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo{fades}[a{k}]")
            labels.append(f"[v{k}][a{k}]")
        fc.append("".join(labels) + f"concat=n={len(timeline)}:v=1:a=1[vc][ac0]")
        cur = "vc"
        for j, (png, a, b) in enumerate(case_spans):
            n = inputs.count("-i")
            inputs += ["-loop", "1", "-framerate", "30", "-t", f"{b - a:.3f}", "-i", str(png)]
            fc.append(f"[{n}:v]format=rgba,fade=t=in:d=0.25:alpha=1,setpts=PTS-STARTPTS+{a:.3f}/TB[cp{j}]")
            fc.append(f"[{cur}][cp{j}]overlay=x=(W-w)/2:y=318:enable='between(t,{a:.3f},{b:.3f})':eof_action=pass[co{j}]")
            cur = f"co{j}"
        fc.append(f"[{cur}]tpad=stop_mode=clone:stop_duration={END_HOLD},ass={ass}:fontsdir={FONTS}[v]")
        # 효과음
        cues = [("intro_hit.wav", 0.0, 0.55), ("intro_sub.wav", 0.0, 0.45), ("whoosh_2.wav", hook1_end - 0.25, 0.4),
                ("pop_1.wav", case_spans[0][1], 0.5), ("pop_2.wav", case_spans[1][1], 0.5),
                ("whoosh_3.wav", mont_end - 0.25, 0.45)]
        pstart = next(o for s, o, d in timeline if s[0] == "promise")
        cues += [(f"pop_{3 + i}.wav", pstart + t0, 0.5) for i, t0 in enumerate(ppops)]
        cues += [("ding_1.wav", cta_times[0], 0.45), ("ding_2.wav", cta_times[1], 0.45), ("ding_1.wav", e0 + 0.3, 0.5)]
        mix = ["[ac0]apad=pad_dur=%.3f[ac]" % END_HOLD]
        names = ["[ac]"]
        for i, (f, t0, vol) in enumerate(cues):
            n = inputs.count("-i")
            inputs += ["-i", str(SFX / f)]
            ms = max(0, int(t0 * 1000))
            mix.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[s{i}]")
            names.append(f"[s{i}]")
        fc += mix
        fc.append("".join(names) + f"amix=inputs={len(names)}:duration=first:normalize=0[a]")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                        "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)

        # ---- SRT ----
        rows = []
        for s, o, d in timeline:
            if s[0] == "clip":
                rows += V12.clip_rows(s[3], o, d, tmp, wd)
            elif s[0] == "promise":
                rows += [(o + a, o + b, txt) for a, b, txt in prow]
        for a, b, txt in V11.read_srt(Path(srt_in)):
            oa = out_t(a)
            if oa is None:
                continue
            s, o, d = next((s, o, d) for s, o, d in timeline if s[0] == "main" and s[1] - 0.1 <= a < (s[2] or vdur) - 0.05)
            if s[2] is not None and s[2] in cut_starts and b > s[2] + 0.05:
                if s[2] - a < 0.3:
                    continue
                txt = CROSS_FIX.get(txt, txt)
            rows.append((oa, min(oa + (b - a), o + d), txt))
        V10.write_srt(rows, out.with_suffix(".srt"))
        # ---- 챕터 ----
        chap = [(0.0, "실제 환자 후기"), (pstart, "원장의 약속: 무제한 내원 · 전액 환불"), (out_t(0.0), "인사 · 원장 소개")]
        srt10 = list(V11.read_srt(Path(srt_in)))
        for head, title in CHAPTERS:
            at = next(a for a, b, txt in srt10 if txt.replace("\n", " ").startswith(head))
            chap.append((out_t(at), title))
        (out.parent / "챕터.txt").write_text("\n".join(f"{int(x // 60)}:{int(x % 60):02d} {t}" for x, t in chap if x is not None) + "\n",
                                            encoding="utf-8")
        print("총", round(total, 2), "초 / 약속", round(pdur, 2), "/ 전화카드", [round(x, 1) for x in cta_times], "/ 끝 화면", round(e0, 1))
        for s, o, d in timeline:
            print(f"{o:8.2f} {d:7.2f} {s[0]} " + (f"{s[1]:.2f}-{s[2]}" if s[0] == "main" else (s[3]["id"] if s[3] else "")))


if __name__ == "__main__":
    main(*sys.argv[1:7])
