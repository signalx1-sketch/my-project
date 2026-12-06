"""환절기 가려움증·알레르기 피부염 (얼굴 없는 TTS 편, 2026-12-04) 프로젝트: 슬라이드·카드 설정·편집 계획·자료 배치를 만든다.

레퍼런스: 권혁수의 알러지스쿨 '환절기 눈 가려움증, 알레르기 결막염의 모든 것'(sinSPMRcsQY)의 흐름
(눈이 가려운데 코를 치료 → 세 가지 연결 → 치료 순서 → 생활 치료 → 약 각론)을 우리 채널 내용(장벽·염증, 연고 반복의 함정)으로 바꿨다.
대본: deliverables/환절기_가려움/대본_v2.txt. 원장님 클론 목소리(scripts/tts_episode.py)로 읽힌 raw.mp4를 편집한다.
맨 앞 하이라이트는 원장님 실제 촬영 프레임(입 다문 컷)을 3초 보여 준다 (사용자 요청: 내가 찍은 것처럼 잠깐).

문장 번호는 손으로 적지 않고 대본 구절(ANCHOR)로 sentences.txt에서 찾는다. 카드는 그 구절 안의 낱말(KEY)이
나오는 시각(words.json)에 뜨게 몇 초 뒤를 계산한다 (CLAUDE.md: 카드는 그 내용을 말하는 낱말이 나올 때).

사용법: python examples/환절기_가려움_make_project.py 작업/work 작업/slides.pptx
→ 작업/slides.pptx + examples/환절기_가려움.{cards,plan,broll}.json
"""
import json
import os
import re
import sys

EP = "deliverables/환절기_가려움/"
AI = "자료-ai클립/"

# 카드: (대본 구절, 낱말 또는 None, 카드 설정, 배경 자료 영상 또는 None)
C = [
    # 오프닝
    ("얼굴이 따끔거리고", "얼굴이", {"kind": "icons", "title": "찬 바람 불면", "items": [["얼굴이 따끔", "scan-face"], ["목·팔이 근질", "hand"], ["자다가 긁다 깸", "clock"]]}, None),
    ("가려운 곳만 붙잡고", "가려운", {"kind": "punch", "lines": [["가려운 곳만"], ["붙잡고", "있었다"]], "box": "있었다"}, None),
    ("장벽이 열리면 그 아래 신경이", "장벽이", {"kind": "iconlist", "rows": [["brick-wall", "장벽이 열리면"], ["zap", "신경이 예민해지고"], ["flame", "틈으로 들어와 염증"]], "foot": "염증이 다시 **장벽을 망가뜨린다**"}, None),
    ("이 영상 안 보셔도", "안", {"kind": "icontext", "icon": "droplets", "text": ["보습만 해도 가라앉는다면", "**이 영상 안 보셔도 됩니다**"]}, "영상_욕실_손에_크림_덜어_미소짓는_여성.mp4"),
    ("끝까지 보세요", "끝까지", {"kind": "checklist", "items": ["해마다 이맘때 가려움이 올라오는 분", "연고를 끊으면 더 심해지는 분", "얼굴까지 붉고 화끈거리는 분"], "caption": "끝까지 보셔야 할 분"}, None),
    # PART 1 고리
    ("고리의 시작은 장벽", None, {"kind": "part", "num": 1, "total": 3, "title": "고리", "sub": "장벽 → 신경 → 면역"}, None),
    ("습도와 기온이 떨어지면", None, {"paper": ["Engebretsen KA et al. · J Eur Acad Dermatol Venereol 2016 · 리뷰",
                                       "The effect of environmental humidity and temperature on skin barrier function and dermatitis",
                                       "Low humidity and low temperatures decrease skin barrier function and increase susceptibility towards mechanical stress"],
                                "ko": ["습도·기온이 떨어지면", "**피부 장벽 기능이 떨어지고**", "피부염 악화 위험이 커진다"]}, None),
    ("벽돌처럼 쌓여", "벽돌처럼", {"kind": "icontext", "icon": "brick-wall", "text": ["각질세포는 **벽돌**", "지질은 **시멘트**"]}, "영상_피부_장벽_수분_보습_vs_건조_도식.mp4"),
    ("더 큰 문제가 있습니다", "더", {"kind": "punch", "lines": [["물이 새는 것보다"], ["더 큰", "문제"]], "box": "문제"}, None),
    ("신경 끝이 피부 위쪽으로", "신경", {"paper": ["Tominaga M, Takamori K · J Dermatol 2014 · 리뷰",
                                         "Itch and nerve fibers with special reference to atopic dermatitis: therapeutic implications",
                                         "Increased density of intraepidermal nerve fibers in dry skin"],
                                 "ko": ["피부가 건조해지면", "**가려움 신경이 표피 안까지 자라 올라온다**"]}, None),
    ("옷이 스치기만 해도", "옷이", {"kind": "icontext", "icon": "wind", "text": ["옷이 스치기만 해도", "바람만 불어도", "**가렵다**"]}, "영상_소파_가려워_턱이마_긁는_여성_구진.mp4"),
    ("잡초 꽃가루가 많이 날리고", "잡초", {"kind": "icons", "title": "환절기에 늘어나는 것", "items": [["잡초 꽃가루", "sprout"], ["집먼지진드기", "microscope"], ["실내 생활", "users"]]}, None),
    ("나쁜 놈이 들어왔다고", "나쁜", {"kind": "icontext", "icon": "shield-alert", "text": ["면역 세포가", "**나쁜 놈이 들어왔다고 착각**"]}, None),
    ("드러나고 많이 긁는 곳", "얼굴,", {"kind": "icontext", "icon": "scan-face", "text": ["얼굴 · 눈가 · 목", "**드러나고 많이 긁는 곳부터**"]}, AI + "영상_창가거울_턱선_목_칙칙한톤_만지는_여성_minimax.mp4"),
    ("장벽이 또 열려요", "장벽이", {"kind": "iconlist", "rows": [["brick-wall", "장벽이 열리고"], ["hand", "긁어서 틈이 커지고"], ["flame", "염증이 장벽을 또 연다"]], "foot": "**고리가 돈다**"}, None),
    # PART 2 세 군데 막기
    ("딱 세 군데를 막는", None, {"kind": "part", "num": 2, "total": 3, "title": "세 군데 막기", "sub": "새는 장벽 · 들어오는 물질 · 긁는 손"}, None),
    ("샤워는 미지근한 물로", "샤워는", {"kind": "checklist", "items": ["미지근한 물로 10분 안에", "비누는 땀 나는 곳에만", "문지르지 말고 눌러서 닦기", "보습제는 얇게 **한 겹만**"], "caption": "새는 장벽 막기"}, None),
    ("여러 개를 겹겹이", "겹겹이", {"kind": "icontext", "icon": "layers", "text": ["여러 개를 겹겹이 바르면", "**자극받을 성분만 늘어난다**"]}, "영상_세면대_앰플세럼크림_겹겹이_바르다_따끔.mp4"),
    ("가습기나 빨래로", "40", {"kind": "icontext", "icon": "droplets", "big": "40~60%", "text": ["실내 습도"]}, "영상_가습기_옆_홍조_여성_미소.mp4"),
    ("세안제로 여러 번 씻으라는", "세안제로", {"kind": "icontext", "icon": "ban", "text": ["세안제로 여러 번 X", "**물로 씻어 내기만**"]}, None),
    ("고리를 가장 빨리 돌리는", "고리를", {"kind": "punch", "lines": [["고리를 가장 빨리 돌리는 건"], ["긁는", "손"]], "box": "손"}, None),
    ("얼음팩을 오래 대면", "얼음팩을", {"kind": "warning", "tag": "주의", "text": ["얼음팩을 오래 대면", "**더 붉어지고 화끈거릴 수**"]}, None),
    # PART 3 약
    ("그런데 이렇게 해도 가려우면", None, {"kind": "part", "num": 3, "total": 3, "title": "약", "sub": "왜 잠깐만 들을까"}, None),
    ("정말 잘 듣습니다", "두드러기처럼", {"kind": "icontext", "icon": "pill", "text": ["먹는 항히스타민제", "두드러기에는 **잘 듣는다**"]}, None),
    ("습진 환자에게 연고에 더해서", None, {"paper": ["Matterne U et al. · Cochrane Database Syst Rev 2019",
                                  "Oral H1 antihistamines as 'add-on' therapy to topical treatment for eczema",
                                  "We did not find consistent evidence that H1 AH treatments are effective as 'add-on' therapy for eczema"],
                          "ko": ["습진 · 연구 25편 3,285명", "연고에 먹는 항히스타민제를 더해도", "**일관된 효과 근거 부족**"]}, None),
    ("약이 약해서가 아니라", "약이", {"kind": "punch", "lines": [["약이 약한 게 아니라"], ["과녁이", "다르다"]], "box": "다르다"}, None),
    ("다음은 연고로", "연고로", {"kind": "icons", "title": "다음은 연고", "items": [["스테로이드 연고", "pill-bottle"], ["엘리델 · 프로토픽", "droplet"], ["약국 가려움 연고", "spray-can"]]}, "영상_약국봉투_털어_비슷한_연고들_늘어놓는_여성.mp4"),
    ("끊으면 다시 올라오고 그래서", "끊으면", {"kind": "graph", "title": "바르면 빨리 좋아지지만", "stop": "끊음", "lines": ["좋아진 것 같다가", "다시 올라옴"]}, None),
    ("열린 장벽을 막아 주는 약이", "열린", {"kind": "icontext", "icon": "shield", "text": ["염증을 **누르는** 약이지", "장벽을 **막는** 약이 아니다"]}, "영상_연고_바르고_가라앉았다_다시_붉어지는_여성.mp4"),
    ("끊으면 오히려 더 붉어지고", None, {"paper": ["Hajar T et al. · J Am Acad Dermatol 2015 · 체계적 문헌고찰",
                                           "A systematic review of topical corticosteroid withdrawal (\"steroid addiction\") in patients with atopic dermatitis and other dermatoses",
                                           "TCS withdrawal was reported mostly on the face and genital area (99.3%)"],
                                   "ko": ["스테로이드 연고를 오래 쓰다 끊으면", "**붉어지고 화끈거리는 반동**", "보고의 99.3%가 얼굴·생식기"]}, None),
    ("스테로이드가 섞인 복합제", "복합제가", {"kind": "warning", "tag": "주의", "text": ["약국 가려움 연고에도", "**스테로이드가 섞인 복합제**"]}, None),
    # 정리
    ("장벽이 열리면서 시작돼요", "장벽이", {"kind": "iconlist", "rows": [["brick-wall", "장벽이 열리고"], ["zap", "신경이 올라오고"], ["flame", "꽃가루·진드기로 염증"]], "foot": "염증이 다시 **장벽을 망가뜨린다**"}, None),
    ("고리를 끊으려면 새는 장벽", "고리를", {"kind": "checklist", "items": ["새는 장벽", "들어오는 알레르기 물질", "긁는 손"], "caption": "이 세 군데를 막으세요"}, None),
    # 마무리
    ("구독과 좋아요", "구독과", {"kind": "icontext", "icon": "thumbs-up", "text": ["구독 · 좋아요 · **하이프**", "부탁드립니다"]}, None),
    ("연고를 끊으면 더 심해지는 분들도", None, {"kind": "punch", "lines": [["연고를 끊으면 더 심해져도"], ["치료가", "됩니다"]], "box": "됩니다"}, None),
    ("천연 성분으로 새는 장벽부터", "천연", {"kind": "icontext", "icon": "leaf", "text": ["장벽 손상을 개선하는 **천연 성분**", "스테로이드·엘리델 없이"]}, "영상_욕실_거울_앞_크림_바르는_여성_미소.mp4"),
    ("치료를 충분히 하고도", "치료를", {"kind": "icontext", "icon": "badge-check", "text": ["충분히 치료하고도 효과가 없으면", "**치료비 전액 환불**"]}, None),
    ("고정 댓글을", "고정", {"kind": "iconlist", "rows": [["message-circle", "치료 문의 → **고정 댓글**"], ["users", "인터뷰 · 비포앤애프터 → **설명란**"]], "foot": "고맙습니다"}, None),
]

BROLL = [
    ("찬 바람 불기 시작하면", "찬", AI + "영상_가을공원_꽃가루_목_긁는_여성_minimax.mp4"),  # 문장 시작(0.1초)은 앞 쉼이 잘려 자리가 없다: 첫 낱말 시각으로
    ("그래서 보습제를 더 바르고", None, "영상_연고_튜브_쌓인_선반_볼에_연고_바르는_여성_구진.mp4"),
    ("가려운 곳에만 연고를 바르니까", None, "영상_어두운_방_서랍_뒤지는_우울한_여성.mp4"),
    ("솔직히 환절기에 잠깐", None, "영상_욕실_손에_크림_덜어_미소짓는_여성.mp4"),
    ("연고를 바르면 잠깐 괜찮다가", "끊으면", "영상_세안후_볼코_붉어져_눈감는_여성.mp4"),  # v2: 카드가 6초에서 끝나 빈 자리
    ("오늘은 이 고리가 어떻게", "그래서", "영상_피부과_약국_앞_처방전_보는_여성.mp4"),
    ("가려우면 긁게 되죠", None, "영상_다리_피부_긁는_수건_여성_가려움.mp4"),
    ("장벽이 멀쩡하면", None, "영상_거울_앞_수건_여성_얼굴_홍조_만지기.mp4"),
    ("긁고, 긁으니까 틈이", None, "영상_침실_수건_여성_양볼_홍조.mp4"),
    ("건조한 공기와 뜨거운 샤워", "건조한", "영상_샤워_홍조_고통_우는_여성.mp4"),
    ("먼저 새는 장벽부터", None, "영상_미지근한물_문지르지않고_세안하는_여성.mp4"),
    ("수건으로 문지르지 말고", "닦은", AI + "영상_밝은욕실_수건으로_세게_문질러_붉어진_볼_여성_minimax.mp4"),
    ("외출하고 들어오면", None, "영상_세면대_물_세안_홍조_여성.mp4"),
    ("꽃가루가 피부에 붙은 채로", None, "영상_땀젖은_운동복_미지근한물_헹구고_갈아입는_여성.mp4"),
    ("이불과 베개 커버는", "이불과", AI + "영상_밝은침실_이불_베개커버_걷어_세탁바구니_여성_minimax.mp4"),
    ("손에 묻은 균까지", "손에", "영상_소파_가려워_턱이마_긁는_여성_구진.mp4"),
    ("긁는 대신 시원한 물수건을", "시원한", AI + "영상_밝은욕실_찬물수건_붉은볼_목에_대고_편안해지는_여성_minimax.mp4"),
    ("손톱은 짧게 자르시고", None, "영상_새벽3시_침대_볼_화끈거려_잠못드는_여성.mp4"),
    ("제일 먼저 드시는 게", None, AI + "영상_밝은식탁_알약_먹고_팔안쪽_긁는_여성_minimax.mp4"),
    ("붉은 게 가라앉고 가려움도", None, "영상_연고_튜브_볼에_바르기_클로즈업_홍조.mp4"),
    ("얼굴처럼 얇은 피부에", None, "영상_침대_누운_심한_홍조_여성.mp4"),
    ("약국에서 처방 없이 사는", None, "영상_약국_앞_처방전_보며_걱정하는_홍조_여성.mp4"),
    ("지금 쓰시는 연고에 스테로이드가", "병원이나", "영상_약국_약사에게_연고_성분_묻는_여성.mp4"),
    ("열린 장벽 아래로 신경이 올라와", "긁으면", "영상_거울_앞_홍조_수건_여성.mp4"),  # v2: 정리 카드 뒤 빈 자리
    ("가려운 데 연고만 바르면 잠깐", None, "영상_더붉어진얼굴_뾰루지_연고_다시꺼내는_여성.mp4"),
    ("해마다 이맘때 연고만", None, "영상_밤_스마트폰_병원_예약_검색_지친_여성.mp4"),
    ("병원을 몇 군데씩 거치고도", None, "영상_밤책상_병원영수증_한약봉지_한숨쉬는_여성.mp4"),
    ("올해 환절기는 가렵지 않게", None, "영상_깨끗한피부_연고_서랍에_넣고_웃는_여성.mp4"),
]
# 하이라이트(콜드 오픈): 연고 바르는 자료 영상 위에 질문 문구 (v2: 원장님 사진은 빼기로, 2026-12-06 사용자)
HOOK_ANCHOR = "이 약들은 염증을 눌러 주는 약이지"
BROLL_HOOK = [
    {"hook": 0, "offset": 0.0, "len": 5.0, "asset": "영상_연고_들고_볼_만지는_걱정_여성.mp4", "mode": "full", "keep": True},
]

FIX = {
    "환절 기": "환절기", "피부 장벽": "피부장벽", "각질 세포": "각질세포", "집 먼지 진드기": "집먼지진드기", "집먼지 진드기": "집먼지진드기",
    "LED": "엘리델", "엘리데": "엘리델", "프로토 픽": "프로토픽", "코크랜": "코크란", "코크렌": "코크란", "항히스타민 제": "항히스타민제",
    "스테로이드 연구": "스테로이드 연고", "큰 돈": "큰돈", "비포 앤 애프터": "비포앤애프터", "비포앤 애프터": "비포앤애프터",
    "슬라이드 하시면": "슬라이드하시면", "30 %": "30%", "60 %": "60%", "진먼지 진드기": "집먼지진드기",
    "눈과 목처럼": "눈가, 목처럼", "관역이": "과녁이", "보고 돼": "보고돼", "짚어드릴게요": "짚어 드릴게요",
    "쌓여있고": "쌓여 있고", "맞춰주시고요": "맞춰 주시고요", "헹궈주세요": "헹궈 주세요", "씻어내기만": "씻어 내기만",
    "대주세요": "대 주세요", "눌러주는": "눌러 주는", "막아주는": "막아 주는", "들어있는지": "들어 있는지",
    "처방해준": "처방해 준", "이미 정리하겠습니다": "정리하겠습니다",  # v2: 지운 문장의 첫 낱말이 자막에 남음
    "모아본": "모아 본", "땀나고": "땀 나고", "가려운데 연고만": "가려운 데 연고만",
}

# 배경 장면이 없는 문장·펀치·아이콘 카드는 시각이 가장 가까운 자료 영상에서 한 장 뽑아 깐다 (CLAUDE.md: 카드 절반쯤 배경)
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
    part = [find(sents, words, a, None)[0] for a in ("고리의 시작은 장벽", "딱 세 군데를 막는", "결국 약을 찾게", "장벽이 열리면서 시작돼요")]
    plan = {
        "title": "환절기 가려움증·알레르기 피부염", "hooks": [{"from": hook, "to": hook}],
        "keywords": [], "skip": [], "cut": [[306.1, 312.15]],  # v2: '이미 오래 바르셨다면 … 줄이셔야 합니다' 문장 삭제 (원본 초)
        "chapters": [{"from": 0, "label": "환절기 가려움증"}, {"from": part[0], "label": "가려움의 고리"},
                     {"from": part[1], "label": "세 군데 막기"}, {"from": part[2], "label": "약이 잠깐만 듣는 이유"},
                     {"from": part[3], "label": "정리"}],
        "progress": {"labels": ["고리", "생활", "약"], "chapters": [1, 2, 3]},
        "hook_text": "연고 바르면 낫는데\n**왜 또 가려울까?**",
        "fix": FIX, "slide_at": slide_at, "slide_skip": [], "slide_hide": [],
    }
    broll = list(BROLL_HOOK)
    for anchor, key, f in BROLL:
        sent, off = find(sents, words, anchor, key)
        broll.append({"at": sent, "offset": off, "asset": f, "mode": "full", "keep": True})
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/환절기_가려움.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    print(len(cards), "cards,", len(broll), "broll, hook", hook, "parts", part)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
