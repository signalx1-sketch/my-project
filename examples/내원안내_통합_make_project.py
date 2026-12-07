"""내원 전 안내 3편 통합본 (2026-12-07) 프로젝트: 슬라이드(카드 자리)·카드 설정·편집 계획·자료 배치를 만든다.

원본 세 편은 슬라이드 화면 녹화(원장님은 오른쪽 아래 작은 화면)에 큰 자막이 구워져 있다. 쓸 구간을 이어 붙이면서
아래 자막 띠를 흐림+어두운 띠로 덮었다 (사용자 선택: 원본 자막을 가리고 새 자막으로). 이어 붙인 본을 '얼굴' 원본으로 놓고
편집기가 카드·자료 영상을 얹는다. 원본 화면(슬라이드·논문·사례 사진·인터뷰)을 최대한 살리려고 --face 0.5로 둔다.

  python examples/내원안내_통합_segments.py 구간 → 이어 붙인 combined.mp4 (scratchpad build.py)
  python examples/내원안내_통합_make_project.py 슬라이드.pptx combined_work/words.json
  → examples/내원안내_통합.{cards,plan,broll}.json
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from autoedit import cuts  # noqa: E402

BG = "deliverables/내원안내_통합/card_bg/"
GREEN, RED, GRAY, ORANGE = "#52B788", "#E63946", "#8A8A8A", "#d9822b"

# (카드를 띄울 낱말, 카드 설정, 배경 그림 번호 또는 None)
C = [
    ("이 영상 보시고 오시면", {"kind": "icontext", "icon": "clipboard-check",
                          "text": ["이 영상 하나로", "**진료 전 궁금증 해결**"]}, 8),
    ("우선 저희 병원 치료 적응증", {"kind": "checklist", "items": [
        "다른 피부과·대학병원·한의원에서 효과 없던 분", "스테로이드·엘리델·이소티논을 끊고 싶은 분",
        "'평생 안고 살라'는 진단을 받은 분", "30대 이후에도 낫지 않는 아토피"], "caption": "이런 분이 오시면 좋습니다"}, None),
    ("저희 병원 치료 부적응증", {"kind": "iconlist", "rows": [
        ["hospital", "대학병원 신약을 더 써 보고 싶다"], ["calendar", "생긴 지 한두 달 된 초기"],
        ["sparkles", "화장품·일상 관리로 나을 것 같다"]], "foot": "이런 분은 안 오셔도 됩니다"}, None),
    ("일단 열대사", {"kind": "punch", "lines": [["열 내리는 치료"], ["하지", "않습니다"]], "box": "않습니다"}, None),
    ("완전 무자극을 합니다", {"kind": "icontext", "icon": "shield-check",
                         "text": ["치료할 때 화장품 없이", "**완전 무자극**"]}, 2),
    ("혈관 억제 효과가 있는 천연물", {"kind": "icons", "items": [["혈관 억제", "activity"], ["피부층 재생", "layers"],
                                                    ["미백", "sun"], ["면역 조절", "shield"]],
                                  "caption": "치료에 쓰는 천연물의 네 가지 효과"}, None),
    ("이런 약물들을 먹어서", {"kind": "icons", "items": [["먹는 약 · 한약/환", "pill"], ["뿌리는 약 · 자윤수액", "spray-can"],
                                            ["내원 치료 · 광선/산소/주입", "hospital"]], "caption": "치료는 세 갈래"}, None),
    ("스테로이드를 끊어야", {"kind": "warning", "tag": "치료 시작 전",
                         "text": ["스테로이드는 **끊고** 시작합니다", "환자 셋 중 한 명이 스테로이드 부작용"]}, None),
    ("다만 테이퍼링을 안 하면", {"kind": "compare2", "title": "테이퍼링", "mid": "vs",
                            "left": {"title": "바로 끊기", "sub": "기간 더 짧음", "bar": 0.45, "color": GREEN},
                            "right": {"title": "서서히 줄이기", "sub": "기간 더 김", "bar": 0.75, "color": GRAY}}, None),
    ("30배에서 50배", {"kind": "icontext", "big": "30~50배",
                     "text": ["전기·초음파 영동으로", "뿌리는 것보다 **깊이 주입**"]}, 4),
    ("40에서 50분", {"kind": "timer", "big": "40~50분", "text": ["한 번 내원하면", "**전신·압출·흉터까지**"]}, None),
    ("1에서 2주 이내", {"kind": "timeline", "title": "약을 끊으면",
                     "nodes": [["마지막 사용", ""], ["1~2주", "리바운드 시작"], ["6~8주", "잦아듦"]], "accent": 1}, None),
    ("총 유병기간에 한 10에서 20", {"kind": "icontext", "big": "10~20%",
                               "text": ["치료 기간은", "**앓은 기간의 10~20%**"]}, 5),
    ("한두 달 되신 분들은", {"kind": "bubble", "tone": "good", "text": ["생긴 지 한두 달이면", "집 앞 피부과부터"],
                        "note": "그래도 안 나으면 연락 주세요"}, None),
    ("앞에서 말씀드린 거에서 2배", {"kind": "segments", "title": "치료 방식별 기간", "segs": [
        {"label": "내원 포함 1배", "w": 0.13, "color": GREEN}, {"label": "비대면 2배", "w": 0.2, "color": ORANGE},
        {"label": "환제 3~4배", "w": 0.3}, {"label": "자윤수액만 5배+", "w": 0.37, "color": RED}]}, None),
    ("치료 성공률이", {"kind": "icontext", "big": "92~95%", "text": ["충분히 치료했을 때", "**치료 성공률**"]}, 6),
    ("저도 치료 못하는 질환", {"kind": "warning", "tag": "한계",
                          "text": ["중증 건선 · 류마티스 · 경피증", "완치가 **어렵습니다**"]}, None),
    ("완치는 충분히 가능합니다", {"kind": "punch", "lines": [["완치는"], ["충분히", "가능합니다"]], "box": "가능합니다"}, None),
    ("간혹 재발돼서", {"kind": "iconlist", "rows": [["zap", "레이저·필러·윤곽주사"], ["pill", "생각 없이 다시 쓴 연고"],
                                             ["sparkles", "화장품 바꾸기·관리샵"]], "foot": "재발은 대부분 이럴 때"}, None),
    ("책임지원제라는", {"kind": "icontext", "icon": "infinity",
                    "text": ["**책임 지원제**", "나을 때까지 추가 비용 없이"]}, 1),
    ("벌써 500회", {"kind": "icontext", "big": "500회", "text": ["중증 아토피 환자", "**추가 비용 없이** 내원 중"]}, None),
    ("치료 중단의 중요한 원인이", {"kind": "icontext", "icon": "heart-handshake",
                             "text": ["치료를 멈추는 이유는", "**효과가 아니라 비용**"]}, 7),
    ("일상 관리로는 낫지 않습니다", {"kind": "checklist", "items": ["설탕 많은 음식", "맵고 뜨거운 음식", "술",
                                                       "심한 운동·사우나"], "caption": "피하면 악화를 막습니다"}, None),
    ("선크림 바르면", {"kind": "bubble", "tone": "bad", "text": ["증상이 심하면", "선크림·보습제·클렌저도 줄이기"],
                   "note": "가벼우면 써도 괜찮습니다"}, 3),
]

# 자료 영상: 낱말 → 파일 (원본 슬라이드에 사진·표·논문이 없는, 말만 이어지는 곳)
BROLL = [
    ("치료 효과가 없었던 분들이", "영상_병원_복도_처방전_서류_보는_우울한_여성.mp4"),
    ("확실하게 약을 끊게", "영상_깨끗한피부_연고_서랍에_넣고_웃는_여성.mp4"),
    ("30대 이후에 아토피가", "영상_다리_피부_긁는_수건_여성_가려움.mp4"),
    ("지루성 피부염이든 주사", "영상_피부과_대기실_홍조_여성.mp4"),
    ("혈관 레이저를 많이", "영상_피부과_레이저_시술_홍조_볼_의사.mp4"),
    ("피부관리실 이런 데서", "영상_피부_관리_기기_얼굴_시술_받는_여성.mp4"),
    ("전기영동이나 초음파영동", "영상_피부과_초음파_기기_시술_받는_여성.mp4"),
    ("집 앞에 피부과에서 낫는", "영상_피부과_진료실_의사_컴퓨터_여성_환자.mp4"),
    ("대학병원에서 효과 없으신", "영상_대학병원_앞_처방전_연고_든_여성.mp4"),
    ("비대면 환자분들이나", "영상_밤에_스마트폰_검색하는_홍조_여성.mp4"),
    ("완치를 할 때까지 안 해서", "영상_깨끗한피부_현관문_나서며_웃는_여성.mp4"),
    ("피부과 레이저 이런 거", "영상_시술후_얼굴_붉어져_손거울보며_굳는_여성.mp4"),
    ("생각 없이 연고를", "영상_더붉어진얼굴_뾰루지_연고_다시꺼내는_여성.mp4"),
    # 비용 파트의 500회·400회 사례 동안 원본 화면에 다른 피부과 이벤트 가격표가 떠 있다 (맥락인 길 건너 피부과 비교는 잘랐다) → 덮는다
    ("저희 인건비도", "영상_병원_상담실_상담_실장과_여성.mp4"),
    ("중증의 홍조 이런 게 오래", "영상_피부과_대기실_처방전_보는_홍조_여성.mp4"),
    ("저렴하다고 생각합니다", "영상_병원_수납_카드_내고_영수증_받는_여성.mp4"),
    ("최후의 희망", "영상_지친_홍조_여성_소파.mp4"),
    ("비용 때문에 치료 중단", "영상_소파_시술영수증_읽고_이마짚는_여성.mp4"),
    ("너무 맵고 뜨거운", "영상_매운_음식_찌개_먹고_홍조_열감_여성.mp4"),
    ("사우나 등", "영상_사우나_땀_홍조_여성_열감.mp4"),
    ("익히지 않는 수산물", "영상_굴_먹는_여성_음식.mp4"),
    ("모든 화장품을", "영상_욕실_화장품_쓰레기통에_버리는_홍조_여성.mp4"),
]

# 자막 교정 (음성 인식 오타 → 슬라이드·원장님 확인 표기)
FIX = {
    "스킨 룩스": "스킨룩스", "스킨록스": "스킨룩스", "뇌원": "내원", "안의원": "한의원", "채득": "체득",
    "더마워브TV": "더마허브TV", "더마어부TV": "더마허브TV", "더마워브": "더마허브", "더마어브": "더마허브", "더마어부": "더마허브",
    "자연수액": "자윤수액", "자연 수액": "자윤수액", "자연수행": "자윤수액", "잔수액": "자윤수액", "자연쇠해 칸팩": "자윤수액 한 팩",
    "자연수환": "자윤수환", "한제를": "환제를", "항온성": "항원성", "피선에": "피지선에", "치료기관": "치료 기간",
    "책임지원제": "책임 지원제", "증상의 마이너스": "증상에 마이너스",
    "주사나 불성 피부염": "주사나 지루성 피부염", "엘리델 프로토픽, 사이폴렌": "엘리델, 프로토픽, 사이폴",
    "사이포리나 듀피젠트 림버크": "사이폴이나 듀피젠트, 린버크", "중고등등": "중고등학생들",
    "나올 수도 있지 않을까": "나을 수도 있지 않을까", "나올 수도 있잖아요": "나을 수도 있잖아요",
    "재미있으신 분들": "미련이 있으신 분들", "나오면 좋고 안 나오면": "나으면 좋고 안 나으면", "나갈 수도": "나을 수도",
    "지루성 폐병": "지루성 피부염", "세로이드": "스테로이드", "류마토에이드나 병피증": "류마티스나 경피증", "혈관념": "혈관염",
    "화학은이": "화근이", "써머지": "써마지", "VBM5에 찍음하고": "브이빔 5회 찍고", "무야내원": "무제한 내원",
    "완치된 때까지": "완치될 때까지", "뇌원 10번만에": "내원 10번 만에", "끓은": "앓은", "50초 할 수 있을 것 같아요": "50% 정도인 것 같아요",
    "우수에 뿌리고": "수액 뿌리고", "불운기가": "붉은기가", "현대선에": "다른 데선", "낳을 때까지": "나을 때까지",
    "치료는 한 3회": "치료는 한 30회", "열대사장애": "열대사 장애", "VBM": "브이빔", "허벌 컴포지션이 바소 컨트릭션": "허벌 컴포지션이 바소컨스트릭션",
    "운드 힐링": "운드 힐링(상처 치유)", "피부증도 두겁게": "피부층도 두껍게", "PIA": "PIH", "이소티노인, 이소트리티노인": "이소티논, 이소트레티노인",
    "니네는": "너네는", "낳느냐": "낫느냐", "제발 질문": "재발 질문", "제발 될까": "재발될까", "이댄 목동": "이대목동",
    "저혈당식이": "저혈당 식이", "2천만 원": "2천만 원", "로데이터": "원본 데이터", "가속적": "가급적", "절병원": "저희 병원", "저병원": "저희 병원", "재병원": "저희 병원",
    # v1 자막 검수 (2026-12-07)
    "의학식품 대학원": "의약식품대학원", "유튜버도": "유튜브도", "아토피가 안 나와서": "아토피가 안 나아서",
    "사이포리나": "사이폴이나", "림버크": "린버크", "재정원단에": "저희 병원에", "베이리엄 시너지 제네시스": "브이빔, 시너지, 제네시스",
    "바속 컨트릭션을": "바소 컨스트릭션을", "플라겐": "콜라겐", "Inflamatory": "Inflammatory", "약대입니다": "약자입니다",
    "가로 끊기": "바로 끊기", "이소티노인, 이소티레티노인": "이소티논, 이소트레티노인", "처음 내려오는 게": "처음 내원한 게",
    "10 %면 6개월이죠": "10%면 6개월이죠", "10 %면 1년": "20%면 1년", "10 %": "10%", "20 %": "20%", "50 %": "50%", "90 %": "90%",
    "주어진다고": "좋아진다고", "치유기간의": "치료기간의", "안 나서": "안 나아서", "혈관 확장에 치료가": "혈관 확장은 치료가",
    "경증이 아토피면": "경증의 아토피면", "자연식이나": "자윤수환이나", "92에서 95 정도": "92에서 95% 정도",
    "재발율": "재발률", "한 요한자분": "이 환자분", "요한자분": "이 환자분", "요한자는": "이 환자는", "요한자": "이 환자",
    "가도 보시고요": "가서 보시고요", "잔슈에 칸텍 만 원": "자윤수액 한 팩 만 원", "24 ,000원": "24,000원", "15 ,000원": "15,000원",
    "몇 10회씩": "몇십 회씩", "6, 70 정도": "60~70% 정도", "VBIM5에 찌듬하고": "브이빔 5회 찍는 데", "10번만에": "10번 만에",
    "알아왔었고": "앓아왔었고", "확 가라는": "확 가라앉는", "승번": "스무 번", "함께합니다. 라고": "함께합니다라고",
    "많이 들어온 음식": "많이 들어간 음식", "붉어지면 모든": "붉어지는 모든", "익히지 않는": "익히지 않은",
    "안 나올 정도": "안 나을 정도", "잔유색만": "자윤수액만", "보즙제": "보습제",
}


def find(words, phrase, after=0.0):
    key = re.sub(r"[^가-힣A-Za-z0-9]", "", phrase)
    flat = [(i, re.sub(r"[^가-힣A-Za-z0-9]", "", w["w"])) for i, w in enumerate(words)]
    for k, (i, _) in enumerate(flat):
        if words[i]["s"] < after:
            continue
        if "".join(t for _, t in flat[k:k + 10]).startswith(key):
            return i
    return None


def make_pptx(path):
    from pptx import Presentation
    from pptx.util import Inches, Pt
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    for _, spec, _ in C:
        s = prs.slides.add_slide(prs.slide_layouts[6])
        tf = s.shapes.add_textbox(Inches(0.8), Inches(1.5), Inches(11.7), Inches(4)).text_frame
        tf.word_wrap = True
        words = spec.get("text") or spec.get("items") or [r[1] for r in spec.get("rows", [])] or \
            [" ".join(l) for l in spec.get("lines", [])] or [spec.get("title", "")]
        for i, t in enumerate(words):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            r = p.add_run(); r.text = str(t if isinstance(t, str) else t[0]).replace("**", ""); r.font.size = Pt(40)
    prs.save(path)


def main(pptx, words_json):
    words = json.load(open(words_json, encoding="utf-8"))
    sents = cuts.split_sentences(words)
    sent_of = {i: s for s in sents for i in s.word_ids}

    def at(phrase, lead=0.25):
        i = find(words, phrase)
        if i is None:
            print("못 찾음:", phrase)
            return None
        s = sent_of[i]
        return s.idx, round(max(0.0, words[i]["s"] - lead - s.start), 2)

    make_pptx(pptx)
    cards, slide_at, hide = {}, {}, []
    for k, (phrase, spec, bg) in enumerate(C, 1):
        spec = dict(spec)
        if bg:
            spec["bg"] = f"{BG}bg{bg}.jpg"
        cards[str(k)] = spec
        p = at(phrase)
        if p is None:
            hide.append(k)
            continue
        slide_at[str(k)] = [p[0], p[1]] if p[1] else p[0]

    def first(p):
        r = at(p, lead=0.0)
        return r[0] if r else None
    parts = [("이 영상 보시고", "안내"), ("우선 저희 병원 치료 적응증", "대상"), ("치료가 효과가 있는 이유", "치료"),
             ("치료 기간은 얼마나", "기간"), ("치료가 과연 되나요", "재발"), ("항상 물어보시는 건 치료비용", "비용"),
             ("일상 관리에 대해서", "관리")]
    chapters = [{"from": first(p) or 0, "label": l} for p, l in parts]
    chapters[0]["from"] = 0
    plan = {
        "title": "스킨룩스 진료 전 안내",
        "hooks": [], "keywords": [], "skip": [], "cut": [],
        "speed": [{"from": 0, "to": len(sents) - 1, "rate": 1.25}],
        "chapters": [],  # 원본 슬라이드에 섹션 제목이 있어 위쪽 탭·라벨은 겹친다 (v1 검수)
        "hook_text": "스킨룩스 진료 전\n**이것만 보고 오세요**",
        "fix": FIX, "slide_at": slide_at, "slide_skip": [], "slide_hide": hide,
    }
    broll = []
    for phrase, asset in BROLL:
        p = at(phrase)
        if p:
            broll.append({"at": p[0], "offset": p[1], "asset": asset, "mode": "full", "keep": True})
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/내원안내_통합.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    print(len(cards), "cards,", len(broll), "broll, hidden", hide)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
