"""환절기 가려움증 '고리' 편 (원장님 직접 촬영 원본, 대본 v9, 2026-12-11) 프로젝트: 카드 설정·편집 계획·자료 배치를 만든다.

원장님이 대본을 그대로 읽지 않고 풀어 말한 곳이 많다 (연고 네 개 일화 → '연고를 몇 개씩 가지고 오시는 분').
그래서 발표 슬라이드 138장 중 실제로 한 말에 맞는 카드만 고르고, 카드 문구도 한 말에 맞춰 다시 적었다.
카드는 그 말을 하는 낱말이 나오는 시각에 뜨게 원본 음성 인식(words.json)에서 구절을 찾아 맞춘다.
가편 없는 원본이라 군말·씹힌 말·앞 테이크는 무음마다 끊어 다시 인식한 조각(scripts/chunk_reasr.py)으로 찾아 계획 cut에 넣었다.
대본: 도입~발견 1.25배속, 정리 1.5배속, 마무리 1.25배속. 맨 앞 하이라이트는 대본 지정 문장('염증을 눌러주는 약이지…').

사용법: python examples/환절기_고리_make_project.py 발표.pptx work/words.json
→ examples/환절기_고리.{cards,plan,broll}.json
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from autoedit import cuts  # noqa: E402

EP = "deliverables/환절기_고리/"
AI = "자료-ai클립/"

# 슬라이드 번호: (카드를 띄울 구절, 카드 설정)
CARDS = {
    # 도입
    1: ("연고를 바르면 낫는데", {"kind": "punch", "lines": [["연고 바르면 낫는데"], ["왜 또", "가려울까?"]], "box": "가려울까?"}),
    2: ("약이 약해서가", {"kind": "icontext", "icon": "pill", "strike": True, "tone": "red", "text": ["약이", "**약해서가** 아닙니다"]}),
    3: ("약이 겨눈 곳과", {"kind": "icontext", "icon": "target", "variant": "mark", "text": ["약이 겨눈 곳 ≠", "**가려움이 시작되는 곳**"]}),
    6: ("병원에서 처방받은", {"kind": "icons", "title": "들고 오시는 연고", "items": [["병원 처방", "stethoscope"], ["약국에서 산 것", "pill"], ["쓰다 남은 것", "package"]]}),
    11: ("찬바람이 불면", {"kind": "icons", "title": "찬 바람 불면", "items": [["팔 · 목이 근질", "hand"], ["얼굴이 따끔", "scan-face"], ["긁다가 잠이 깸", "alarm-clock"]]}),
    13: ("연고를 바르면 며칠은", {"kind": "graph", "title": "연고를 끊으면", "stop": "끊음", "base": "괜찮은 상태", "lines": ["다시 올라오고", "전보다 더 심하게"]}),
    16: ("연고를 많이 쓰는 게", {"kind": "punch", "lines": [["연고를 많이 쓰는 게"], ["잘못된 건", "아닙니다"]], "box": "아닙니다"}),
    19: ("처음부터 다른 곳을", {"kind": "icontext", "icon": "target", "variant": "top", "text": ["그 약들은 처음부터", "**다른 곳**을 겨누고 있었다"]}),
    20: ("없는 분들을", {"kind": "checklist", "title": "이 영상이 필요 없는 분", "items": ["가려움이 처음 → **피부과부터**", "보습만 해도 가라앉는 분", "연고 끊어도 다시 안 올라오는 분"]}),
    25: ("해마다 겨울이 오면", {"kind": "checklist", "title": "이 영상이 필요한 분", "accent": 2, "accent_label": "여러 번",
                          "items": ["해마다 겨울, **같은 자리**가 가렵다", "연고는 바르는 동안만 듣는다", "끊을 때마다 **더 심해진다**"]}),
    # PART 1 가려움의 고리
    28: ("가려움의 고리", {"kind": "part", "num": 1, "total": 3, "title": "가려움의 고리", "sub": "시작은 피부 맨 바깥 장벽"}),
    31: ("공기가 건조해지고", {"kind": "iconlist", "rows": [["wind", "건조한 공기"], ["shower-head", "뜨거운 물 샤워"]], "foot": "**시멘트(지질)**가 먼저 빠진다"}),
    34: ("습도와 기운이", {"ko": ["습도와 기온이 떨어지면", "**피부 장벽 기능이 떨어지고**", "피부염이 쉽게 악화된다"]}),
    35: ("구멍이 나는 거죠", {"kind": "punch", "lines": [["담장에"], ["구멍이", "난다"]], "box": "난다"}),
    36: ("손등 말고", {"kind": "icontext", "icon": "hand", "side": "right", "text": ["손등 말고 **손바닥**으로", "얼굴을 천천히 쓸어 보세요"]}),
    38: ("빠지고 있다는 신호", {"kind": "icontext", "icon": "triangle-alert", "variant": "top", "text": ["까끌까끌 · 하얀 가루", "**시멘트가 빠지는 신호**"]}),
    41: ("가려움을 느끼는 신경", {"ko": ["피부가 건조해지면", "**가려움 신경이 표피 쪽으로 올라온다**"]}),
    46: ("이게 알레르기", {"kind": "punch", "lines": [["이게"], ["알레르기", "피부염"]], "box": "피부염"}),
    49: ("이 염증이 다시", {"kind": "cycle", "items": [["brick-wall", "장벽이 열림"], ["zap", "신경이 예민"], ["hand", "긁어서 틈이 커짐"],
                                                ["flame", "면역 염증"]], "center": ["가려움의", "**고리**"], "hot": 3, "laps": 2}),
    50: ("연고는 이 고리에", {"kind": "icontext", "icon": "circle-help", "variant": "mark", "text": ["연고는 이 고리의", "**어디를** 막고 있었을까?"]}),
    # PART 2 오늘 저녁의 고리
    54: ("오늘 저녁을 한번", {"kind": "part", "num": 2, "total": 3, "title": "오늘 저녁의 고리", "sub": "몸을 챙기려던 선택들"}),
    58: ("혈관을 넓혀서", {"kind": "iconlist", "rows": [["thermometer-sun", "뜨거운 음식 · 술"], ["flame", "혈관이 넓어져 피부로 열"], ["zap", "올라온 신경이 **바로 가려움**"]]}),
    62: ("따뜻해질수록", {"kind": "icontext", "icon": "thermometer", "tone": "red", "text": ["피부가 따뜻해질수록", "가려움은 **더 커진다**"]}),
    63: ("하필 밤입니다", {"kind": "punch", "lines": [["그런데 이때가"], ["하필", "밤"]], "box": "밤"}),
    66: ("자는 동안에는", {"ko": ["자는 동안에는", "**피부 온도가 오르고**", "수분이 더 빠져나간다"]}),
    67: ("최악의 조합", {"kind": "icons", "title": "최악의 조합", "items": [["몸은 데워지고", "thermometer"], ["장벽은 마르고", "droplets"], ["신경은 올라와", "zap"]]}),
    71: ("똑같은 하루가", {"kind": "icontext", "icon": "repeat", "variant": "top", "text": ["그날 저녁", "**똑같은 하루**가 또 시작된다"]}),
    72: ("몸을 챙기려고", {"kind": "punch", "lines": [["몸을 챙기려던 선택이"], ["고리를", "돌린다"]], "box": "돌린다"}),
    74: ("전기장판 같은 것들은", {"kind": "checklist", "title": "끊는 법", "items": ["국물은 **한 김 식혀서**", "가려운 주에는 **술 줄이기**", "전기장판은 이불만 데우고 끄기", "히터 바람은 몸에 닿지 않게"]}),
    78: ("샤워 직후", {"kind": "icontext", "icon": "droplets", "side": "right", "text": ["보습제는 **샤워 직후 · 자기 전**", "로션보다 꾸덕한 크림"]}),
    80: ("침실은 조금", {"kind": "icontext", "big": "40~60%", "text": ["침실은 서늘하게", "**습도는 40~60%**"]}),
    82: ("악화를 막는", {"kind": "icontext", "icon": "shield-check", "variant": "mark", "text": ["다 낫는 건 아니지만", "**악화를 막는 기본 세팅**"]}),
    # PART 3 약이 겨눈 곳
    83: ("아까 그 질문으로", {"kind": "part", "num": 3, "total": 3, "title": "약이 겨눈 곳", "sub": "연고는 고리의 어디를 막았나"}),
    88: ("목이 진짜 아픈", {"kind": "icontext", "icon": "user-round", "variant": "top", "text": ["파스는 아픈 곳만", "진짜 이유인 **자세**는 그대로"]}),
    91: ("두드러기처럼", {"kind": "icontext", "icon": "pill", "text": ["먹는 항히스타민제", "두드러기 가려움엔 **잘 듣는다**"]}),
    95: ("코크란 리뷰", {"ko": ["습진에 항히스타민제를 더해도", "**가려움을 줄인다는 확실한 근거는 없다**", "코크란 리뷰 · 25개 연구"]}),
    98: ("필요한 때 짧게", {"kind": "icontext", "icon": "badge-check", "variant": "top", "text": ["필요할 때 짧게 쓰면", "**좋은 약**"]}),
    102: ("끊으면 오히려", {"ko": ["얇은 피부에 오래 바르다 끊으면", "**더 붉어지고 화끈거릴 수 있다**"]}),
    104: ("갑자기 혼자 끊으면", {"kind": "warning", "tag": "주의", "text": ["갑자기 혼자 끊지 말고", "**진료 받으며 줄이세요**"]}),
    106: ("엘리델이나 프로토픽", {"kind": "icons", "title": "바르면 빨리 좋아지는 약", "items": [["스테로이드 연고", "pill"], ["엘리델", "pipette"], ["프로토픽", "pipette"]]}),
    109: ("염증을 눌러주는", {"kind": "iconlist", "rows": [["flame", "염증을 **누르는** 약"], ["brick-wall", "열린 장벽을 막는 약은 아니다"]]}),
    112: ("끊으면 다시 올라오고 그래서", {"kind": "cycle", "items": [["pill", "바르면 가라앉음"], ["rotate-ccw", "끊으면 다시"], ["trending-up", "더 센 약으로"]],
                                     "center": ["연고의", "**고리**"], "hot": 2, "laps": 2}),
    113: ("연고가 약해서가 아니라", {"kind": "punch", "lines": [["약해서가 아니라"], ["타겟이", "달랐다"]], "box": "달랐다"}),
    114: ("어디에서든 끊을", {"kind": "icontext", "icon": "split", "text": ["이 고리는", "**어디서든** 끊을 수 있다"]}),
    117: ("이미 크게 손상된", {"kind": "icontext", "icon": "building", "strike": True, "tone": "red", "variant": "top", "text": ["크게 손상된 장벽은", "**집에서 닫기 어렵다**"]}),
    # 정리 (1.5배속)
    120: ("정리하면", {"kind": "iconlist", "title": "정리", "rows": [["brick-wall", "장벽이 열리며 시작"], ["refresh-ccw", "신경과 염증이 서로를 키우고"], ["building", "생활 습관이 고리를 돌린다"]]}),
    123: ("염증 하나만", {"kind": "icontext", "icon": "flame", "side": "right", "text": ["연고는 **염증만** 누른다", "장벽이 열려 있으면 다시"]}),
    # 마무리
    128: ("방법이 없는 게", {"kind": "icontext", "icon": "sparkles", "variant": "top", "text": ["몇 년째 못 끊어도", "**방법이 없는 게 아닙니다**"]}),
    129: ("천연 성분의", {"kind": "iconlist", "rows": [["leaf", "장벽 손상을 개선하는 **천연 성분**"], ["shield", "손상된 각질층부터"], ["sparkles", "스테로이드 · 엘리델 없이"]]}),
    132: ("전액을 환불", {"kind": "icontext", "icon": "badge-check", "text": ["충분히 치료하고도 효과가 없으면", "**치료비 전액 환불**"]}),
    133: ("고정 댓글을", {"kind": "iconlist", "rows": [["message-circle", "치료 문의는 **고정 댓글**"], ["send", "인터뷰 · 전후는 **설명란 링크**"]]}),
    136: ("타겟이 잘못된", {"kind": "punch", "lines": [["약이 약해서가 아니라"], ["타겟이", "잘못됐다"]], "box": "잘못됐다"}),
    137: ("이번 겨울은", {"kind": "icontext", "icon": "brick-wall", "variant": "mark", "text": ["올겨울은 가려운 곳 말고", "**장벽부터**"]}),
}

# 자료 영상: (구절, 파일). 생성 클립은 2026-12-11 vidIQ MiniMax H3
BROLL = [
    ("연고를 몇 개씩 가지고", AI + "영상_진료실책상_가방에서_연고튜브_네개_꺼내놓는_손_minimax.mp4"),
    ("연고 몇 개씩은", "영상_약국봉투_털어_비슷한_연고들_늘어놓는_여성.mp4"),
    ("밤에는 긁다가", AI + "영상_새벽침실_자다가_팔긁다_깨는_여성_minimax.mp4"),
    ("올겨울도", "영상_겨울거리_쇼윈도_코옆_각질_만지는_여성.mp4"),
    ("누구라도 할 수", "영상_연고_들고_볼_만지는_걱정_여성.mp4"),
    ("처방도 하고 판매도", "영상_약국_약사에게_연고_성분_묻는_여성.mp4"),
    ("보습만 해도", "영상_욕실_손에_크림_덜어_미소짓는_여성.mp4"),
    ("한두 주 바르고", "영상_깨끗한피부_연고_서랍에_넣고_웃는_여성.mp4"),
    ("벽돌처럼", AI + "영상_3D_피부장벽_벽돌_지질시멘트_빠져_틈생김_minimax.mp4"),
    ("까끌까끌하거나", "영상_코_피부_각질_만지는_여성_클로즈업.mp4"),
    ("옷이 스치기만", AI + "영상_3D_건조피부_가려움신경_표면으로_자라오름_minimax.mp4"),
    ("긁으니까 구멍이", "영상_소파_가려워_턱이마_긁는_여성_구진.mp4"),
    ("꽃가루나", AI + "영상_3D_꽃가루진드기_틈으로_침투_면역세포_공격_minimax.mp4"),
    ("몸부터 녹이려고", AI + "영상_주방식탁_찌개_소주_마시고_볼달아올라_목긁는_여성_minimax.mp4"),
    ("전기장판을 뜨뜻하게", AI + "영상_침실_전기장판_이불속_팔안쪽_긁는_여성_minimax.mp4"),
    ("새벽 3시쯤", "영상_새벽3시_침대_볼_화끈거려_잠못드는_여성.mp4"),
    ("다음날 아침", "영상_연고_바르고_가라앉았다_다시_붉어지는_여성.mp4"),
    ("국물은 조금", AI + "영상_식탁_국물_후후_식혀먹는_여성_minimax.mp4"),
    ("히터 바람은", AI + "영상_거실_온풍기바람_얼굴에서_돌려놓는_여성_minimax.mp4"),
    ("꾸덕한 크림", "영상_팔에_로션_바르는_홍조_여성.mp4"),
    ("습도는 40", "영상_가습기_옆_홍조_여성_미소.mp4"),
    ("파스를 붙이는", AI + "영상_사무실_목뒤에_파스_붙이는_여성_minimax.mp4"),
    ("그런데 환절기 가려움은", AI + "영상_밝은식탁_알약_먹고_팔안쪽_긁는_여성_minimax.mp4"),
    ("스테로이드가 들어있는지", "영상_흰_연고통_성분표_읽고_노란통과_비교.mp4"),
    ("당장 이 각질층", "영상_더붉어진얼굴_뾰루지_연고_다시꺼내는_여성.mp4"),
    ("증상이 올라오는 시기가", "영상_연고_튜브_쌓인_선반_볼에_연고_바르는_여성_구진.mp4"),
    ("해마다 연고만", AI + "영상_잠든아이_팔긁는손_살며시_잡아주는_엄마_minimax.mp4"),
    ("큰 돈 쓰고", "영상_밤책상_병원영수증_한약봉지_한숨쉬는_여성.mp4"),
    ("비포 앤 애프터", "영상_깨끗한피부_현관문_나서며_웃는_여성.mp4"),
]

# 원본 기준 잘라낼 구간 [시작, 끝] (무음마다 끊어 다시 인식한 조각으로 찾았다, chunks.tsv)
CUT = []

# 환자 인터뷰: 대본 '[환자 인터뷰 삽입] 치료를 마친 분의 이야기' 자리 (원장님 '치료가 다 된 분의 이야기도 들어보실래요' 바로 뒤)
# 밤에 긁다 깨던 분들이 나은 말로만 잇는다 (아토피 손 묶고 자던 분 → 이제 안 묶어도 / 얼굴 피부염 울면서 깨던 분 → 잠을 자기 시작)
INTERVIEWS = [
    {"at": "연고를 끊으면 더 심해져서", "clips": ["iv141", "iv194", "iv160"]},
]

FIX = {
    "보석제": "보습제", "기운이 떨어지면": "기온이 떨어지면", "당장의 이 피부장벽": "담장, 이 피부장벽", "보호가 되어": "보고가 되어",
    "진먼지 진드기": "집먼지진드기", "가려고요": "가렵고요", "어디를 맞고": "어디를 막고", "쇠잔잔": "술 한잔", "열이 물리게": "열이 몰리게",
    "몸은 로션보다는": "묽은 로션보다는", "60 %": "60%", "항이스타민제": "항히스타민제", "연고들을 모은": "연구들을 모은",
    "모든 문원과": "모든 문헌과", "줄일제는": "줄일지는", "재할 일": "제 할 일", "당장 이 각질층": "담장, 이 각질층", "가벼움은": "가려움은",
    "그 중": "그중", "글딱 깨는": "긁다 깨는", "누르는데 그치지": "누르는 데 그치지", "세로이드": "스테로이드", "각질 세포": "각질세포",
    "쌓여있고": "쌓여 있고", "피부 장벽": "피부장벽", "가보셨다면": "가 보셨다면", "가보세요": "가 보세요", "써보는": "써 보는",
    "쓸어보세요": "쓸어 보세요", "확인을 해보시고": "확인을 해 보시고", "들어있는지": "들어 있는지", "불면은": "불면", "깨면은": "깨면", "이러면은": "이러면", "타겟": "타깃", "가렸다가": "가렵다가", "다음날": "다음 날", "줄여주는": "줄여 주는", "눌러주는": "눌러 주는", "막아주는": "막아 주는",
    "보내주시면요": "보내 주시면요", "보내주세요": "보내 주세요", "해주시면": "해 주시면", "표면적으로 올라온다고": "표면 쪽으로 올라온다고", }


def find(words, phrase, after=0.0):
    key = re.sub(r"[^가-힣A-Za-z0-9]", "", phrase)
    flat = [re.sub(r"[^가-힣A-Za-z0-9]", "", w["w"]) for w in words]
    for i in range(len(words)):
        if words[i]["s"] < after:
            continue
        if "".join(flat[i:i + 8]).startswith(key):
            return i
    raise SystemExit(f"못 찾음: {phrase}")


def main(pptx, words_json):
    from pptx import Presentation
    n = len(Presentation(pptx).slides)
    words = json.load(open(words_json, encoding="utf-8"))
    sents = cuts.split_sentences(words)
    sent_of = {i: s for s in sents for i in s.word_ids}

    def at(phrase, lead=0.25):
        i = find(words, phrase)
        s = sent_of[i]
        t = words[i]["s"] - lead
        for a, b in CUT:  # 잘려 나가는 자리에 걸리면 컷 끝으로 민다
            if a <= t < b:
                t = b + 0.02
        return s.idx, round(max(0.0, t - s.start), 2)

    first = lambda p: at(p, lead=0.0)[0]  # noqa: E731
    cards, slide_at = {}, {}
    for no, (phrase, spec) in CARDS.items():
        spec = dict(spec)
        bg = f"{EP}card_bg/card{no}.jpg"
        if os.path.exists(bg):
            spec["bg"] = bg
        cards[str(no)] = spec
        si, off = at(phrase)
        slide_at[str(no)] = [si, off] if off else si
    s_sum, s_end = first("정리하면"), first("해마다 연고만")
    plan = {
        "title": "환절기 가려움증, 가려움의 고리",
        "hooks": [{"from": first("그런데 이 약들은 염증을"), "to": first("그런데 이 약들은 염증을")}],
        "hook_text": "가려움, 연고로\n**왜 안 끝날까?**",
        "keywords": [], "skip": [], "cut": CUT,
        "speed": [{"from": 0, "to": s_sum - 1, "rate": 1.25}, {"from": s_sum, "to": s_end - 1, "rate": 1.5},
                  {"from": s_end, "to": len(sents) - 1, "rate": 1.25}],
        "chapters": [{"from": 0, "label": "환절기 가려움증"}, {"from": first("가려움의 고리"), "label": "가려움의 고리"},
                     {"from": first("오늘 저녁을 한번"), "label": "오늘 저녁의 고리"}, {"from": first("아까 그 질문으로"), "label": "약이 겨눈 곳"},
                     {"from": s_sum, "label": "정리"}],
        "progress": {"labels": ["고리", "오늘 저녁", "약"], "chapters": [1, 2, 3]},
        "fix": FIX, "slide_at": slide_at,
        "slide_skip": sorted(set(range(1, n + 1)) - set(CARDS)), "slide_hide": [],
        "interviews": [{"at": first(iv["at"]), "clips": iv["clips"]} for iv in INTERVIEWS],
    }
    broll = []
    for phrase, asset in BROLL:
        si, off = at(phrase)
        broll.append({"at": si, "offset": off, "asset": asset, "mode": "full", "keep": True})
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/환절기_고리.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    print(len(cards), "cards,", len(broll), "broll,", len(plan["slide_skip"]), "slides skipped")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
