"""코메닥 롱폼 1편: 화장대에서 이 3개부터 버리세요 (얼굴 없는 TTS 편, 2026-12-23) 프로젝트.

대본: deliverables/코메닥_롱폼01/대본_A안.txt (도입 A안, 사용자 확정). 원장님 클론 목소리(scripts/tts_episode.py)로 읽힌 raw.mp4를 편집한다.
구조는 examples/환절기_가려움_make_project.py와 같다: 대본 구절(ANCHOR)로 sentences.txt에서 문장 번호를 찾고,
카드는 구절 안의 낱말(KEY)이 나오는 시각에 뜬다.

사용법: python examples/코메닥_롱폼01_make_project.py 작업/work 작업/slides.pptx
→ 작업/slides.pptx + examples/코메닥_롱폼01.{cards,plan,broll}.json
"""
import json
import os
import re
import sys

EP = "deliverables/코메닥_롱폼01/"
NAME = "코메닥_롱폼01"
AI = "자료-ai클립/"
PX = "스톡_pexels/"

C = [
    ("화장품을 더 사고", "오늘은", {"kind": "punch", "lines": [["화장품을 더 사는 게 아니라"], ["버릴", "차례"]], "box": "버릴"}, None),
    ("화장대에서 몇 개를 뺐을", "화장대에서", {"kind": "icontext", "icon": "circle-x", "text": ["새로 발라서가 아니라", "**몇 개를 뺐을 때** 좋아진다"]}, None),
    ("제일 먼저 빼야 할", "세", {"kind": "icons", "title": "먼저 뺄 3가지", "items": [["이중세안", "droplets"], ["향 좋은 제품", "spray-can"], ["5단계 넘는 기초", "layers"]]}, None),
    ("공통점이 있어요", "그게", {"kind": "punch", "lines": [["피부를 위해 한 일이"], ["더", "예민하게"]], "box": "예민하게"}, None),
    ("첫 번째는 이중세안", None, {"kind": "part", "num": 1, "total": 3, "title": "이중세안", "sub": "오일로 한 번, 폼으로 한 번"}, None),
    ("세정제는 화장만", "세정제는", {"kind": "icontext", "icon": "droplets", "text": ["세정제는 화장만 골라서", "**녹이지 못한다**"]}, None),
    ("각질세포 사이를 시멘트", "각질세포", {"kind": "icontext", "icon": "brick-wall", "text": ["각질세포는 **벽돌**", "기름은 **시멘트**"]}, "영상_피부_장벽_수분_보습_vs_건조_도식.mp4"),
    ("뽀득하고 개운한데", "뽀득하고", {"kind": "iconlist", "rows": [["sparkles", "뽀득하고 개운"], ["timer", "10분 뒤 당김"], ["layers", "크림을 더 바름"]], "foot": "**고리가 돈다**"}, None),
    ("가벼운 화장 정도라면", "가벼운", {"kind": "checklist", "items": ["선크림·가벼운 화장 → **한 번**", "진한 화장한 날만 → 두 번"], "caption": "세안 기준"}, None),
    ("두 번째는 향이", None, {"kind": "part", "num": 2, "total": 3, "title": "향 좋은 제품", "sub": "크림 · 토너 · 바디로션"}, None),
    ("가장 흔한 원인이 바로 향료", None, {"paper": ["González-Muñoz P et al. · Actas Dermosifiliogr 2014 · 리뷰",
                                         "Allergic contact dermatitis caused by cosmetic products",
                                         "Fragrances are the most common cause of allergy to cosmetics ... including natural ingredients"],
                               "ko": ["화장품 알레르기의", "**가장 흔한 원인 = 향료**", "천연 성분도 예외 아님"]}, None),
    ("특히 천연 에센셜", "천연", {"kind": "warning", "tag": "주의", "text": ["천연 에센셜 오일도", "**식물 향 성분 그대로**"]}, None),
    ("바로 티가 안 나요", "바로", {"kind": "icontext", "icon": "clock", "text": ["바로 티가 안 나고", "**몇 달 뒤 붉어지고 가렵다**"]}, None),
    ("화장품 뒷면에 향료", "향료,", {"kind": "icons", "title": "뒷면에 이 글자", "items": [["향료", "search"], ["퍼퓸", "search"], ["프래그런스", "search"]]}, None),
    ("세 번째는", None, {"kind": "part", "num": 3, "total": 3, "title": "5단계 넘는 기초", "sub": "겹겹이 바르기"}, None),
    ("하나하나는 좋은 성분", "겹겹이", {"kind": "icontext", "icon": "layers", "text": ["토너 · 에센스 · 세럼 · 앰플 · 크림", "**닿는 성분 수가 늘어난다**"]}, None),
    ("뭐 때문인지도", "뭐", {"kind": "punch", "lines": [["하나만 안 맞아도"], ["범인을", "못 찾는다"]], "box": "못 찾는다"}, None),
    ("한 번에 하나씩만", "한", {"kind": "checklist", "items": ["한 번에 **하나씩만**", "사흘 지켜보고", "그다음 하나 더"], "caption": "새 제품 더하는 법"}, None),
    ("다 빼면 오히려", "다", {"kind": "icontext", "icon": "circle-help", "text": ["다 빼면", "**더 건조해지지 않나요?**"]}, None),
    ("건조함을 막는 건", "건조함을", {"kind": "punch", "lines": [["건조함을 막는 건 개수가 아니라"], ["장벽"]], "box": "장벽"}, None),
    ("순한 세안제 하나", "순한", {"kind": "checklist", "items": ["순한 세안제", "향료 없는 보습제", "자외선 차단제 (낮에 외출할 때)"], "caption": "남길 것"}, None),
    ("오늘 화장대에서 하나만", "하나만", {"kind": "punch", "lines": [["오늘 화장대에서"], ["하나만", "빼세요"]], "box": "빼세요"}, None),
    ("구독 눌러", "구독", {"kind": "icontext", "icon": "thumbs-up", "text": ["구독 · 좋아요", "부탁드립니다"]}, None),
    ("다음 영상에서는", "다음", {"kind": "icontext", "icon": "droplets", "text": ["다음 편", "**세안할 때 놓치는 한 가지**"]}, None),
]

BROLL = [
    ("피부가 예민해졌다고", "오늘은", "영상_화장대_화장품_고르는_여성.mp4"),
    ("피부 진료를", None, AI + "영상_밝은창가_화장품병_상자에_정리하는_걱정스러운_여성_minimax.mp4"),
    ("첫 번째는 이중세안", "클렌징", AI + "영상_밝은욕실_클렌징오일_볼_문지르는_여성_minimax.mp4"),
    ("피부 겉을 덮고", None, "영상_세면대_클렌저_덜어_세안_홍조_여성.mp4"),
    ("그래서 이중세안을", "뽀득하고", AI + "영상_세안후_볼_화끈거려_손바닥_대는_여성_minimax.mp4"),
    ("크림을 더 바르게", None, "영상_볼에_크림_바르는_여성_거울.mp4"),
    ("진한 화장을 한 날만", None, "영상_미지근한물_문지르지않고_세안하는_여성.mp4"),
    ("두 번째는 향이", "향이", AI + "영상_밝은화장대_크림_향_맡는_여성_minimax.mp4"),
    ("꽃향 나는 크림", "라벤더", "영상_욕실_오일_손에_바르는_여성.mp4"),
    ("그래서 몇 달씩", "어느", "영상_세안후_볼코_붉어져_눈감는_여성.mp4"),
    ("화장품 뒷면에", "얼굴에", "영상_화장대_라벨없는_화장품_뒤집어보는_여성.mp4"),
    ("토너, 에센스", None, AI + "영상_밝은화장대_앰플병_들고_걱정_슬립원피스_grok.mp4"),
    ("하나하나는 좋은", None, "영상_세면대_앰플세럼크림_겹겹이_바르다_따끔.mp4"),
    ("진료실에서도", "범인이", "영상_화장솜_토너_볼_닦는_홍조_여성.mp4"),
    ("새 제품을 써보고", "사흘쯤", "영상_볼에_세럼_바르는_여성_미소.mp4"),
    ("피부가 예민할 때는 단계를", None, "영상_욕실_샴푸_세안제_크림_나란히_세우는_여성.mp4"),
    ("벽이 다시 두꺼워지면", "보습제", "영상_욕실_손에_크림_덜어_미소짓는_여성.mp4"),
    ("낮에 밖에 나가신다면", "자외선", "영상_크림_통_들고_볼에_바르는_여성.mp4"),
    ("덜 붉고 덜 당기는", None, "영상_세안_후_미소_홍조_여성.mp4"),
    ("피부가 예민할수록 자꾸", "좋아지는", "영상_욕실_거울_앞_크림_바르는_여성_미소.mp4"),
    ("오늘 화장대에서 하나만", None, "영상_거울_앞_튜브_크림_짜는_여성_미소.mp4"),
]
HOOK_ANCHOR = "하나만 안 맞아도 붉어지는데"
BROLL_HOOK = [
    {"hook": 0, "offset": 0.0, "len": 5.0, "asset": "영상_얼굴_홍조_화장품_당황한_여성.mp4", "mode": "full", "keep": True},
]

FIX = {
    "해보려고": "해 보려고", "확인해보세요": "확인해 보세요", "그 중": "그중", "녹여내요": "녹여 내요", "붙잡아두는": "붙잡아 두는",
    "선크림의 가벼운": "선크림에 가벼운", "들어있어서": "들어 있어서", "프레그런스": "프래그런스", "써있으면": "써 있으면",
    "빼보세요": "빼 보세요", "빼보면": "빼 보면", "성분수": "성분 수", "써보고": "써 보고", "눌러주시고요": "눌러 주시고요",
    "각질 세포": "각질세포", "이중 세안": "이중세안", "바디 로션": "바디로션", "에센셜오일": "에센셜 오일",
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


def main(work, pptx):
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
    part = [find(sents, words, a, None)[0] for a in ("첫 번째는 이중세안", "두 번째는 향이", "세 번째는", "여기까지 들으시면")]
    plan = {
        "title": "화장대에서 이 3개부터 버리세요", "hooks": [{"from": hook, "to": hook}],
        "keywords": [], "skip": [], "cut": [],
        "chapters": [{"from": 0, "label": "화장대에서 뺄 3가지"}, {"from": part[0], "label": "이중세안"},
                     {"from": part[1], "label": "향 좋은 제품"}, {"from": part[2], "label": "5단계 넘는 기초"},
                     {"from": part[3], "label": "남길 것"}],
        "progress": {"labels": ["이중세안", "향", "5단계"], "chapters": [1, 2, 3]},
        "hook_text": "좋다는 건 다 바르는데\n**왜 더 예민해질까?**",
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
