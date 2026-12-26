"""코메닥 롱폼 2편: 비싼 앰플 아닙니다, 세안 직후 몇 분 (얼굴 없는 TTS 편, 2026-12-25) 프로젝트.

대본: deliverables/코메닥_롱폼02/대본_B안.txt (도입 B안, 사용자 확정). 원장님 클론 목소리(scripts/tts_episode.py)로 읽힌 raw.mp4를 편집한다.
구조는 examples/환절기_가려움_make_project.py와 같다: 대본 구절(ANCHOR)로 sentences.txt에서 문장 번호를 찾고,
카드는 구절 안의 낱말(KEY)이 나오는 시각에 뜬다.

사용법: python examples/코메닥_롱폼02_make_project.py 작업/work 작업/slides.pptx
→ 작업/slides.pptx + examples/코메닥_롱폼02.{cards,plan,broll}.json
"""
import json
import os
import re
import sys

EP = "deliverables/코메닥_롱폼02/"
NAME = "코메닥_롱폼02"
AI = "자료-ai클립/"
PX = "스톡_pexels/"

C = [
    ("딱 세 가지만", "세", {"kind": "icons", "title": "세안 직후 바꿀 3가지", "items": [["물 온도", "thermometer"], ["수건", "hand"], ["바를 거면 마르기 전에", "droplets"]]}, None),
    ("물에 잠깐 담갔다", "뺀", {"paper": ["Robinson M et al. · J Cosmet Sci 2010",
                               "Natural moisturizing factors (NMF) in the stratum corneum. II. Regeneration of NMF over time after soaking",
                               "Stratum corneum hydration ... depressed 0.5 hours post-soaking and remained low four hours later"],
                     "ko": ["물에 잠깐 담근 피부", "**보습 성분 감소**", "4시간 뒤에도 촉촉함 회복 안 됨"]}, None),
    ("첫 번째는 물 온도", "첫", {"kind": "part", "num": 1, "total": 3, "title": "물 온도", "sub": "뜨거운 물 말고 미지근하게"}, None),
    ("뜨거운 물에 닿은 피부는", "두", {"paper": ["Herrero-Fernandez M et al. · J Clin Med 2022",
                                        "Impact of Water Exposure and Temperature Changes on Skin Barrier Function",
                                        "Hot-water exposure increased TEWL (25.75 vs. 58.58) ... and erythema"],
                              "ko": ["뜨거운 물 뒤 수분 손실", "**2.3배**", "붉은기도 함께 증가"]}, None),
    ("손등에 대봤을 때", "손등에", {"kind": "icontext", "icon": "thermometer", "text": ["손등에 대 보고", "**미지근한 물**"]}, None),
    ("두 번째는 수건", None, {"kind": "part", "num": 2, "total": 3, "title": "수건", "sub": "문지르지 말고 누르기"}, None),
    ("수건은 얼굴에 대고", "꾹꾹", {"kind": "checklist", "items": ["문지르지 말고 **꾹꾹 누르기**", "물기는 **살짝 남기기**"], "caption": "수건 쓰는 법"}, None),
    ("세 번째가 제일 중요", None, {"kind": "part", "num": 3, "total": 3, "title": "바를 거면 마르기 전에", "sub": "따가우면 쉬어 가기"}, None),
    ("바르는 것마다 따갑다면", "따갑다면", {"kind": "punch", "lines": [["바르는 것마다 따갑다면"], ["피부가", "쉬고 싶다는 신호"]], "box": "쉬고 싶다는 신호"}, None),
    ("비싼 걸 더 사기 전에", "미지근한", {"kind": "checklist", "items": ["미지근한 물", "눌러서 닦기", "바를 거면 **마르기 전에**"], "caption": "오늘 저녁부터, 돈 0원"}, None),
    ("구독 눌러", "구독", {"kind": "icontext", "icon": "thumbs-up", "text": ["구독 · 좋아요", "부탁드립니다"]}, None),
]

BROLL = [
    ("10만 원짜리 앰플보다", None, AI + "영상_밝은화장대_앰플병_들고_걱정_슬립원피스_grok.mp4"),
    ("세안하고 나서 순서", "순서", "영상_세면대_물_세안_홍조_여성.mp4"),
    ("예민한 피부가 왜 비싼", None, "영상_세면대_앰플세럼크림_겹겹이_바르다_따끔.mp4"),
    ("지난 영상 끝에서", None, "영상_세면대_세안_목_만지는_여성.mp4"),
    ("세안을 하면 얼굴에", None, "영상_욕실_세면대_세안_홍조_여성.mp4"),
    ("물은 순할 것 같지만", None, "영상_현미경_피부_단면_물방울_장벽.mp4"),
    ("게다가 얼굴에 남은", None, "영상_피부_장벽_수분_보습_vs_건조_도식.mp4"),
    ("그래서 세안하고 그냥", None, "영상_얼굴_감싸는_여성_세안_후.mp4"),
    ("예민한 피부는 이 벽이", None, "영상_세안후_볼코_붉어져_눈감는_여성.mp4"),
    ("그래서 이 몇 분을", None, "영상_욕실_거울_홍조_얼굴_걱정_여성_2.mp4"),
    ("뜨거운 물이 개운하긴", None, "영상_목욕탕_수증기_홍조_우는_여성_열감.mp4"),
    ("얼굴이 붉어지는 것도", None, "영상_샤워_홍조_고통_우는_여성.mp4"),
    ("손등에 대봤을 때", "싶은", "영상_미지근한물_문지르지않고_세안하는_여성.mp4"),
    ("세안하고 수건으로", None, AI + "영상_밝은욕실_수건으로_세게_문질러_붉어진_볼_여성_minimax.mp4"),
    ("물에 부른 피부는", None, "영상_욕실_수건으로_얼굴_닦는_홍조_여성.mp4"),
    ("다 말리지 말고", None, "영상_세면대_세안_홍조_여성_수건.mp4"),
    ("바를 거라면 그 촉촉한", None, "영상_욕실_거울_앞_크림_바르는_여성_미소.mp4"),
    ("물기가 살짝 남은", None, "영상_피부_위_젤_크림_방울_클로즈업.mp4"),
    ("마른 다음에 바르면", None, AI + "영상_세안후_볼_화끈거려_손바닥_대는_여성_minimax.mp4"),
    ("그런데 피부가 붉고", None, AI + "영상_밝은욕실_찬물수건_붉은볼_목에_대고_편안해지는_여성_minimax.mp4"),
    ("그럼 앰플은 버려야", None, "영상_볼에_세럼_바르는_여성_미소.mp4"),
    ("벽이 무너진 채로", None, "영상_얼굴_홍조_화장품_당황한_여성.mp4"),
    ("예민할 때 비싼 앰플이", None, "영상_홍조_볼_만지는_여성_클로즈업.mp4"),
    ("세안 직후 몇 분만", None, "영상_세안_후_미소_홍조_여성.mp4"),
    ("돈은 하나도 안 듭니다", None, "영상_욕실_수건_여성_미소.mp4"),
    ("다음 영상에서는", None, "영상_가습기_옆_홍조_여성_미소.mp4"),
]
HOOK_ANCHOR = "뜨거운 물이 개운하긴"
BROLL_HOOK = [
    {"hook": 0, "offset": 0.0, "len": 6.0, "asset": "영상_목욕탕_수증기_홍조_우는_여성_열감.mp4", "mode": "full", "keep": True},
]
INTERVIEWS = [
    # v2: 원본 큰 자막 띠가 보여 keep_h 700. 2번째(yt_2NIz7f4crX0)는 침대 화면만 8초라 뺌 (2026-12-25)
    {"at": "바르는 것마다 따갑다면", "clips": [{"video": "yt_3OG8AQ4MFe8.mp4", "start": 346.2, "end": 354.9, "label": "피부과·한의원 7곳 뒤 · 주사피부염", "keep_h": 700,
                                          "fix": {"자연수에": "자윤수액", "자연수에만": "자윤수액만", "일정하지": "일절 하지"}}]},
]

FIX = {
    "10만 원짜리": "십만 원짜리", "2배": "두 배", "안 났는지": "안 낫는지", "바꿔보시면": "바꿔 보시면", "씻어냅니다": "씻어 냅니다", "재본": "재 본",
    "물에 부른": "물에 불은", "대봤을 때": "대 봤을 때", "남아있을": "남아 있을", "가둬두지만": "가둬 두지만", "바르면은": "바르면",
    "그 다음에야": "그다음에야", "해보세요": "해 보세요", "눌러주시고요": "눌러 주시고요", "자연수에": "자윤수액", "일정하지": "일절 하지",
}

AUTO_BG_KINDS = ("icontext", "punch", "icons", "iconlist")


def grab_bg(video, out):
    """자료 영상 45% 지점 한 장을 카드 배경으로 저장한다 (이미 있으면 그대로)."""
    import subprocess
    if os.path.exists(out):
        return
    src = os.path.expanduser("~/lib/" + video)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                               capture_output=True, text=True).stdout or 8)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{dur * 0.45:.2f}", "-i", src, "-frames:v", "1",
                    "-vf", "scale=1920:-2:flags=lanczos", "-q:v", "3", out], check=True)


def _norm(t):
    return re.sub(r"[\s,.?!·]", "", t)


def load(work):
    sents = []
    for line in open(os.path.join(work, "sentences.txt"), encoding="utf-8"):
        m = re.match(r"\[(\d+)\] \(([\d.]+)s\) (.*)", line.strip())
        if m:
            sents.append((int(m.group(1)), float(m.group(2)), m.group(3)))
    words = json.load(open(os.path.join(work, "words.json"), encoding="utf-8"))
    return sents, words


def find(sents, words, anchor, key):
    """구절이 든 문장 번호와, 그 문장 안에서 key 낱말이 나오는 시각까지의 초."""
    a = _norm(anchor)
    for k in (len(a), 10, 7):  # 음성 인식 오차가 있으면 앞부분만으로 다시 찾는다
        hit = [s for s in sents if a[:k] in _norm(s[2])]
        if hit:
            break
    else:  # 이어진 두 문장에 걸친 구절
        hit = [s for i, s in enumerate(sents[:-1]) if a[:8] in _norm(s[2] + sents[i + 1][2])]
    if not hit:
        raise SystemExit(f"구절을 못 찾음: {anchor}")
    idx, st, txt = hit[0]
    if not key:
        return idx, 0.0
    nxt = [s[1] for s in sents if s[0] > idx]
    end = nxt[0] if nxt else 1e9
    ws = [w for w in words if st - 0.05 <= w["s"] < end]
    # 구절이 시작되는 낱말 뒤에서 key를 찾는다
    pos = 0
    a6 = a[:6]
    for j in range(len(ws)):
        if _norm("".join(w["w"] for w in ws[j:j + 4])).startswith(a6[:4]):
            pos = j
            break
    for w in ws[pos:]:
        if _norm(w["w"]).startswith(_norm(key)):
            return idx, round(max(0.0, w["s"] - st - 0.1), 2)
    return idx, round(max(0.0, ws[pos]["s"] - st), 2) if ws else 0.0


def make_pptx(path):
    from pptx import Presentation
    from pptx.util import Inches, Pt
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    for _, _, spec, _ in C:
        s = prs.slides.add_slide(prs.slide_layouts[6])
        tf = s.shapes.add_textbox(Inches(0.8), Inches(1.5), Inches(11.7), Inches(4)).text_frame
        tf.word_wrap = True
        if "paper" in spec:
            for i, t in enumerate(spec["paper"]):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                r = p.add_run(); r.text = t; r.font.size = Pt(18)
                r.font.italic = i == 0 or i >= 2  # 출처·원문은 기울임 (논문 카드로 알아보게)
        else:
            words = spec.get("text") or spec.get("items") or [r[1] for r in spec.get("rows", [])] or \
                [" ".join(l) for l in spec.get("lines", [])] or [spec.get("title", "")]
            words = [w[0] if isinstance(w, list) else w for w in words]
            for i, t in enumerate(words):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                r = p.add_run(); r.text = str(t).replace("**", ""); r.font.size = Pt(40)
    prs.save(path)


def fill_short_gaps(work, gap=0.35):
    """문장 사이 0.35초 미만 틈을 앞 단어 끝으로 메운다. 음성 인식이 말끝을 일찍 끊어 편집기가 그 틈과 함께 말끝까지 잘라 먹었다 (2026-12-26 사용자 '끝부분 잘라먹음')."""
    p = os.path.join(work, "words.json")
    w = json.load(open(p, encoding="utf-8"))
    for a, b in zip(w, w[1:]):
        if 0 < b["s"] - a["e"] < gap:
            a["e"] = b["s"]
    json.dump(w, open(p, "w", encoding="utf-8"), ensure_ascii=False)


def main(work, pptx):
    fill_short_gaps(work)
    sents, words = load(work)
    make_pptx(pptx)
    broll_at = [(find(sents, words, a, None)[0], f) for a, _, f in BROLL]
    cards, slide_at = {}, {}
    prev_bg = None
    for no, (anchor, key, spec, bg) in enumerate(C, 1):
        sent, off = find(sents, words, anchor, key)
        spec = {k: v for k, v in spec.items() if k != "paper"}
        if not bg and spec.get("kind") in AUTO_BG_KINDS and no % 3:  # 세 장에 한 장은 까만 바탕으로 둔다
            bg = min(broll_at, key=lambda b: abs(b[0] - sent))[1]
            if bg == prev_bg:  # 바로 앞 카드와 같은 장면이면 까만 바탕 (v2: 카드 하나를 빼서 번호가 밀림)
                bg = None
        prev_bg = bg
        img = f"{EP}card_bg/card{no}.jpg"
        if bg:
            grab_bg(bg, img)
            spec["bg"] = img
        cards[str(no)] = spec
        slide_at[str(no)] = [sent, off] if off else sent
    hook = find(sents, words, HOOK_ANCHOR, None)[0]
    hook_to = find(sents, words, "얼굴이 붉어지는 것도", None)[0]  # v2: 하이라이트가 문장 중간에서 끊겨 다음 문장까지 (2026-12-26)
    part = [find(sents, words, a, None)[0] for a in ("세안을 하면 얼굴에", "첫 번째는 물 온도", "두 번째는 수건", "세 번째가 제일 중요", "그럼 앰플은 버려야")]
    plan = {
        "title": "비싼 앰플 아닙니다, 세안 직후가 먼저", "hooks": [{"from": hook, "to": hook_to}],
        "keywords": [], "skip": [], "cut": [],
        "chapters": [{"from": 0, "label": "앰플보다 먼저"}, {"from": part[0], "label": "왜 세안 직후인가"},
                     {"from": part[1], "label": "물 온도"}, {"from": part[2], "label": "수건"},
                     {"from": part[3], "label": "바를 거면 마르기 전에"}, {"from": part[4], "label": "그럼 앰플은?"}],
        "progress": {"labels": ["물 온도", "수건", "바르기"], "chapters": [2, 3, 4]},
        "hook_text": "비싼 앰플 발라도\n**왜 더 따가울까?**",
        "interviews": [dict(iv, at=find(sents, words, iv["at"], None)[0]) for iv in INTERVIEWS],
        "fix": FIX, "slide_at": slide_at, "slide_skip": [], "slide_hide": [],
    }
    broll = list(BROLL_HOOK)
    for anchor, key, f in BROLL:
        sent, off = find(sents, words, anchor, key)
        broll.append({"at": sent, "offset": off, "asset": f, "mode": "full", "keep": True})
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/{NAME}.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    print(len(cards), "cards,", len(broll), "broll, hook", hook, "parts", part)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
