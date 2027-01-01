"""코메닥 롱폼 4편: 다이소 화장품, 사도 되는 것과 돈 써야 하는 것 (얼굴 없는 낭독 편, 2027-01-01) 프로젝트.

대본: deliverables/코메닥_롱폼04/대본.txt (사용자 확정). 찾기·카드 배경·둘째 쓰임 자르기는 롱폼02·03 스크립트의 함수를 쓴다.
사용법: python examples/코메닥_롱폼04_make_project.py 작업/work 작업/slides.pptx
→ 작업/slides.pptx + examples/코메닥_롱폼04.{cards,plan,broll}.json
"""
import difflib
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
_s = importlib.util.spec_from_file_location("kmd03", os.path.join(HERE, "코메닥_롱폼03_make_project.py"))
k3 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(k3)
base = k3.base
cuts = k3.cuts

EP = "deliverables/코메닥_롱폼04/"
NAME = "코메닥_롱폼04"
N = lambda s: f"자료-ai클립/영상_{s}_minimax.mp4"  # noqa: E731  (클립 폴더)
L = lambda s: f"영상_{s}.mp4"  # noqa: E731  (자료 폴더 맨 위)


def S(s, ss):
    """클립을 ss초부터 쓴다 (핵심 동작이 뒤에 있는 클립)."""
    out = f"파생컷/영상_{s}_minimax_{ss}초부터.mp4"
    dst = os.path.expanduser("~/lib/" + out)
    if not os.path.exists(dst):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(ss), "-i", os.path.expanduser("~/lib/" + N(s)), "-an", "-c:v", "libx264", "-crf", "16", dst], check=True)
    return out


CARD = {"kind": "punch", "lines": [["많이 바르는 건", "싸게"], ["조금 바르는 건", "제대로"]], "box": "제대로"}
# (대본 구절, 그 안의 낱말, 카드, 배경 영상)
C = [
    ("이십만 원짜리라면", None, {"kind": "compare2", "left": {"title": "8천 원", "sub": "20만 원짜리, 하루에", "bar": 0.95, "color": "#ff8a7a"},
                          "right": {"title": "200원", "sub": "5천 원짜리, 하루에", "bar": 0.05}, "mid": "vs", "caption": "50g 한 통을 25일에 쓸 때"}, None),
    ("그래서 한 줄입니다", None, CARD, N("매장_화장품매대_앞_휴대폰_보며_망설이는_여성")),
    ("고르는 건 두 가지만", "향이", {"kind": "checklist", "items": ["**향이 없는** 것", "발랐을 때 **안 따가운** 것"], "caption": "촉촉한 크림 고르기"}, None),
    ("그런데 사람들이 실제로", None, {"paper": ["Petersen B, Wulf HC · Photodermatol Photoimmunol Photomed 2014",
                                     "Application of sunscreen: theory and reality"],
                            "ko": ["실제로 바르는 선크림 양", "**기준의 1/5 ~ 1/2**", "기준 2mg/cm², 실제 0.39~1.0mg/cm²"]}, None),
    ("하나, 통에", None, {"kind": "checklist", "items": ["**기능성화장품**이라고 적혀 있다", "발라도 **눈이 안 시리다**", "**두 번** 발라도 안 아깝다"], "caption": "선크림, 세 가지만"}, None),
    ("파는 화장품들을 모아서", None, {"paper": ["Temova Rakuša Ž, et al. · J Cosmet Dermatol 2021",
                                     "Retinoid stability and degradation kinetics in commercial cosmetic products"],
                            "ko": ["파는 레티놀 화장품, 여섯 달 뒤", "**0% ~ 80% 사라짐**", "제품마다 크게 달랐다"]}, None),
    ("속이 훤히 비치는", None, {"kind": "iconlist", "title": "레티놀은 통을 보세요", "rows": [["eye-off", "**빛이 안 드는** 통"], ["hand", "짜서 쓰는 **튜브·펌프**"], ["hourglass", "**작은 것**, 석 달 안에"]]}, None),
    ("크림 바르고 나서", "쌀알만큼", {"kind": "icontext", "icon": "droplet", "text": ["자꾸 트는 데만", "바셀린 **쌀알만큼**"]}, N("손끝에_바셀린_얇게_바르는_손")),
    ("아침에는", None, {"kind": "iconlist", "title": "아침", "rows": [["droplets", "순하게 씻기"], ["hand", "크림"], ["sun", "선크림 **두 번**"]]}, None),
    ("저녁에는", None, {"kind": "iconlist", "title": "저녁", "rows": [["droplets", "씻기"], ["hand", "크림 **목까지 듬뿍**"]], "foot": "레티놀 바르는 날만, 크림 전에 콩알만큼"}, None),
    ("정리해 드릴게요", "크림하고", {"kind": "checklist", "items": ["크림·선크림은 **듬뿍**", "레티놀은 하나만 **콩알만큼**", "이름만 다른 크림은 **안 사기**"]}, None),
    ("아까워서 못 쓰고 있는", None, {"kind": "icontext", "icon": "message-circle", "text": ["아까워서 못 쓰는 화장품", "**댓글로 알려 주세요**"]}, N("화장대_서랍에_아낀_크림_넣고_닫는_손")),
]

# (대본 구절, 그 안의 낱말, 자료 파일). 같은 자료의 두 번째 쓰임은 뒷부분만 잘라 쓴다
BROLL = [
    # 도입
    ("비싼 크림 사서", None, N("밝은화장대_손끝_크림_조금_덜어내는_접사")),
    ("차라리 다이소", None, N("생활용품매장_바구니_들고_걷는_40대_여성")),
    ("촉촉한 걸로만", None, N("손바닥에_크림_듬뿍_짜서_펴는_손")),
    ("촉촉한 걸로만", "이십만", N("밝은욕실_크림_아껴_점찍어_바르는_40대_여성")),
    ("그렇다고 다이소에서", None, N("매장_크림통_집었다_내려놓는_40대_여성")),
    ("누구는 다이소", "사지", N("소파_휴대폰_검색하며_읽는_여성")),
    # 나한테만 아까운 돈
    ("아이 선크림은", None, N("공원_아이에게_선크림_발라주는_엄마")),
    ("부모님 댁에는", None, N("부모님께_보낼_크림_택배상자에_담는_손")),
    ("그런데 내 크림은", None, N("빈_튜브_가위로_잘라_크림_긁는_손")),
    ("통 벽에 붙은", None, N("밝은욕실_크림통_바닥_면봉으로_긁는_40대_여성")),
    ("큰맘 먹고", None, N("소파_휴대폰_결제_망설이는_40대_여성")),
    ("집에 와서", None, N("새_크림통_열고_향_맡으며_웃는_여성")),
    ("그런데 다음 날부터", None, N("밝은화장대_손끝_크림_조금_덜어내는_접사")),
    ("손끝에 콩알만큼", "이마에", N("밝은욕실_크림_아껴_점찍어_바르는_40대_여성")),
    ("목은 안 발라요", None, N("창가거울_턱선_목_칙칙한톤_만지는_여성")),
    ("선물 받은", None, N("화장대_서랍에_아낀_크림_넣고_닫는_손")),
    ("그러다 어느 날", None, N("오래된_크림_냄새_맡고_아쉬워하는_여성")),
    ("궁상맞은", None, N("밝은욕실_거울_볼_들어보며_체념하는_40대_여성")),
    # 아낄 수밖에 없었던 이유
    ("그런데요", None, N("밝은책상_노트북_영상보며_턱괴고_보는_여성")),
    ("얼굴하고 목까지", None, L("욕실_손에_크림_덜어_미소짓는_여성")),
    ("얼굴하고 목까지", "검지", N("검지_한마디_길이로_크림_짜기_접사")),
    ("아침저녁이면", None, N("밝은욕실_목까지_크림_듬뿍_바르는_여성")),
    ("바닥이 보여요", None, N("크림통_점점_비어가는_타임랩스")),
    ("매일 점심", None, N("식당_점심_한상_차려지는_식탁")),
    ("저라도 아껴", None, L("화장대_라벨없는_화장품_뒤집어보는_여성")),
    ("한 달이면 없어질", None, L("벽달력_날짜에_동그라미_치는_여성")),
    ("크림이 나빠서도", None, N("창가거울_턱선_목_칙칙한톤_만지는_여성")),
    ("같은 오십", None, N("매대_거의_빈_줄에서_튜브_집는_손")),
    ("목까지 내려갈", None, N("밝은욕실_목까지_크림_듬뿍_바르는_여성")),
    ("손등에도", None, N("손등에_남은_크림_문지르는_손")),
    # 매대 앞에서
    ("그래서 싼 걸", None, N("생활용품매장_바구니_들고_걷는_40대_여성")),
    ("크림만 스무", None, N("매장_화장품매대_앞_휴대폰_보며_망설이는_여성")),
    ("휴대폰으로 후기를", "누구는", N("소파_휴대폰_검색하며_읽는_여성")),
    ("서 있다가", "결국", N("매대_거의_빈_줄에서_튜브_집는_손")),
    ("남들이 많이", None, N("화장대_크림통_뒤집어_휴대폰으로_찍는_40대_여성")),
    ("집에 오면 그런", None, N("서랍속_쓰다만_화장품_뒤적이는_손")),
    ("싸게 산 것 같은데", None, L("욕실_샴푸_세안제_크림_나란히_세우는_여성")),
    ("꼼꼼하지 않아서", None, N("밝은창가_화장품병_상자에_정리하는_걱정스러운_여성")),
    ("이거 하나 들고", None, N("매장_크림통_집었다_내려놓는_40대_여성")),
    ("매대 앞에서 딱", None, L("화장대_화장품_고르는_여성")),
    # 많이 바르는 것
    ("먼저 많이 바르는", None, N("손바닥에_크림_듬뿍_짜서_펴는_손")),
    ("수분크림, 바디로션", "그냥", L("팔에_로션_바르는_홍조_여성")),
    ("이 크림들이", None, S("손등_크림막_위에_맺히는_물방울", 2.2)),
    ("그 일을 하는 재료는", None, N("연구실_흰크림_비커에_젓는_손")),
    ("저도 만들어", None, N("공방_크림에_오일_섞어_통에_담는_손")),
    ("묵직한", None, N("스튜디오_고급_유리_크림통_회전")),
    ("그 기분이", None, N("새_크림통_열고_향_맡으며_웃는_여성")),
    ("다만 그 병", None, N("고급_크림통_손끝으로_조금만_찍고_닫는_손")),
    ("처음 사신 날", None, L("크림_통_들고_볼에_바르는_여성")),
    ("팔 안쪽에", None, N("팔안쪽에_크림_시험삼아_바르는_손")),
    ("안 맞아도 발에", None, N("팔꿈치에_크림_듬뿍_바르는_손")),
    ("안 맞아도 못 버려요", "아까워서", L("세면대_앰플세럼크림_겹겹이_바르다_따끔")),
    # 금방 씻어 내는 것
    ("씻어 내는 것도", None, L("거품_세안_헤어밴드_여성")),
    ("생각해 보면", None, L("미지근한물_문지르지않고_세안하는_여성")),
    ("거기에 콜라겐이", None, N("세면대_거품_물에_씻겨_내려감")),
    ("씻고 나서", None, N("밝은욕실_클렌징오일_볼_문지르는_여성")),
    ("마스크팩도", None, N("거실소파_마스크팩_붙이고_쉬는_여성")),
    ("기미를 빼", None, L("깨끗한피부_현관문_나서며_웃는_여성")),
    ("중요한 날", None, N("거실소파_마스크팩_붙이고_쉬는_여성")),
    ("그건 천 원으로도", None, L("깨끗한피부_창가_머그컵_미소_여성")),
    # 이름을 안 알려 드리는 이유
    ("그래서 제품 이름은", None, N("연구실_흰크림_비커에_젓는_손")),
    ("저는 이름 말고", None, L("화장대_라벨없는_화장품_뒤집어보는_여성")),
    # 선크림
    ("제일 헷갈리는", None, N("창가_선크림_두_손가락에_길게_짜기")),
    ("한 유튜버가", None, N("밝은책상_노트북_영상보며_턱괴고_보는_여성")),
    ("한 유튜버가", "다이소는", S("시험실_선크림_유리판에_펴_재는_손", 2.2)),
    ("문제가 된 여덟", "문제가", N("화장대_크림통_뒤집어_휴대폰으로_찍는_40대_여성")),
    ("그 뉴스를", None, N("식탁_선크림_내려놓으며_휴대폰_보는_여성")),
    ("아이 얼굴에도", None, N("공원_아이에게_선크림_발라주는_엄마")),
    ("그런데 저는 그 숫자", None, L("거울_앞_튜브_크림_짜는_여성_미소")),
    ("선크림 통에 적힌", None, N("창가_선크림_두_손가락에_길게_짜기")),
    ("사도요", "아까워서", N("식탁_선크림_내려놓으며_휴대폰_보는_여성")),
    ("그래서 선크림도", None, N("현관거울_선크림_펴바르는_여성")),
    ("한 번 바르고", None, L("볼에_크림_바르는_여성_거울_2")),
    ("그것만 해도", None, N("현관거울_선크림_펴바르는_여성")),
    ("아이한테는", None, N("거실_도망가는_아이_선크림_발라주는_엄마")),
    ("내 얼굴에도 그만큼", None, L("욕실_거울_앞_크림_바르는_여성_미소")),
    # 레티놀
    ("이제 조금 바르는", None, N("손끝에_콩알만큼_레티놀크림_짜기_접사")),
    ("잔주름이", None, N("밝은욕실_거울_볼_들어보며_체념하는_40대_여성")),
    ("레티놀은 까다로워요", None, N("창가_투명병_세럼_갈색으로_변함_불투명튜브")),
    ("통에는 똑같이", None, L("흰_연고통_성분표_읽고_노란통과_비교")),
    ("그러니까 이건", None, L("화장대_화장품_고르는_여성")),
    ("그럼 무조건", None, N("스튜디오_고급_유리_크림통_회전")),
    ("욕실에 두지", None, N("창가_투명병_세럼_갈색으로_변함_불투명튜브")),
    ("이건 아껴서", None, L("벽달력_날짜에_동그라미_치는_여성")),
    ("저녁에, 얼굴", None, N("손끝에_콩알만큼_레티놀크림_짜기_접사")),
    ("재미있죠", None, N("저녁화장대_선물크림_꺼내_듬뿍_바르는_여성")),
    ("콩알만큼은, 원래", None, L("욕실_손에_크림_덜어_미소짓는_여성")),
    ("붉고 따가운", None, L("손거울_보며_볼_만지는_홍조_여성")),
    # 앰플
    ("그럼 앰플은", None, N("화장대_앰플병_여러개_손바닥에_덜기")),
    ("똑같이 물어보시면", None, L("볼에_세럼_바르는_여성_미소")),
    ("촉촉하게, 수분", "크림이", L("크림_통_들고_볼에_바르는_여성")),
    ("그럼 따로", None, N("화장대_앰플병_여러개_손바닥에_덜기")),
    ("크림 바르기 전에", None, L("볼에_세럼_바르는_여성_미소")),
    ("그리고 다 비우기", None, N("서랍속_쓰다만_화장품_뒤적이는_손")),
    # 약국
    ("약국은 언제", None, L("약국_약사에게_연고_성분_묻는_여성")),
    ("입가, 코", None, N("손끝에_바셀린_얇게_바르는_손")),
    ("약국이든 마트든", None, N("손등에_남은_크림_문지르는_손")),
    ("집에 남은", None, L("약국봉투_털어_비슷한_연고들_늘어놓는_여성")),
    ("연고는 화장품이", None, L("흰_연고통_성분표_읽고_노란통과_비교")),
    ("얼굴에는 꼭", None, L("약국_약사에게_연고_성분_묻는_여성")),
    # 안 사도 되는 것
    ("마지막으로", None, N("작은_크림통_치우고_큰통_하나_남기는_손")),
    ("눈에 바르는 크림", None, L("욕실_샴푸_세안제_크림_나란히_세우는_여성")),
    ("눈가에 작은", None, N("밝은창가_화장품병_상자에_정리하는_걱정스러운_여성")),
    ("얼굴에 바르던", None, N("창가화장대_크림_듬뿍_바르며_편안한_40대_여성")),
    # 순서
    ("이제 순서만", None, L("식탁_휴대폰_메모앱_입력하는_여성_2")),
    ("너무 짧죠", None, N("소파_휴대폰_결제_망설이는_40대_여성")),
    ("그런데 피곤한", None, N("밤_부엌_설거지_마치고_어깨푸는_여성")),
    ("설거지", None, N("밤_부엌_설거지_마치고_어깨푸는_여성")),
    ("두 개는", None, L("거울_앞_튜브_크림_짜는_여성_미소")),
    # 마무리
    ("그리고 오늘 저녁에", None, N("저녁화장대_선물크림_꺼내_듬뿍_바르는_여성")),
    ("냄새나 색이", None, N("오래된_크림_냄새_맡고_아쉬워하는_여성")),
    ("멀쩡하면", None, N("창가화장대_크림_듬뿍_바르며_편안한_40대_여성")),
    ("좋은 날 쓰려고 아껴", None, S("아침화장대_아끼던_크림_열며_미소짓는_40대_여성", 1.6)),
    ("비싼 걸 못 써서", None, L("창가거울_볼_만지며_안도_미소_여성")),
    ("이 영상은", None, N("부모님께_보낼_크림_택배상자에_담는_손")),
    ("구독해 두시면", None, N("공방_크림에_오일_섞어_통에_담는_손")),
]
INTERVIEWS = [
    {"at": "그래서 제품 이름은", "clips": [{"video": "yt_UJ_cLU-55sE.mp4", "start": 534.45, "end": 541.82, "label": "20대 · 지루성 피부염 6년", "keep_h": 890,
        "subs": [[0.0, 2.0, "사람마다 다 피부 타입이 달라서"], [2.0, 5.75, "아무리 남들이 좋다고 하는 그런 화장품을 써도"], [5.75, 7.37, "안 맞는 분들이 계시잖아요"]]}]},
]
MERGE, FIX = [("네", "곳에서")], {}
CHAPTERS = [(None, "다이소, 사도 되는 것"), ("아이 선크림은", "나한테만 아까운 돈"), ("그런데요", "아낄 수밖에 없었던 이유"), ("그래서 싼 걸", "매대 앞에서"),
            ("먼저 많이 바르는", "많이 바르는 것: 크림"), ("씻어 내는 것도", "금방 씻어 내는 것"), ("제일 헷갈리는", "선크림"), ("이제 조금 바르는", "돈 쓸 곳: 레티놀"),
            ("그럼 앰플은", "앰플과 약국"), ("마지막으로", "안 사도 되는 것"), ("이제 순서만", "바르는 순서"), ("정리해 드릴게요", "이제 내 차례")]

# 자막에 보일 숫자. 화면 맞추기(BROLL·C의 구절)는 대본 글자로 하고, 끝에 words.json만 바꾼다
SHOW = [("이십만", "20만"), ("오십 그램이", "50g이"), ("오십 그램", "50g"), ("일 그램쯤", "1g쯤"), ("이 그램이고요.", "2g이고요."), ("이십오 일이면", "25일이면"), ("팔천", "8천"), ("오천", "5천"), ("이백 원입니다.", "200원입니다."), ("이백 원이면,", "200원이면,"),
        ("이십 분,", "20분,"), ("십 분을", "10분을"), ("일 분도", "1분도"), ("오만", "5만"), ("오분의 일에서", "5분의 1에서"), ("팔십 퍼센트가", "80%가"), ("천 원짜리", "천 원짜리")]


def script_words(work):
    """받아쓰기 시각에 대본 낱말을 입힌다 (words.asr.json → words.json). 자막이 대본과 글자까지 같아진다."""
    n = lambda t: re.sub(r"[^가-힣0-9]", "", t)  # noqa: E731
    lines = open(os.path.join(EP, "대본.txt"), encoding="utf-8").read().split("\n")
    P = " ".join(x for x in lines if x and x[0] != "#").split()
    W = json.load(open(os.path.join(work, "words.asr.json"), encoding="utf-8"))
    out = []
    for o, a, b, c, d in difflib.SequenceMatcher(None, [n(x) for x in P], [n(x["w"]) for x in W], False).get_opcodes():
        if o == "equal":
            out += [{**W[c + i], "w": P[a + i]} for i in range(b - a)]
        elif b > a:
            s, e = (W[c]["s"], W[d - 1]["e"]) if d > c else (W[c]["s"] - .3, W[c]["s"])
            L = [len(n(x)) for x in P[a:b]]
            for i in range(b - a):
                out.append({"w": P[a + i], "s": round(s + (e - s) * sum(L[:i]) / sum(L), 2), "e": round(s + (e - s) * sum(L[:i + 1]) / sum(L), 2)})
    json.dump(out, open(os.path.join(work, "words.json"), "w", encoding="utf-8"), ensure_ascii=False)


def show_numbers(work):
    p = os.path.join(work, "words.json")
    w = json.load(open(p, encoding="utf-8"))
    for a, b in SHOW:
        k, i = len(a.split()), 0
        while i < len(w):
            if " ".join(x["w"] for x in w[i:i + k]) == a:
                B = b.split()
                w[i:i + k] = [{"w": t, "s": w[i + j]["s"], "e": w[i + k - 1]["e"] if j == len(B) - 1 else w[i + j]["e"]} for j, t in enumerate(B)]
            i += 1
    json.dump(w, open(p, "w", encoding="utf-8"), ensure_ascii=False)


def length(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.expanduser("~/lib/" + f)], capture_output=True, text=True, check=True).stdout)


def second_half(f, d, ln):
    """두 번째 쓸 때는 필요한 길이를 남기고 되도록 뒤에서 잘라 다른 컷으로 쓴다."""
    ss = max(0, round(min(3, d - ln - .5), 1))
    out = f"파생컷/{os.path.basename(f)[:-4]}_뒤{ss}.mp4"
    dst = os.path.expanduser("~/lib/" + out)
    if not os.path.exists(dst):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(ss), "-i", os.path.expanduser("~/lib/" + f), "-an", "-c:v", "libx264", "-crf", "16", dst], check=True)
    return out


def main(work, pptx):
    script_words(work)
    base.fill_short_gaps(work)
    k3.MERGE = MERGE
    k3.merge_words(work)
    sents, words = base.load(work)
    base.C = C
    base.make_pptx(pptx)
    cards, slide_at = {}, {}
    for no, (anchor, key, spec, bg) in enumerate(C, 1):
        sent, off = base.find(sents, words, anchor, key)
        spec = {k: v for k, v in spec.items() if k != "paper"}
        if bg:
            spec["bg"] = f"{EP}card_bg/card{no}.jpg"
            base.grab_bg(bg, spec["bg"])
        cards[str(no)] = spec
        slide_at[str(no)] = [sent, off] if off else sent
    at = lambda a: base.find(sents, words, a, None)[0]  # noqa: E731
    papers = {f"{i:02d}": 7.5 for i, c in enumerate(C, 1) if "paper" in c[2]}
    plan = {
        "title": "다이소 화장품, 어디까지", "hooks": [], "keywords": [], "skip": [], "cut": [],
        "chapters": [{"from": at(a) if a else 0, "label": t} for a, t in CHAPTERS],
        "hook_text": "비싼 크림,\n**아껴** 바르지 마세요",
        "interviews": [dict(iv, at=at(iv["at"])) for iv in INTERVIEWS],
        "fix": FIX, "slide_at": slide_at, "slide_skip": [], "slide_max": papers, "slide_hide": [], "pip": False,
        "cut_tuning": {"SILENCE_MIN": 1.2, "GAP_SPLIT": 1.2},  # 낭독의 쉼을 자르지 않는다
    }
    t0 = {x[0]: x[1] for x in sents}
    ev = [(t0[v[0]] + v[1] if isinstance(v, list) else t0[v], f"카드{k}") for k, v in slide_at.items()]
    rows = []
    for anchor, key, f in BROLL:
        sent, off = base.find(sents, words, anchor, key)
        rows.append((t0[sent] + off, sent, off, f))
    rows.sort()
    T = sorted([[r[0], r] for r in rows] + [[e[0], None] for e in ev] + [[words[-1]["e"], None]], key=lambda x: x[0])
    for _ in range(20):  # 3초가 안 되는 화면은 앞뒤 화면에서 시간을 빌린다 (편집기는 3초보다 짧은 화면을 뺀다)
        for i in range(1, len(T) - 1):
            need = 3.35 - (T[i + 1][0] - T[i][0])
            if T[i][1] and need > .01:
                a = min(need, max(0, T[i][0] - T[i - 1][0] - 3.35))
                T[i][0] -= a
                if T[i + 1][1]:
                    T[i + 1][0] += min(need - a, max(0, T[i + 2][0] - T[i + 1][0] - 3.35))
    rows = [(x[0], x[1][1], x[1][2] + x[0] - x[1][0], x[1][3]) for x in T if x[1]]
    ev = sorted(ev + [(r[0], r[3]) for r in rows]) + [(words[-1]["e"], "끝")]
    broll, count = [], {}
    for t, sent, off, f in rows:
        count[f] = count.get(f, 0) + 1
        assert count[f] < 3, f"세 번 쓰임: {f}"
        nxt = next(x for x in ev if x[0] > t + .01 or x[0] == t and x[1] != f)
        d = length(f)
        ln = min(nxt[0] - t, 6.5)  # 다음 화면까지의 길이를 적는다. 안 적으면 4.5초씩 깔려 뒤 클립이 밀리고 빠진다
        if nxt[0] - t > min(6.5, d - .2) or nxt[0] - t < 3.05:
            print(f"  간격 {t:.1f}→{nxt[0]:.1f} ({nxt[0] - t:.1f}초, 클립 {d:.1f}초) {f} → {nxt[1]}")
        if off < 0:  # 앞 문장에서 시작하면 그 문장 번호로 적는다
            sent = max((x for x in sents if x[1] <= t), key=lambda x: x[1])[0]
            off = t - t0[sent]
        broll.append({"at": sent, "offset": round(off, 2), "asset": second_half(f, d, ln) if count[f] == 2 else f, "mode": "full", "keep": True, "len": round(ln, 2)})
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/{NAME}.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    show_numbers(work)
    k = cuts.split_sentences(json.load(open(os.path.join(work, "words.json"), encoding="utf-8")))
    assert [round(x.start, 1) for x in k] == [x[1] for x in sents], "숫자를 바꾸고 문장 번호가 달라짐"
    print(len(cards), "cards,", len(broll), "broll, slides", slide_at)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
