"""냄새·두피염 편: "매일 씻는데 왜 냄새가 나죠?" 비누부터 바꾸지 마세요 (원장님 촬영 가편, 2026-12-28) 프로젝트.

대본: 드라이브 '냄새 두피염' v3. 전 구간 1.25배속, 가편에 필터가 들어 있어 --no-beauty.
v3부터 환자 인터뷰를 넣는다 (2026-12-30 사용자). 해외 전문가 인용은 넣지 않는다.
짧은 판은 TRIM=1.
원장님이 말로 답하지 않은 '1등이 의외'의 답(중년 남성)은 Mitro 2012 논문 카드로 화면에 보여 준다.
C·BROLL의 첫 값은 원본 초(가편 시각). 그 초에 시작하는 낱말에 맞춰 띄운다.

사용법: python examples/냄새_두피염_make_project.py 작업/work 작업/slides.pptx
"""
import json
import os
import re
import sys

EP = "deliverables/냄새_두피염/"
NAME = "냄새_두피염"
AI = "자료-ai클립/"


def ic(icon, *text, **k):
    return {"kind": "icontext", "icon": icon, "text": list(text), **k}


def pu(box, *lines):
    return {"kind": "punch", "lines": [list(l) if isinstance(l, tuple) else [l] for l in lines], "box": box}


def pp(src, title, quote, *ko):
    return {"paper": [src, title, quote], "ko": list(ko)}


# (원본 초, 카드, 배경 영상)
C = [
    (23.5, pu("아닙니다", "비누 잘못이", "아닙니다"), None),
    (33.1, ic("target", "기름샘이 빽빽한 곳", "바로 **목 뒤**"), AI + "영상_샤워실_비누거품_목뒤_닦는_남성_뒷모습_minimax.mp4"),
    (42.5, ic("stethoscope", "피부과에서 안 나아서 온", "**난치성 환자** 이야기만 했는데"), "영상_진료실_손으로_설명하는_남성.mp4"),
    (67.9, pu("피부 문제", "씻는 문제가 아니라", "피부 문제"), None),
    (72.5, {"kind": "checklist", "title": "오늘 이야기", "items": ["비누를 바꿔도 **냄새가 그대로**인 이유", "목 뒤에서 **한 뼘 위**에 있는 것", "씻을 냄새 vs **치료할 냄새**"]}, None),
    (94.0, {"kind": "part", "num": 1, "total": 4, "title": "비누의 한계", "sub": "바꿔도 그대로인 이유"}, None),
    (109.0, {"kind": "merge", "title": "냄새가 생기는 과정", "chips": ["피부 기름", "공기", "시간"], "result": "산화된 기름 냄새"}, None),
    (117.4, pp("Haze S et al. · J Invest Dermatol 2001", "2-Nonenal newly found in human body odor tends to increase with aging",
               "2-Nonenal ... was detected only in older subjects (40 y or older)", "사람 몸에서 나는 냄새 성분", "**마흔 넘은 사람에게서만** 나온 성분", "2-Nonenal"), None),
    (125.4, ic("droplets", "산화된 기름이 많을수록", "이 성분도 **많다**"), "영상_피부_피지_모공_클로즈업.mp4"),
    (136.4, pp("Mitro S et al. · PLoS One 2012", "The smell of age: perception and discrimination of body odors of different ages",
               "body odors from the Old-age group were rated as less intense and less unpleasant than body odors originating from Young and Middle-age donors",
               "나이대별 냄새 1등은?", "**중년 남성** (45~55세)", "75세 이상이 오히려 가장 약했다"), None),
    (143.2, ic("droplet", "**묻은 기름**만 닦는다", "내일 나올 기름은 못 닦는다"), AI + "영상_세면대_비누_바디워시_여러개_맡아보는_남성_minimax.mp4"),
    (158.6, pu("물만 지나간 것", "씻은 게 아니라", "물만 지나간 것"), None),
    (167.6, ic("check", "쓰던 비누 거품으로", "**머리카락 나는 선**까지"), AI + "영상_샤워_샴푸거품_두피마사지_머리감는_남성_minimax.mp4"),
    (176.0, {"kind": "part", "num": 2, "total": 4, "title": "씻고 나서 다시 묻는 자리", "sub": "매일 눕는 베개"}, None),
    (186.0, {"kind": "timeline", "title": "베개에 쌓이는 기름", "nodes": [["그저께", "목이 닿고"], ["어제", "또 닿고"], ["오늘", "이미 산패"]]}, None),
    (194.2, pu("다시 댑니다", "방금 씻은 목을", "거기에", "다시 댑니다"), None),
    (198.7, {"kind": "compare2", "title": "속옷과 베개 커버", "left": {"title": "속옷", "sub": "하루면 빤다", "bar": 0.12, "color": "#52B788"},
             "right": {"title": "베개 커버", "sub": "며칠째 그대로?", "bar": 0.95, "color": "#E63946"}, "mid": "vs"}, None),
    (210.1, pp("Sterndorff EB et al. · Environ Res 2020", "The T-shirt microbiome is distinct between individuals and shaped by washing and fabric type",
               "washing in mild detergent had only minor effects on the composition and biomass of the microbial community",
               "입던 티셔츠를 순한 세제로 빨면", "세균의 종류도 양도", "**거의 그대로**"), None),
    (224.9, pu("본인만", "이 냄새를", "본인만", "모릅니다"), None),
    (234.9, pp("Dalton P, Wysocki CJ · Percept Psychophys 1996", "The nature and duration of adaptation following long-term odor exposure",
               "For most individuals, reduced sensitivity to the test odorant was still evident up to 2 weeks following the last exposure",
               "집에 같은 향을 2주 두었더니", "향을 치운 뒤에도 **2주까지**", "코가 **익숙해져** 있었다"), None),
    (246.05, ic("users", "같이 사는 사람이", "**나보다 먼저 안다**"), AI + "영상_거실_디퓨저_향_맡아보고_갸웃하는_여성_minimax.mp4"),
    (252.2, ic("users", "냄새난다고 말해 주면", "서운해하지 말고 **확인**"), AI + "영상_소파_남편옆_코막고_고개돌리는_아내_minimax.mp4"),
    (257.4, {"kind": "checklist", "title": "그런데 며칠 지나니까", "items": ["목 뒤도 닦았다", "베개 커버도 빨았다", "그래도 **냄새가 또 난다**"]}, None),
    (262.7, {"kind": "part", "num": 3, "total": 4, "title": "한 뼘 위, 두피", "sub": "기름을 먹고 사는 균"}, None),
    (273.8, ic("users", "병이 없는 사람 머리에도", "**원래 사는 균**"), "영상_두피_모발_비듬_현미경_클로즈업.mp4"),
    (285.6, {"kind": "timeline", "title": "두피에서 벌어지는 일", "nodes": [["지방산", "자극"], ["가려움·각질", "예민한 분"], ["비듬", "떨어지고"], ["지루성 두피염", "염증까지"]]}, None),
    (292.7, pp("Jourdain R et al. · Arch Dermatol Res 2016", "Exploration of scalp surface lipids reveals squalene peroxide as a potential actor in dandruff condition",
               "Squalene, a major sebum component, was significantly more peroxidized in dandruff-affected scalps",
               "비듬 있는 두피를 조사했더니", "기름이 **더 많이 산화**되어 있었다"), None),
    (318.2, pp("Reich H et al. · Acta Derm Venereol 2022", "Prevalence and Increase over Time of Twelve Self-reported Skin Symptoms",
               "Dandruff, body odour, pimples, and an itchy scalp were the 4 most common skin symptoms",
               "독일 전국 조사", "가장 흔한 피부 증상 **4가지**", "비듬 · 체취 · 뾰루지 · 두피 가려움"), None),
    (324.0, {"kind": "icons", "title": "가장 흔한 피부 증상 4가지", "items": [["비듬", "snowflake"], ["체취", "wind"], ["뾰루지", "target"], ["두피 가려움", "hand"]]}, None),
    (327.9, pu("아닙니다", "나만", "그런 게", "아닙니다"), None),
    (332.3, {"kind": "part", "num": 4, "total": 4, "title": "냄새 구별법", "sub": "치료할 냄새인지 3가지만"}, None),
    (349.1, {"kind": "checklist", "title": "하나라도 있으면 두피 염증 신호", "items": ["감아도 **하루 만에** 가렵다", "어깨·베개에 **각질**이 떨어진다", "뒷목 머리선에 **염증**이 자꾸 난다"]}, None),
    (356.0, pu("거꾸로", "이럴 때 많이들", "거꾸로", "하십니다"), None),
    (367.1, pp("Wong LS et al. · Int J Dermatol 2018", "Decrease of superficial serine and lactate in the stratum corneum due to repetitive frictional trauma",
               "a significant increase in the transepidermal water loss (TEWL) and a decrease in NMF",
               "나일론 타월로 2주 문지른 팔", "수분은 **더 빠져나가고**", "보습 성분은 줄었다"), None),
    (379.2, pu("피부 장벽을", "냄새가 아니라", "피부 장벽을", "밀었습니다"), None),
    (396.0, ic("shower-head", "두피가 안 좋으니", "**머리를 덜 감아라?**", tone="red"), AI + "영상_현관거울_안감은_머리_긁고_모자쓰는_남성_minimax.mp4"),
    (403.6, pp("Punyani S et al. · Skin Appendage Disord 2021", "The Impact of Shampoo Wash Frequency on Scalp and Hair Conditions",
               "overall satisfaction with hair and scalp condition was achieved when washing 5-6 times per week",
               "두피에 병이 없는 아시아인 조사", "**주 5~6회** 감을 때", "두피와 머릿결 만족도가 가장 높았다"), None),
    (421.0, pu("안 감는다?", "냄새 때문에", "안 감는다?", "적절하지 않습니다"), None),
    (431.2, ic("stethoscope", "자주 감아서 생긴 게 아니라", "**두피를 치료**해야 하는 증상"), AI + "영상_진료실_두피확대경_검사받는_남성_minimax.mp4"),
    (439.5, ic("repeat", "지루성 두피염은 **만성**", "자꾸 재발한다"), "영상_두피_각질_비듬_긁는_여성.mp4"),
    (449.1, {"kind": "icons", "title": "이러면 치료를 서두르세요", "items": [["뒷목 뾰루지 염증", "flame"], ["머리카락 빠짐", "trending-down"]]}, None),
    (457.6, ic("hospital", "집 앞 피부과에서도", "**얼마든지 나을 수 있다**"), AI + "영상_진료실_두피확대경_검사받는_남성_minimax.mp4"),
    (464.3, ic("clock", "오늘 밤에는", "**딱 하나만**"), AI + "영상_침실_베개에_새커버_씌우는_여성_minimax.mp4"),
    (479.3, {"kind": "checklist", "title": "비누 말고 진료 볼 때", "items": ["잘 닦고 빨아도 **금방 돌아온다**", "세 가지 중 **하나라도** 해당된다"]}, None),
]

# (원본 초, 자료 영상)
A = lambda n: AI + f"영상_{n}_minimax.mp4"
BROLL = [
    (6.6, A("세면대_비누_바디워시_여러개_맡아보는_남성")),
    (12.3, A("소파_남편옆_코막고_고개돌리는_아내")),
    (18.6, A("침실_말없이_베개커버_벗겨_얼룩보는_여성")),
    (27.4, A("3D_피지샘_기름_나와_갈색으로_산화")),
    (36.1, "영상_욕실_티슈로_뒷목_기름_찍어내는_남성_뒤.mp4"),
    (131.2, A("연구실_유리병_천조각_냄새맡는_여성연구원")),
    (241.9, "영상_3D_코속_후각섬모_향기에_둔해짐_뒤.mp4"),
    (313.6, "영상_휴게실_동료에게_못다가가고_뒷목만지는_남성_뒤.mp4"),
    (55.9, A("엘리베이터_셔츠깃_냄새맡고_머쓱한_중년남성")),
    (80.5, "영상_돋보기로_두피_비듬_관찰_날짜뺌.mp4"),
    (89.5, A("베개커버_목닿는자리_누런얼룩_짚는_손")),
    (97.9, A("깎은_사과_갈변_타임랩스")),
    (148.6, A("마트_샴푸_두개_비교하는_여성")),
    (153.6, A("샤워_샴푸거품_두피마사지_머리감는_남성")),
    (162.4, A("샤워실_비누거품_목뒤_닦는_남성_뒷모습")),
    (180.2, A("침실_씻고_베개에_눕는_남성")),
    (205.8, A("3D_면섬유_물에_헹궈도_남은_세균")),
    (218.4, A("베란다_빤_베개커버_널어_말리는_여성")),
    (228.8, A("거실_디퓨저_향_맡아보고_갸웃하는_여성")),
    (267.7, "영상_말라세지아_곰팡이_현미경.mp4"),
    (279.4, A("3D_두피_말라세지아_기름분해_붉어짐_각질")),
    (305.4, A("욕실_수도꼭지_틀어둔채_바닥만_닦는_남성")),
    (337.5, "영상_두피_각질_비듬_긁는_여성.mp4"),
    (341.4, A("사무실_재킷어깨_비듬_터는_남성")),
    (383.2, A("뒷목_머리카락선_염증_더듬는_남성")),
    (361.0, A("때수건_팔_빡빡_밀어_붉어지는")),
    (375.2, A("3D_피부장벽_벽돌_지질시멘트_빠져_틈생김")),
    (387.6, A("현관거울_안감은_머리_긁고_모자쓰는_남성")),
    (412.4, "영상_샤워_머리_감는_여성.mp4"),
    (426.3, "영상_두피_모발_비듬_현미경_클로즈업.mp4"),
    (444.6, "영상_욕실_샴푸_세안제_크림_나란히_세우는_여성.mp4"),
    (468.4, A("침실_베개에_새커버_씌우는_여성")),
    (473.4, A("협탁_새베개옆_달력에_표시하는_손")),
    (487.6, A("진료실_두피확대경_검사받는_남성")),
]
# 자료가 바로 뒤에 오는 카드의 최대 길이 (출력 초). 없으면 카드가 다음 카드까지 6초씩 차지해 자료가 밀려난다.
SLIDE_MAX = {f"{k:02d}": v for k, v in {
    1: 3.05, 2: 4.2, 3: 5.0, 5: 5.9, 6: 3.1, 9: 4.6, 11: 4.3, 12: 3.0, 13: 3.2, 14: 3.4, 17: 5.4, 18: 6.3, 19: 3.0, 21: 4.2,
    24: 3.7, 25: 4.5, 27: 6.2, 31: 4.2, 33: 3.8, 34: 6.4, 35: 3.0, 37: 7.0, 38: 4.0, 40: 4.1, 41: 4.9, 43: 3.2, 44: 5.8}.items()}
HOOK_AT = 306.1   # '목을 아무리 닦아도 바로 위에서 냄새가 계속 만들어지고 있는 거죠'
PARTS = (94.0, 176.0, 262.7, 332.3, 464.3)

FIX = {
    "엄마나 아빠": "엄마 아빠",
    "안 나서 오시는": "안 나아서 오시는", "늘크크": "늙크크", "내세가 또": "냄새가 또", "난성이고": "만성이고", "추습이": "수습이", "일관 건조": "일광 건조",
    "채취,": "체취,", "이틀 있는": "이틀 입는", "댓글 안에": "댓글란에", "닦은데도": "닦았는데도", "노말 플로라": "normal flora", "해보아야죠": "해 봐야죠",
    "해보려고": "해 보려고", "바꿔보고": "바꿔 보고", "밀어보고": "밀어 보고", "맡아보기": "맡아 보기", "재봤더니": "재 봤더니", "해봐야": "해 봐야",
    "묻어있는": "묻어 있는", "빨아봤더니": "빨아 봤더니", "해주시는": "해 주시는", "해주실": "해 주실", "냄새난다고": "냄새난다고", "냄새 난다고": "냄새난다고",
    "목뒤": "목 뒤", "밀어버린": "밀어 버린", "고장난": "고장 난", "피부질환": "피부 질환", "닦아주는": "닦아 주는", "체크를 해보는": "체크를 해 보는",
}



def INTERVIEWS(sents):
    """두피염 환자 인터뷰는 없다 (48편 확인, 2026-12-30). 가장 가까운 '얼굴' 지루성 피부염 환자 두 분을 이름표에 얼굴이라고 밝히고
    치료를 말하는 뒷부분에만 넣는다. 아래 자막·강조 글씨는 keep_h로 잘라낸다."""
    at = lambda k: next(i for i, _, t in sents if k in t)
    b, r = "yt_bGKZDQ6Cs1I.mp4", "yt_rwNtMRZnhJo.mp4"
    return [
        {"at": at("뒷목 뾰루지가"), "clips": [
            {"video": b, "start": 71.55, "end": 80.98, "keep_h": 760, "label": "28세 · 얼굴 지루성 피부염 10년",
             "text": "얼굴에 좀 따갑고 가려운 증상이 제일 심했었어요"},
            {"video": b, "start": 278.2, "end": 281.15, "keep_h": 760, "label": "28세 · 얼굴 지루성 피부염 · 치료 한 달째",
             "fix": {"50 %": "50%", "좋아하시는": "좋아진"}, "text": "저는 한 50% 좋아진 것 같아요"}]},
        {"at": at("집 앞에 피부과"), "clips": [
            {"video": r, "start": 234.25, "end": 242.25, "keep_h": 650, "label": "23세 · 얼굴 지루성 피부염·홍조",
             "text": "한 달쯤부터 갑자기 확 좋아지더니 계속 계단식으로"}]}]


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


def find(sents, words, t):
    """원본 초 t에 가장 가까운 낱말의 시작에 맞춰 (문장 번호, 그 문장 안 초)."""
    s = min((w["s"] for w in words), key=lambda x: abs(x - t))
    idx, st, _ = [x for x in sents if x[1] <= s + 0.06][-1]
    return idx, round(max(0.0, s - st - 0.05), 2) if s - st > 0.15 else 0.0


def make_pptx(path):
    from pptx import Presentation
    from pptx.util import Inches, Pt
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    for _, spec, _ in C:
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
    """TRIM=1이면 앞부분 채널 이야기('냄새 얘기는 저희 채널에서 처음이죠 … 거일 수도 있지만')를 뺀다 (v3 짧은 판)."""
    global C, BROLL
    trim = os.environ.get("TRIM") == "1"
    sents, words = load(work)
    # v2(2026-12-30): scripts/precut.py가 쉼·군말·끄는 말과 1.25배속을 이미 소리에 입힌 새 원본을 쓴다.
    # 아래 시각은 전부 가편 초라서 timemap으로 새 시각으로 옮기고, 편집기는 더 자르지 않는다
    tm = json.load(open(os.path.join(work, "timemap.json"), encoding="utf-8"))

    def M(t):
        for (a, x), (b, y) in zip(tm, tm[1:]):
            if a <= t <= b:
                return x + (y - x) * (t - a) / (b - a) if b > a else x
        return tm[-1][1]
    C = [(M(t), *r) for t, *r in C]
    BROLL = [(M(t), f) for t, f in BROLL]
    make_pptx(pptx)
    cards, slide_at = {}, {}
    prev_bg = None
    for no, (t, spec, bg) in enumerate(C, 1):
        sent, off = find(sents, words, t)
        spec = {k: v for k, v in spec.items() if k != "paper"}
        if not bg and spec.get("kind") in AUTO_BG_KINDS and no % 3:  # 세 장에 한 장은 까만 바탕으로 둔다
            bg = min(BROLL, key=lambda b: abs(b[0] - t))[1]
            if bg == prev_bg:
                bg = None
        prev_bg = bg
        img = f"{EP}card_bg/card{no}.jpg"
        if bg:
            grab_bg(bg, img)
            spec["bg"] = img
        cards[str(no)] = spec
        slide_at[str(no)] = [sent, off] if off else sent
    hook = find(sents, words, M(HOOK_AT))[0]
    part = [find(sents, words, M(t))[0] for t in PARTS]
    first, last = (next(i for i, _, t in sents if k in t) for k in ("저희 채널에서 처음", "영크크"))
    slide_max = {**SLIDE_MAX, "02": 3.0, "20": 4.4}
    plan = {
        "title": "매일 씻는데 왜 냄새가 나죠? 비누부터 바꾸지 마세요", "hooks": [{"from": hook, "to": hook}],
        "keywords": [], "skip": [{"from": first, "to": last}] if trim else [], "cut": [], "cut_tuning": {"GAP_SPLIT": 99, "SILENCE_MIN": 99},
        "chapters": [{"from": 0, "label": "씻어도 나는 냄새"}, {"from": part[0], "label": "비누"}, {"from": part[1], "label": "베개"},
                     {"from": part[2], "label": "두피"}, {"from": part[3], "label": "구별법"}, {"from": part[4], "label": "오늘 밤 할 일"}],
        "progress": {"labels": ["비누", "베개", "두피", "구별법"], "chapters": [1, 2, 3, 4]},
        "hook_text": "매일 씻는데\n**왜 냄새가 날까?**",
        "speed": [], "pip": True,
        "fix": FIX, "slide_at": slide_at, "slide_skip": [], "slide_hide": [3] if trim else [], "sub_drop": [], "interviews": INTERVIEWS(sents), "slide_max": slide_max,
    }
    broll = []
    for t, f in BROLL:
        sent, off = find(sents, words, t)
        if trim and first <= sent <= last:
            continue
        broll.append({"at": sent, "offset": off, "asset": f, "mode": "full", "keep": True})
    broll.append({"hook": 0, "offset": 2.3, "len": 3.0, "asset": A("거실_목뒤_문지르고_손끝냄새_맡는_남성"), "mode": "full"})
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/{NAME}.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    print(len(cards), "cards,", len(broll), "broll, hook", hook, "parts", part)
    for k, v in slide_at.items():
        print(k, v, cards[k].get("kind", "paper"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
