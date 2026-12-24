"""내원안내 통합 v15 (2026-12-23 사용자: '1:57 화면 전환이 이상하다', '0:42 완치 때까지 무제한을 앞에 넣으니 부담스럽다',
'네 한계까지 영상 퀄리티를 올려 봐'). v14 스크립트에서 바뀐 것
  1. 원본 3편(v1·v2·v3)의 녹음 크기가 6~9dB 달라 몇 분마다 소리가 커졌다 작아졌다 했다: 말 크기가 바뀌는 곳(쉼)마다
     구간 음량을 맞춘 v10을 먼저 만든다 (`level_v10`, 0.3초에 걸쳐 바꿈)
  2. 앞의 '원장의 약속'(무제한 내원·전액 환불) 화면을 비용 얘기 없는 '원장이 직접 답합니다'로: 완치는 충분히 가능합니다 /
     치료 성공률 92~95% / 자연 재발률 거의 없다 (원장님 목소리 세 마디). 무제한·환불은 18분대 책임 지원제 장에 그대로
  3. 인터뷰·컷 뒤 카드가 들어오는 중간(1:57 뒤집히는 카드, 1:18 체크리스트 글자 겹침)을 다 들어온 카드 장면으로 덮기
  4. 카드 안 영어 약 이름을 한글로 덮기: 엘리델·프로토픽(크기 맞춤), 체크리스트 엘리델, 듀피젠트·린버크, 브이빔 5회
사례 사진은 작업 폴더에만 둔다 (저장소에 넣지 않음).
  python3 examples/내원안내_통합_v15.py v10.mp4 인터뷰폴더 v10.srt subs25.ass 사례사진폴더 출력.mp4"""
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

# v10에서 뺄 구간: [시작, 끝) — 자막 줄 경계에서 자른다 (낱말 시각은 v10을 다시 인식해 잼)
INTRO_CUTS = [(26.91, 32.20),    # 원장 소개를 네이버에 제 이름 치면 나오는 내용 갖고 왔습니다
              (34.94, 42.42),    # 중앙대학교 … 화장품학 석사를 했습니다
              (46.55, 79.35),    # 만 16년 더마허브인 경우에는 … 참조하시면 좋을 것 같습니다 (카드에 16년이 떠 있다)
              (176.25, 209.44),  # 대학병원 가서 나으면 좋고 … 그냥 일상 관리 잘 하시면 됩니다 (뒤 '일상 관리' 장과 겹침)
              (1265.16, 1272.69),  # 근데 다른 피부과에서도 안 나을 정도의 … 맞지 않습니다 (바로 뒤 문장과 같은 말)
              (1285.93, 1295.90)]  # 선크림 바르면 … 어떻게 해요? 세 질문
# 카드 안 영어 약 이름 덮기: (v10 시작, 끝, 원래 글자 테두리 x0,y0,x1,y1, 새 글자, 글꼴, 크기, 글자 회색값, 바탕 회색값, 떠오르는 ms)
# 크기는 원래 영어 글자 폭을 libass로 재서 맞췄다 (v14는 fs38로 작게 나왔다). 끝은 카드가 컷으로 바뀌는 프레임 (흐려지며 영어가 비쳤다)
CARD_FIXES = [(79.38, 88.39, (550, 376, 743, 440), "엘리델·", "Pretendard ExtraBold", 83, 255, 19, 0),
              (105.88, 113.75, (825, 441, 1101, 479), "엘리델·프로토픽", "Pretendard Bold", 49, 161, 29, 0),
              (164.60, 173.49, (846, 440, 1016, 478), "듀피젠트", "Pretendard Bold", 49, 161, 29, 100),
              (164.60, 173.49, (1404, 441, 1531, 478), "린버크", "Pretendard Bold", 49, 161, 27, 100),
              (1100.26, 1107.76, (183, 442, 795, 542), "브이빔 5회", "Pretendard ExtraBold", 134, 143, 27, 0)]
# 인터뷰 뒤 v10으로 돌아오는 곳이 카드가 뒤집히며 들어오는 중간이면, 다 들어온 카드 한 장면을 검정에서 띄워 그 동안을 덮는다
# (v10 시작, 멈춘 장면을 뽑을 v10 시각, 덮기 끝 v10 시각). 2026-12-23 사용자: '1:57 화면 전환이 이상하다'
# 네 번째 값은 검정에서 떠오르는 시간 (인터뷰 뒤는 0.3초, 자료 사진에서 바로 넘어오는 곳은 0)
STILLS = [(105.88, 107.0, 106.8, 0.3), (79.38, 80.1, 80.1, 0.0)]
FACE_SRC = "yt_E-j4Im05o9I.mp4"   # 어마어마한 홍조 주사피부염양 (얼굴공개)
FACE_LABEL = "마스크·스테로이드 부작용 · 얼굴 공개 인터뷰"
G1 = {"id": "v14g1", "video": FACE_SRC, "start": 0.0, "end": 3.75, "keep_h": 940, "mode": "video", "label": FACE_LABEL,
      "subs": [[0.0, 1.8, "대인기피증도 오고"], [1.8, 3.75, "그러다 보니까 사람도 피하게 되고"]]}
# 슬라이드 오른쪽 아래 작은 두 사람 화면을 잘라 키운 파일 (원본 25~40초, crop=1040:585:880:370)
G2 = {"id": "v14g2", "video": "yt_E-j4Im05o9I_face.mp4", "start": 4.55, "end": 12.25, "mode": "video", "label": FACE_LABEL,
      "subs": [[0.15, 3.75, "시간이 지나면 다 나으니까"], [3.75, 7.55, "끝까지 계속 치료해 나가는 게 제일 중요한 것 같아요"]]}
# 드라이브 '사진_…_치료전_치료후' (사례사진폴더/b_번호.jpg)
FLIP_A = [("b_82.jpg", "입가 피부염 · 홍조"), ("b_26.jpg", "중년 홍조 · 피부염")]
FLIP_B = [("b_34.jpg", "양볼 홍조")]
WALL = [("b_41.jpg", "볼 피부염"), ("b_53.jpg", "목 피부염"), ("b_18.jpg", "팔 오금 습진"),
        ("b_54.jpg", "볼 홍조"), ("b_66.jpg", "여드름"), ("b_87.jpg", "입 주변 피부염")]
# 앞 '원장이 직접 답합니다' 세 마디 (v10 시각): 완치 / 성공률 / 재발. 비용·무제한 약속은 앞에 두지 않는다 (12-23 사용자)
ANSWERS = [(885.33, 886.70), (827.96, 833.50), (892.45, 894.67)]
# 원본 3편의 녹음 크기가 바뀌는 곳 (v10 시각, 말 크기 분석). 이 근처 쉼에서 구간 음량을 맞춘다
LEVEL_BOUNDS = [27, 84, 209.44, 418, 547, 697, 825, 1052, 1072, 1123, 1165, 1221]
CTA_AT = [(847.35, "after"), (1087.66, "at")]      # 성공률 인터뷰 뒤, '따로 별도의 치료비를 받지 않습니다' 끝
END_FROM = 1309.47                                 # '추가로 궁금하신 부분은 유선으로'부터 끝 화면
END_HOLD = 3.0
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


def photo_panel(img: Path, title: str, out: Path, max_w=1240, max_h=500):
    """드라이브 전후 사진 한 장(이미 전·후가 나란히 붙어 있다)을 흰 틀 + 초록 제목에."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(img).convert("RGB")
    sc = min(max_w / im.width, max_h / im.height)
    im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
    pad = 14
    w, h = im.width + pad * 2, im.height + pad * 2 + 62
    can = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(can)
    d.rounded_rectangle((0, 62, w - 1, h - 1), 18, fill=(255, 255, 255, 255))
    f = ImageFont.truetype(str(FONTS / "Pretendard-ExtraBold.otf"), 36)
    tw = d.textlength(title, font=f)
    d.rounded_rectangle(((w - tw) / 2 - 22, 0, (w + tw) / 2 + 22, 56), 12, fill=(82, 183, 136, 255))
    d.text((w / 2, 28), title, font=f, fill="white", anchor="mm")
    can.paste(im, (pad, 62 + pad))
    can.save(out)


def wall_cell(img: Path, label: str, out: Path, cw=580, ch=290):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(img).convert("RGB")
    sc = min(cw / im.width, ch / im.height)
    im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
    can = Image.new("RGBA", (cw + 16, ch + 16 + 50), (0, 0, 0, 0))
    d = ImageDraw.Draw(can)
    d.rounded_rectangle((0, 0, cw + 15, ch + 15), 12, fill=(255, 255, 255, 255))
    can.paste(im, (8 + (cw - im.width) // 2, 8 + (ch - im.height) // 2))
    f = ImageFont.truetype(str(FONTS / "Pretendard-ExtraBold.otf"), 32)
    tw = d.textlength(label, font=f)
    x0 = (cw + 16 - tw) / 2 - 18
    d.rounded_rectangle((x0, ch + 22, x0 + tw + 36, ch + 64), 10, fill=(82, 183, 136, 255))
    d.text(((cw + 16) / 2, ch + 43), label, font=f, fill="white", anchor="mm")
    can.save(out)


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
    """원장님 답 세 마디(완치 / 성공률 / 재발) + 큰 글자 세 줄. 길이, 자막 줄, 뽁 시각을 돌려준다."""
    parts, dur = [], []
    for k, (a, b) in enumerate(ANSWERS):
        a2, b2 = I._quiet_cut(v10, a, before=0.2, after=0.15), I._quiet_cut(v10, b, before=0.1, after=0.2)
        p = tmp / f"promise_{k}.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{a2:.3f}", "-to", f"{b2:.3f}", "-i", str(v10),
                        "-vn", "-ac", "2", "-ar", "48000", "-af", "afade=t=in:d=0.02,areverse,afade=t=in:d=0.03,areverse", str(p)], check=True)
        parts.append(p)
        dur.append(I._duration(p))
    gap, tail = 0.4, 1.4
    st = [0.0, dur[0] + gap, dur[0] + gap + dur[1] + gap]
    total = st[2] + dur[2] + tail
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(parts[0]), "-i", str(parts[1]), "-i", str(parts[2]), "-filter_complex",
                    f"[0]apad=pad_dur={gap}[x];[1]apad=pad_dur={gap}[y];[x][y][2]concat=n=3:v=0:a=1,apad=pad_dur={tail}[a]",
                    "-map", "[a]", "-t", f"{total:.3f}", str(tmp / "promise.wav")], check=True)
    split = st[1] + (831.54 - ANSWERS[1][0])          # '92에서 95%'가 시작하는 곳
    rows = [(0.02, dur[0], "완치는 충분히 가능합니다"),
            (st[1], split, "치료 성공률이 제가 이 영상 때문에 통계를 내보니까"),
            (split, st[1] + dur[1], "92에서 95% 정도 되는 것 같습니다"),
            (st[2], st[2] + dur[2], "자연 재발률 거의 없다고 보셔도 될 것 같아요")]
    big = [(0.0, 330, 96, "완치, **충분히 가능합니다**", GREEN),
           (split, 500, 92, "치료 성공률 **92~95%**", YELLOW),
           (st[2], 670, 92, "자연 재발 **거의 없음**", YELLOW)]
    evs = [ev(3, 0, total, "Hook", "{\\an8\\pos(960,150)\\fs46\\bord5\\c" + GREEN + "}스킨룩스 한의원 원장이 직접 답합니다")]
    for t0, y, fs, txt, col in big:
        evs.append(ev(4, t0, total, "Hook", f"{{\\an5\\pos(960,{y})\\fs{fs}\\fad(120,0)\\fscx125\\fscy125\\t(0,150,\\fscx100\\fscy100)}}" + em(txt, col)))
    evs.append(ev(4, st[2] + dur[2], total, "Hook", "{\\an5\\pos(960,820)\\fs34\\bord3\\fad(150,0)}* 충분히 치료한 경우 · 원장 자체 통계"))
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


# ---------- 원본 3편 녹음 크기 맞추기 ----------
def level_v10(v10: Path, out: Path):
    """말 크기(1초마다 순간 음량 최댓값, 말소리만)의 구간 중앙값을 전체 중앙값에 맞춘다. 경계는 LEVEL_BOUNDS 근처 쉼."""
    import statistics
    if out.exists() and out.stat().st_mtime > Path(__file__).stat().st_mtime:
        return out
    r = subprocess.run(["ffmpeg", "-nostdin", "-i", str(v10), "-vn", "-af", "ebur128=metadata=1,ametadata=print:key=lavfi.r128.M",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    sec, t = {}, None
    for line in r.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m.group(1))
        m = re.search(r"r128.M=(-?[\d.]+)", line)
        if m and t is not None:
            k = int(t)
            sec[k] = max(sec.get(k, -99.0), float(m.group(1)))
    speech = {k: v for k, v in sec.items() if v > -30}
    bounds = [I._quiet_cut(v10, b, before=2.5, after=2.5) for b in LEVEL_BOUNDS]
    edges = [0.0] + bounds + [I._duration(v10)]
    meds = [statistics.median([v for k, v in speech.items() if a <= k < b] or [-14.0]) for a, b in zip(edges, edges[1:])]
    ref = statistics.median(speech.values())
    gains = [max(-6.0, min(6.0, ref - m)) for m in meds]
    expr = f"{gains[0]:.2f}"
    for b, g0, g1 in zip(bounds, gains, gains[1:]):
        expr += f"+({g1 - g0:.2f})*clip((t-{b - 0.15:.3f})/0.3,0,1)"
    print("음량 맞춤:", " ".join(f"{a:.0f}-{b:.0f}:{g:+.1f}dB" for a, b, g in zip(edges, edges[1:], gains)))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(v10), "-map", "0:v", "-map", "0:a", "-c:v", "copy",
                    "-af", f"volume='pow(10,({expr})/20)':eval=frame,alimiter=limit=0.97:level=false", "-c:a", "aac", "-b:a", "256k",
                    "-ar", "48000", str(out)], check=True)
    return out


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


def ass_bbox(text: str, font: str, fs: float, tmp: Path, k: str):
    """\\an7\\pos(100,100)에 그린 글자의 실제 테두리 (pos에서 떨어진 dx, dy와 폭, 높이)."""
    import numpy as np
    from PIL import Image
    a = tmp / f"bb_{k}.ass"
    a.write_text(ass_header() + ev(0, 0, 1, "Hook", f"{{\\an7\\pos(100,100)" + ("\\fnPretendard\\b1" if font == "Pretendard Bold" else f"\\fn{font}") + f"\\fs{fs}\\bord0\\shad0\\1c&HFFFFFF&}}" + text) + "\n",
                 encoding="utf-8")
    png = tmp / f"bb_{k}.png"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=1920x1080:d=1",
                    "-vf", f"ass={a}:fontsdir={FONTS}", "-frames:v", "1", str(png)], check=True)
    x = np.asarray(Image.open(png).convert("L"))
    ys, xs = np.where(x > 100)
    return xs.min() - 100, ys.min() - 100, xs.max() - xs.min() + 1, ys.max() - ys.min() + 1


def card_fix_events(out_t, tmp: Path):
    """CARD_FIXES: 원래 글자 자리를 카드 바탕색 상자로 덮고 같은 크기·색의 한글을 왼쪽·위를 맞춰 쓴다."""
    evs = []
    for k, (a, b, (x0, y0, x1, y1), new, font, fs, col, bg, fin) in enumerate(CARD_FIXES):
        st = next((t1 - 0.1 for t0, tf, t1, fd in STILLS if abs(t0 - a) < 0.1), None)   # 덮는 장면에 이미 한글을 그려 넣었다 (0.1초 겹침)
        fi = 0 if st is not None else fin
        oa, ob = out_t(st if st is not None else a), out_t(b)
        if oa is None or ob is None:
            continue
        dx, dy, w, h = ass_bbox(new, font, fs, tmp, str(k))
        fn = "\\fnPretendard\\b1" if font == "Pretendard Bold" else f"\\fn{font}"   # Bold는 글꼴 이름이 'Pretendard' + 굵게
        bx0, by0 = min(x0, x0) - 7, y0 - 7
        bx1, by1 = max(x1, x0 + w) + 7, max(y1, y0 + h) + 7
        c = f"&H{bg:02X}{bg:02X}{bg:02X}&"
        evs.append(ev(6, oa, ob, "Hook", f"{{\\an7\\pos({bx0},{by0})\\p1\\bord0\\shad0\\blur1.5\\1c{c}\\fad({fi},0)}}"
                                         f"m 0 0 l {bx1 - bx0} 0 {bx1 - bx0} {by1 - by0} 0 {by1 - by0}{{\\p0}}"))
        g = f"&H{col:02X}{col:02X}{col:02X}&"
        evs.append(ev(7, oa, ob, "Hook", f"{{\\an7\\pos({x0 - dx},{y0 - dy})" + fn + f"\\fs{fs}\\bord0\\shad0\\1c{g}\\fad({fi},0)}}" + new))
    return evs


def patch_v10(v10: Path, out: Path):
    """카드 한글 덮기(CARD_FIXES)와 덮는 장면(STILLS)을 v10 시간 위에 먼저 그린다. 출력 시각으로 옮겨 그리면
    조각 길이 반올림이 쌓여 1~3프레임 어긋났다 (영어가 한 프레임 비치거나 덮개가 다음 장면에 남음)."""
    if out.exists() and out.stat().st_mtime > Path(__file__).stat().st_mtime:
        return out
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        evs = card_fix_events(lambda x: x, tmp)
        ass = tmp / "cards.ass"
        ass.write_text(ass_header() + "\n".join(evs) + "\n", encoding="utf-8")
        inputs, fc, cur = ["-i", str(v10)], [], "0:v"
        for j, (t0, tf, t1, fd) in enumerate(STILLS):
            # 이 장면에 떠 있는 카드 한글 덮기를 함께 그린다 (덮기 글자가 늦게 떠 영어가 비쳤다)
            keep = []
            for e in evs:
                f_ = e.split(",", 9)
                ta, tb = (sum(float(v) * m for v, m in zip(x.split(":"), (3600, 60, 1))) for x in f_[1:3])
                if ta - 0.5 <= tf <= tb:
                    f_[1], f_[2] = subtitles.ts(0), subtitles.ts(5)
                    keep.append(",".join(f_).replace("\\fad(0,0)", ""))
            sa = tmp / f"still_{j}.ass"
            sa.write_text(ass_header() + "\n".join(keep) + "\n", encoding="utf-8")
            png = tmp / f"still_{j}.png"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{tf:.3f}", "-i", str(v10), "-frames:v", "1",
                            "-vf", f"ass={sa}:fontsdir={FONTS}", str(png)], check=True)
            n = inputs.count("-i")
            inputs += ["-loop", "1", "-framerate", "30", "-t", f"{t1 - t0 + 0.1:.3f}", "-i", str(png)]
            fc.append(f"[{n}:v]format=yuv420p" + (f",fade=t=in:d={fd}" if fd else "") + f",setpts=PTS-STARTPTS+{t0:.3f}/TB[sp{j}]")
            fc.append(f"[{cur}][sp{j}]overlay=0:0:enable='between(t,{t0 - 0.02:.3f},{t1:.3f})':eof_action=pass[so{j}]")
            cur = f"so{j}"
        fc.append(f"[{cur}]ass={ass}:fontsdir={FONTS}[v]")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "0:a",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "copy", str(out)], check=True)
    return out


def main(v10, lib, srt_in, subs25, case_dir, out):
    v10, lib, out, case_dir = Path(v10), Path(lib), Path(out), Path(case_dir)
    v10 = level_v10(v10, out.parent / "v10_leveled.mp4")
    v10 = patch_v10(v10, out.parent / "v10_patched.mp4")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        wd = tmp / "words"
        V12.merged_words(ROOT / "data" / "interviews", wd)
        target = I._loudness(v10)
        # 인터뷰 클립
        groups = []
        a = V11.A   # v11a1~a4
        mont_clips = [G1, a[1], a[2], G2, a[3]]
        for at, clips in [(0, mont_clips)] + V12.GROUPS[1:]:
            rs = []
            for c in clips:
                gain = target - I._loudness(lib / c["video"], c["start"], c["end"] - c["start"])
                p = tmp / f"{c['id']}.mp4"
                I._render_clip(c, lib, wd, max(-12, min(20, gain)), p, tmp)   # 얼굴 공개 인터뷰는 원본이 -35 LUFS로 작다
                rs.append((c, p, I._duration(p)))
            groups.append((at, rs))
        promise, pdur, prow, ppops = render_promise(v10, tmp, target)
        snap = lambda t: I._quiet_cut(v10, t, before=0.2, after=0.2)
        # 순서: 몽타주 → 약속 → 본편(소개 줄임, 인터뷰 끼움)
        segs = [("clip", p, d, c) for c, p, d in groups[0][1]] + [("promise", promise, pdur, None)]
        keep, prev = [], 0.0
        cut_starts = {snap(a) for a, b in INTRO_CUTS}
        cut_ends = {snap(b) for a, b in INTRO_CUTS}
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
        # 출력 시각 계산: concat은 조각마다 화면·소리 중 긴 쪽만큼 간다. 화면은 30fps 프레임 단위로 올림되고
        # 클립 파일은 소리가 조금 더 길어 v14까지는 끝으로 갈수록 덮기 글자가 0.1초 넘게 늦었다
        import math
        vdur = I._duration(v10)

        def real_dur(s):
            if s[0] == "main":
                a, b = s[1], (s[2] or vdur)
                n = math.ceil(b * 30 - 1e-6) - math.ceil(a * 30 - 1e-6)
                return max(n / 30, b - a)
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=duration", "-of", "csv=p=0", str(s[1])],
                               capture_output=True, text=True).stdout.split()
            return max(float(x) for x in r if x not in ("", "N/A"))
        t, timeline = 0.0, []
        for s in segs:
            d = real_dur(s)
            timeline.append((s, t, d))
            t += d
        total = t + END_HOLD

        def out_t(x):   # v10 시각 → 출력 시각 (빠진 구간이면 None)
            for s, o, d in timeline:
                if s[0] == "main" and s[1] - 0.1 <= x < (s[2] or vdur) - 0.05:
                    return o + max(0.0, x - s[1])
            return None

        # ---- 겹쳐 쓰는 글자 (출력 시각) ----
        mont = [(o, d, s[3]) for s, o, d in timeline if s[0] == "clip" and s[3]["id"] in {c["id"] for c in mont_clips}]
        hook1_end = mont[2][0]
        mont_end = mont[-1][0] + mont[-1][1]
        h1 = "피부과·대학병원 다 다녀도\\N{\\c" + RED + "}안 나았다면?"
        # 첫 컷은 얼굴 전후 사진이라 위쪽이 빈 곳이 없다: 목·옷 위에 띄우고, 다음 컷부터 위쪽으로
        evs = [ev(4, 0, mont[1][0], "Hook", "{\\an5\\pos(960,770)\\fs116\\fscx118\\fscy118\\t(0,160,\\fscx100\\fscy100)}" + h1),
               ev(4, mont[1][0], hook1_end, "Hook", "{\\an5\\pos(960,330)\\fs116\\fad(0,150)}" + h1),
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
            if s_end is not None and s_end in cut_starts and b > s_end + 0.05 and s_end - a < 0.3:
                # 이음매 바로 앞에서 잘린 줄이 잠깐 비치면 앞 줄을 그대로
                prow_out.append((oa, seg[1] + seg[2], txt, burned[i - 1][2]))
            elif any(e in txt for e in ENGLISH):
                ob = out_t(b - 0.02)
                prow_out.append((oa, ob if ob is not None else oa + (b - a), txt))
        # 이음매 뒤 첫 프레임에 잘린 줄이 비치면 다음 줄로
        for s, o, d in timeline:
            if s[0] == "main" and s[1] in cut_ends:
                for i, (a, b, txt) in enumerate(burned):
                    if a < s[1] - 0.3 and s[1] + 0.02 < b < s[1] + 0.3 and i + 1 < len(burned):
                        prow_out.append((o, o + (b - s[1]), txt, burned[i + 1][2]))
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
        def spread(o, d, items, first):
            """o~o+d 동안 first(사례 패널)를 먼저, 이어서 드라이브 사진을 같은 길이로."""
            n = len(items) + 1
            step = (d - 0.3) / n
            out_ = [(first, o + 0.3, o + 0.3 + step)]
            for k, (f, title) in enumerate(items):
                png = tmp / f"flip_{f}.png"
                photo_panel(case_dir / f, "실제 치료 사례 · " + title, png)
                out_.append((png, o + 0.3 + step * (k + 1), o + 0.3 + step * (k + 2)))
            return out_
        case_spans = spread(mont[2][0], mont[2][1], FLIP_A, pa) + spread(mont[4][0], mont[4][1], FLIP_B, pb)
        case_spans[-1] = (case_spans[-1][0], case_spans[-1][1], mont_end)
        # 성공률 인터뷰(v12e1·e2) 위 전후 사진 벽
        e1 = next((o, d) for s, o, d in timeline if s[0] == "clip" and s[3]["id"] == "v12e1")
        e2 = next((o, d) for s, o, d in timeline if s[0] == "clip" and s[3]["id"] == "v12e2")
        w0, w1 = e1[0] + 0.4, e2[0] + e2[1] - 0.15
        wall = []
        for k, (f, lab) in enumerate(WALL):
            png = tmp / f"wall_{k}.png"
            wall_cell(case_dir / f, lab, png)
            x, y = 42 + (k % 3) * 620, 200 + (k // 3) * 372
            wall.append((png, w0 + 0.45 * k, w1, x, y))
        evs.append(ev(5, w0, w1, "Hook", "{\\an8\\pos(960,108)\\fs60\\bord5\\fad(200,200)}실제 치료 사례 {\\c" + GREEN + "}전 → 후"))
        ass.write_text(ass_header() + "\n".join(evs) + "\n", encoding="utf-8")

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
        for j, (png, a, b, x, y) in enumerate(wall):
            n = inputs.count("-i")
            inputs += ["-loop", "1", "-framerate", "30", "-t", f"{b - a:.3f}", "-i", str(png)]
            fc.append(f"[{n}:v]format=rgba,fade=t=in:d=0.2:alpha=1,setpts=PTS-STARTPTS+{a:.3f}/TB[wp{j}]")
            fc.append(f"[{cur}][wp{j}]overlay=x={x}:y={y}:enable='between(t,{a:.3f},{b:.3f})':eof_action=pass[wo{j}]")
            cur = f"wo{j}"
        fc.append(f"[{cur}]tpad=stop_mode=clone:stop_duration={END_HOLD},ass={ass}:fontsdir={FONTS}[v]")
        # 효과음
        cues = [("intro_hit.wav", 0.0, 0.55), ("intro_sub.wav", 0.0, 0.45), ("whoosh_2.wav", hook1_end - 0.25, 0.4),
                *[(f"pop_{1 + k % 5}.wav", cs[1], 0.45) for k, cs in enumerate(case_spans)],
                ("whoosh_1.wav", w0 - 0.2, 0.4), *[(f"pop_{1 + k % 5}.wav", wl[1], 0.35) for k, wl in enumerate(wall)],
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
                if s[3].get("subs"):
                    rows += [(o + a, o + min(b, d), t) for a, b, t in s[3]["subs"]]
                else:
                    rows += V12.clip_rows(s[3], o, d, tmp, wd)
            elif s[0] == "promise":
                rows += [(o + a, o + b, txt) for a, b, txt in prow]
        for a, b, txt in V11.read_srt(Path(srt_in)):
            oa = out_t(a)
            if oa is None:
                continue
            s, o, d = next((s, o, d) for s, o, d in timeline if s[0] == "main" and s[1] - 0.1 <= a < (s[2] or vdur) - 0.05)
            if s[2] is not None and s[2] in cut_starts and b > s[2] + 0.05 and s[2] - a < 0.3:
                continue
            rows.append((oa, min(oa + (b - a), o + d), txt))
        V10.write_srt(rows, out.with_suffix(".srt"))
        # ---- 챕터 ----
        chap = [(0.0, "실제 환자 후기"), (pstart, "원장이 직접 답합니다: 완치 · 성공률 · 재발"), (out_t(0.0), "인사 · 원장 소개")]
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
