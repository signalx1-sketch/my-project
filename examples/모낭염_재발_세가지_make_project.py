"""모낭염 재발 후속편: 모낭염, 연고 발라도 자꾸 재발하는 진짜 이유 3가지 (원장님 촬영 가편, 2026-12-24) 프로젝트.

대본: 드라이브 '원고 09 - 모낭염, 연고 발라도 자꾸 재발하는 진짜 이유 3가지 (모낭염 재발 후속편)' v7. 전 구간 1.25배속.
환자 인터뷰를 여덟 자리에 넣는다 (사용자: 넣을 수 있는 만큼 충분히). 해외 전문가 인용은 넣지 않는다.
구조는 examples/코메닥_롱폼01_make_project.py와 같다: 구절(ANCHOR)로 sentences.txt에서 문장 번호를 찾고 KEY 낱말 시각에 카드를 띄운다.

사용법: python examples/모낭염_재발_세가지_make_project.py 작업/work 작업/slides.pptx
→ 작업/slides.pptx + examples/모낭염_재발_세가지.{cards,plan,broll}.json
"""
import json
import os
import re
import sys

EP = "deliverables/모낭염_재발_세가지/"
NAME = "모낭염_재발_세가지"
AI = "자료-ai클립/"
PX = "스톡_pexels/"

C = [
    ("재발을 하는 거는", "연고가", {"kind": "punch", "lines": [["연고가 약해서도"], ["관리를 못해서도", "아닙니다"]], "box": "아닙니다"}, None),
    ("모낭염이라는 한 이름 안에", "원인이", {"kind": "icontext", "icon": "layers", "text": ["**모낭염** 한 이름 안에", "원인이 다른 병이 섞여 있다"]}, "영상_거울앞_턱_모낭염_구진_만지는_여성.mp4"),
    ("제가 18년 동안", "18년", {"kind": "icontext", "icon": "stethoscope", "text": ["진료 **18년**", "피부과에서 안 나아서 온 분들"]}, "영상_피부과_의사_상담_돋보기_여성_환자.mp4"),
    ("그래서 오늘은 피부과를", "세", {"kind": "checklist", "title": "오늘 이야기", "items": ["재발하게 만드는 **3가지**", "낫는 중인지 **구별하는 법**"]}, None),
    ("연고를 바르면 가라앉잖아요", None, {"kind": "part", "num": 1, "total": 3, "title": "섞여 있는 병", "sub": "한 이름, 여러 원인"}, None),
    ("안 들은 게 아닙니다", None, {"kind": "punch", "lines": [["연고는 할 일을 했습니다"], ["안 들은 게", "아닙니다"]], "box": "아닙니다"}, None),
    ("근데 그 연고가 목표로", "섞여", {"kind": "icontext", "icon": "target", "text": ["그 연고가 겨냥한 건", "여러 병 중 **하나**"]}, None),
    ("그러다 얼마 안 가서 같은 자리에", "이", {"kind": "icontext", "icon": "repeat", "text": ["이 연고가 안 맞나 보다", "**다른 연고**를 찾게 된다"]}, "영상_약국봉투_털어_비슷한_연고들_늘어놓는_여성.mp4"),
    ("같은 병인가요", "감기도", {"kind": "icons", "title": "열이 난다고 같은 병?", "items": [["감기", "thermometer"], ["독감", "thermometer-sun"], ["폐렴", "activity"]]}, None),
    ("모낭염이 딱 그렇죠", "모낭염이", {"kind": "punch", "lines": [["약은 다 다릅니다"], ["모낭염도", "그렇습니다"]], "box": "그렇습니다"}, None),
    ("모낭에 염증이 생겼다는", None, {"kind": "icontext", "icon": "scan-search", "text": ["모낭염", "= **털구멍에 염증**이 생겼다는 이름"]}, "영상_피지선_모낭_3D_일러스트.mp4"),
    ("세균이 일으킬 수도 있고", None, {"kind": "diverge", "title": "원인은 여러 가지", "from": {"icon": "scan-search", "label": "모낭염"},
                             "branches": [{"icon": "microscope", "label": "세균", "tag": "포도상구균 등"}, {"icon": "sprout", "label": "효모", "tag": "말라세지아"},
                                          {"icon": "search", "label": "모낭진드기", "tag": "모낭충"}]}, None),
    ("아까 말씀드린 그 곰팡이", "말라세지아라는", {"paper": ["Chalupczak NV, Lipner SR · J Fungi 2025 · 리뷰",
                                            "Malassezia Folliculitis: An Underdiagnosed Mimicker of Acneiform Eruptions",
                                            "Its monomorphic, pruritic papules and pustules closely mimic acne vulgaris, often leading to inappropriate antibiotic use."],
                                  "ko": ["말라세지아 모낭염", "**여드름과 닮아** 자주 오진", "맞지 않는 항생제를 쓰게 된다"]}, None),
    ("모낭충도 여드름 비슷한", None, {"paper": ["Elston CA, Elston DM · Clin Dermatol 2014 · 리뷰", "Demodex mites",
                                     "evidence favors their involvement in acneiform eruptions, folliculitis, and a range of eruptions in immunosuppressed patients"],
                           "ko": ["모낭충도", "**여드름 비슷한 발진 · 모낭염**에 관여"]}, None),
    ("그러니까 연고가 맞는 부분은", None, {"kind": "icontext", "icon": "split", "text": ["맞는 부분은 **가라앉고**", "안 맞는 부분은 **그대로 남는다**"]}, None),
    ("근데 이렇게 연고를 바꿔가면서", None, {"kind": "part", "num": 2, "total": 3, "title": "바뀌는 균", "sub": "연고를 바꾸는 사이에"}, None),
    ("약국에서 연고를 사", None, {"kind": "timeline", "title": "안 나으면 또 다음으로", "nodes": [["약국 연고", ""], ["병원 연고", ""], ["다른 피부과", ""]], "accent": 2}, None),
    ("항생제를 오래 쓰는 치료에서는", None, {"paper": ["Worret WI, Fluhr JW · J Dtsch Dermatol Ges 2006 · 리뷰",
                                        "Acne therapy with topical benzoyl peroxide, antibiotics and azelaic acid",
                                        "an increase in drug-resistant resident skin flora with gram-negative microorganisms prevailing, which can lead to gram-negative folliculitis"],
                              "ko": ["항생제 치료의 부작용", "피부에 사는 균이 바뀌어", "**그람음성 모낭염**이 생길 수 있다"]}, None),
    ("장기적으로 항생제를 써서", None, {"paper": ["Tidman MJ · Practitioner 2012", "Prompt treatment of acne improves quality of life",
                                      "'normal' acne can dramatically deteriorate: this may be due to a Gram-negative folliculitis superimposed on acne being treated with long-term antibiotics"],
                            "ko": ["항생제를 오래 쓰던 여드름이", "**갑자기 나빠졌다면**", "그람음성 모낭염이 겹친 것일 수 있다"]}, None),
    ("그러니까 처음 모낭염을 만든", "다른", {"kind": "icontext", "icon": "refresh-ccw", "text": ["처음 균과 **다른 세균**이", "자리를 잡았을 수 있다"]}, "영상_피부_위_세균_미생물_3D_클로즈업.mp4"),
    ("연고는 그대로인데 균이", "균이", {"kind": "punch", "lines": [["연고는 그대로"], ["균이", "바뀌었다"]], "box": "바뀌었다"}, None),
    ("제일 빨리 가라앉는 연고", None, {"kind": "part", "num": 3, "total": 3, "title": "스테로이드", "sub": "제일 빨리 가라앉는 연고"}, None),
    ("또 스테로이드냐고", "붉은", {"kind": "icontext", "icon": "sparkles", "text": ["붉은기 · 가려움이 **금방 가라앉아**", "다 나은 줄 안다"]}, AI + "영상_욕실거울_볼에_연고_펴바르는_여성_minimax.mp4"),
    ("근데 논문을 보면 외용", None, {"paper": ["Christensen RE, Gold JAW, Lipner SR · Cutis 2026 · 리뷰",
                                    "When Fungal Infections Mimic Acne: Diagnostic Pitfalls and Practical Approaches",
                                    "frequent misdiagnosis as acne vulgaris, particularly after topical corticosteroid use alters their clinical appearance ... corticosteroids, which may exacerbate the infection"],
                          "ko": ["바르는 스테로이드를 쓰면", "**병변 모양이 바뀌어** 여드름으로 오진", "감염은 오히려 **악화**될 수 있다"]}, None),
    ("우리나라 논문도 보면", None, {"paper": ["Yu HJ et al. (한양대) · Int J Dermatol 1998",
                                   "Steroid acne vs. Pityrosporum folliculitis: the incidence of Pityrosporum ovale and the effect of antifungal drugs in steroid acne",
                                   "Over 80% of patients with acneiform eruption receiving systemic steroid revealed significant numbers of P. ovale in the lesional follicle."],
                         "ko": ["스테로이드를 먹던", "여드름 모양 발진 환자의 **80% 이상**", "병변 모낭에서 **말라세지아** 다수"]}, None),
    ("넘는 환자의 병변 모낭에서", None, {"kind": "punch", "lines": [["스테로이드를 먹던 환자의"], ["80% 이상", "말라세지아"]], "box": "말라세지아"}, None),
    ("그러니까 스테로이드를 바르고 가라앉았던", "지루성", {"kind": "icontext", "icon": "eye", "text": ["다시 올라올 때는", "**지루성 피부염**과 비슷해 보일 수 있다"]}, None),
    ("그래서 처음이랑 모양이", None, {"kind": "punch", "lines": [["처음과"], ["모양이", "달라진다"]], "box": "달라진다"}, None),
    ("모낭진드기 혹은 다른 여드름균", None, {"kind": "timeline", "title": "시작과 지금이 다르다", "nodes": [["세균 · 모낭충", "시작"], ["스테로이드", "오래 사용"], ["말라세지아 ↑", "지금 모양"]], "accent": 2}, None),
    ("지루성피부염이라는 진단을", None, {"kind": "merge", "title": "새로 붙는 이름", "chips": ["지루성 피부염", "여드름", "접촉성 피부염"], "result": "진단이 여러 갈래로"}, None),
    ("그런데 처음 모양은 이미", None, {"kind": "punch", "lines": [["처음 모양은"], ["이미", "사라진 뒤"]], "box": "사라진 뒤"}, None),
    ("문제는 시간이죠", "연고만", {"kind": "icontext", "icon": "hourglass", "text": ["처음 모양이 사라지면", "원인 찾는 데 **그만큼 오래**"]}, AI + "영상_카페_병원서류_여러장_비교하며_혼란_여성_minimax.mp4"),
    ("그래서 지금 바르는 연고에", None, {"kind": "checklist", "title": "오늘 확인", "items": ["지금 바르는 연고에 **스테로이드**가 있는지", "약 이름을 **약사 · 의사**에게 물어보기"]}, None),
    ("그리고 스테로이드가 들어있으면", "갑자기", {"kind": "warning", "tag": "주의", "text": ["스테로이드를 **혼자 갑자기 끊지 말고**", "처방받은 병원에 물어보며 조절"]}, None),
    ("그럼 지금 내 뾰루지는", None, {"kind": "fork", "title": "지금 내 뾰루지는?", "left": "낫는 중?", "right": "연고가 안 맞나?", "pin": "집에서 확인 2가지", "icon": "search"}, None),
    ("다만 그 전에 집에서", None, {"kind": "punch", "lines": [["집에서 확인할"], ["두 가지"]], "box": "두 가지"}, None),
    ("하나는 연고를 바르는 동안", None, {"kind": "checklist", "title": "확인 ①", "items": ["바르는 동안 **새로 올라오는 게 줄고**", "끊고 나서도 **한동안 괜찮은지**"]}, None),
    ("스테로이드 부작용처럼", "약을", {"kind": "graph", "title": "이러면 낫는 게 아니다", "stop": "끊음", "lines": ["갈수록 약 강도 ↑", "끊으면 일주일 안에 재발"]}, None),
    ("다른 하나는 끊을 때마다", None, {"kind": "checklist", "title": "확인 ②", "items": ["끊을 때마다 **같은 자리**에 올라오는지", "처음과 **모양이 달라지는지**"]}, None),
    ("둘 중 하나라도 해당이", None, {"kind": "punch", "lines": [["하나라도 해당되면"], ["원인이", "남아 있다"]], "box": "남아 있다"}, None),
    ("그리고 기본적으로는 우리 몸의", "면역이", {"kind": "icontext", "icon": "shield-plus", "text": ["**면역**이 좋아져야", "재발이 줄어든다"]}, "영상_창가거울_볼_만지며_안도_미소_여성.mp4"),
    ("그래서 오늘은 딱 하나만", None, {"kind": "phone", "title": "오늘 딱 하나만", "lines": ["올라온 자리 사진 + 날짜", "연고 이름 · 바른 기간", "끊고 나서 달라진 점"]}, None),
    ("모낭염이라는 이름 하나에", None, {"kind": "checklist", "title": "정리", "items": ["한 이름에 **여러 병**이 섞여 있다", "반복하는 사이 **균이 바뀐다**", "스테로이드가 **처음 모양을 바꾼다**"]}, None),
    ("연고를 바르다가 바르면은", "끊으면", {"kind": "punch", "lines": [["연고가 약해서가"], ["아니었습니다"]], "box": "아니었습니다"}, None),
    ("연고를 하나 더 사기 전에", None, {"kind": "punch", "lines": [["연고를 하나 더 사기 전에"], ["모양부터", "사진으로"]], "box": "사진으로"}, "영상_밤_침대_휴대폰_사진첩_스크롤하는_여성.mp4"),
]

BROLL = [
    ("그래서 연고를 바꿔보고", None, AI + "영상_화장대_흰_연고튜브_다섯개_늘어놓고_걱정하는_여성_minimax.mp4"),   # 이 편 전용 생성 클립 4개 (2026-12-26)
    ("보니까 왜 피부과에서", None, "영상_연고_튜브_쌓인_선반_볼에_연고_바르는_여성_구진.mp4"),
    ("그래서 오늘은 피부과를", "끝에는", "영상_욕실_거울_앞_볼_눌러보며_혼란스러운_여성.mp4"),
    ("영상 보시면서 지금 올라온", "연고를", "영상_거울앞_턱_모낭염_구진_만지는_여성.mp4"),
    ("근데 그 연고가 목표로", None, AI + "영상_욕실거울_볼에_연고_펴바르는_여성_minimax.mp4"),
    ("며칠은 조용하니까", None, "영상_깨끗한피부_연고_서랍에_넣고_웃는_여성.mp4"),
    ("그러다 얼마 안 가서 같은 자리에", None, "영상_더붉어진얼굴_뾰루지_연고_다시꺼내는_여성.mp4"),
    ("비슷한 예로 습진", "습진이라는", "영상_다리_피부_긁는_수건_여성_가려움.mp4"),
    ("근데 겉으로는 전부", None, "영상_돋보기로_보는_여드름_구진_피부_클로즈업.mp4"),
    ("저희 병원에 오시는 분들", "이전", AI + "영상_진료실책상_가방에서_연고튜브_네개_꺼내놓는_손_minimax.mp4"),
    ("그럼 연고를 계속 바른다고", None, "영상_연고튜브들_상자에_담아_정리하는_여성.mp4"),
    ("80 % 넘는 환자의", "이런", "영상_말라세지아_곰팡이_현미경.mp4"),
    ("그러니까 스테로이드를 바르고 가라앉았던", None, AI + "영상_3D_피부_구진_크림에_가라앉았다_다른_모양으로_올라옴_minimax.mp4"),
    ("원인을 찾아도 지금", None, "영상_진료실_의사_고개젓자_표정굳는_여성.mp4"),
    ("약 이름을 약국에서", None, "영상_약국_약사에게_연고_성분_묻는_여성.mp4"),
    ("이건 논문이 대신", "논문이", "영상_피부과_진료실_의사_컴퓨터_여성_환자.mp4"),
    ("라는 거죠. 사실 약을", "사실", "영상_벽달력_짚어보고_옅어진_얼굴에_안도하는_여성.mp4"),
    ("스테로이드 부작용처럼", "올려야", "영상_욕실_거울_홍조_얼굴_걱정_여성.mp4"),
    ("원인이 이렇게 좀 중간에", None, "영상_진료실_의사에게_또박또박_질문하는_여성.mp4"),
    ("그래야지 이 반복을", None, "영상_창가거울_볼_만지며_안도_미소_여성.mp4"),
    ("그래서 일반적으로 저희 병원", None, PX + "영상_한약재_클로즈업.mp4"),
    ("연고 이름이랑 바른 기간", None, "영상_식탁_휴대폰_메모앱_입력하는_여성.mp4"),
    ("그리고 이런 내용들은", None, "영상_진료실_의사에게_휴대폰_메모_보여주는_여성.mp4"),
    ("모낭염이라는 이름 하나에", "약물을", AI + "영상_3D_모낭_속_세균_효모_모낭충_함께_minimax.mp4"),
    ("모낭염이라는 이름 하나에", "스테로이드를", "영상_볼에_크림_바르는_여성_거울.mp4"),
    ("연고를 바르다가 바르면은", None, "영상_연고_바르고_가라앉았다_다시_붉어지는_여성.mp4"),
]
HOOK_ANCHOR = "연고는 그대로인데 균이"

AHJ = "인터뷰_ahj님_가편.mp4"   # 드라이브 'ahj님원본_내보내기-가편.mp4' (자료 화면을 덮지 않은 가편, data/interview_sources.json)
AHJ_LABEL = "35세 대학병원 임상병리사 · 모낭염"
AHJ_FIX = {"연고처방을": "연고 처방을", "써봤던": "써 봤던", "항약이랑": "한약이랑", "약먹는": "약 먹는"}
INTERVIEWS = [
    {"at": "hook", "clips": ["iv017"]},   # 훅 뒤: 약 먹는 일주일은 좋고 일주일 안에 다시 생기는 걸 반복
    {"at": 18, "clips": [{"video": AHJ, "start": 54.62, "end": 58.45, "label": AHJ_LABEL, "fix": AHJ_FIX, "text": "동네 피부과에서는 접촉성 피부염이랑 모낭염이라고 하셨어요"},      # 동네 피부과에서는 접촉성 피부염이랑 모낭염이라고
                         {"video": AHJ, "start": 59.92, "end": 66.95, "label": AHJ_LABEL, "fix": AHJ_FIX, "text": "치료는 항생제랑 연고 처방을 받았는데 항생제는 종류를 다양하게 써 봤던 것 같아요"}]},     # 항생제는 종류를 다양하게 써 봤던 것 같아요
    {"at": 35, "clips": ["iv083"]},           # 수란트라 3개월 써도 모낭염이 안 없어져
    {"at": 48, "clips": ["iv041"]},           # 스테로이드는 즉각 반응, 2~3일이면 절반
    {"at": 63, "clips": ["iv044", "iv037"]},  # 천만 원 썼는데 결국 안 나아 / 관리 소홀하다고
    {"at": 74, "clips": ["iv040"]},           # 스테로이드로 나았다 끊으면 돌아가고, 지금은 안정감
    {"at": 81, "clips": ["iv018", "iv020"]},  # 이전엔 모낭염만 잡았는데 지금은 톤까지 / 90% 넘게 개선
    {"at": 91, "clips": ["iv086", {"video": AHJ, "start": 451.9, "end": 460.15, "label": AHJ_LABEL, "fix": AHJ_FIX,
                          "text": "항생제 먹고 안 나으신 분들은 여기 와서 한약이랑 관리 받으시면 금방 나으실 수 있다고 얘기해 주고 싶어요"}]},  # 방황하지 마시고 / 항생제 먹고 안 나으신 분들은 … 금방 나으실 수 있다
]

FIX = {
    "안 나서 온": "안 나아서 온", "안 났는지": "안 낫는지", "한 종이인": "한 종류인", "사 바르고 안 바르면": "사 바르고 안 나으면",
    "안 닿으면": "안 나으면", "나왔겠어요": "낫겠어요", "붉은 끼랑": "붉은기랑", "나온 줄": "나은 줄", "포도상부균": "포도상구균",
    "병원을 물어보시면서": "병원에 물어보시면서", "난리가 나오고": "난리가 나고", "풀어진다는": "틀어진다는", "안 남는": "안 낫는",
    "지루성피부염": "지루성 피부염", "접촉성피부염": "접촉성 피부염", "80 %": "80%", "그람 음성": "그람음성", "들어있": "들어 있",
    "남아있": "남아 있", "나와 있죠": "나와 있죠", "답답해 하시는": "답답해하시는", "바꿔보고": "바꿔 보고", "바꿔보셨을": "바꿔 보셨을",
    "해보니까": "해 보니까", "남겨보세요": "남겨 보세요", "참조해주세요": "참조해 주세요", "해주시면": "해 주시면", "바꿔가면서": "바꿔 가면서", "원인을 찾는데": "원인을 찾는 데", "있었다 라는": "있었다라는", "괜찮냐? 라는": "괜찮냐라는",
}
# 가편에 남은 앞 테이크·겹친 말 (원본 초, 소리 골짜기 기준): '타겟으로 하는 병이 모낭염이라고 이름 안에,' / '그러다가 얼마 안 가서,' /
# '이런 다양한 진단을' / '바르다가' / 잡음
CUT = [[62.0, 65.42], [73.34, 85.55], [295.4, 297.76], [456.06, 456.95], [468.1, 468.5]]
# 가편에 남은 군말 (2026-12-25 사용자 '군말 컷편집 새로'): 소리 골짜기에서 자르고, 자른 소리를 다시 인식해 앞뒤 말이 그대로인 것만.
# '그러니까' 2 (즉, 이라는 뜻으로 쓴 105초는 둠), '이렇게~' 1, '이런' 1, '좀' 7
CUT += [[3.33, 4.04],   # 헛기침 3.62~3.90 (2026-12-26 사용자 '0:15쯤'). 인식기가 '그래서'(실제 4.08~)에 붙여 적어 못 잡음. 조각 인식은 '음'
        [141.90, 142.22], [335.0, 335.24], [390.82, 391.24],   # 444.72 '이런'은 골짜기가 없어 앞 말끝이 잘려서 컷을 뺌 (2026-12-26 '말끄트머리 잘라먹는다')
          # 195초 '그러니까'는 잘라도 앞 조각이 남아 들려서 둠
        [382.85, 383.09], [397.5, 397.79], [401.19, 401.50], [404.41, 404.88], [419.06, 419.37], [424.72, 425.10], [450.50, 450.86]]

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
            if bg == prev_bg:
                bg = None
        prev_bg = bg
        img = f"{EP}card_bg/card{no}.jpg"
        if bg:
            grab_bg(bg, img)
            spec["bg"] = img
        cards[str(no)] = spec
        slide_at[str(no)] = [sent, off] if off else sent
    hook = find(sents, words, HOOK_ANCHOR, None)[0]
    part = [find(sents, words, a, None)[0] for a in ("연고를 바르면 가라앉잖아요", "근데 이렇게 연고를 바꿔가면서", "제일 빨리 가라앉는 연고",
                                                     "그럼 지금 내 뾰루지는", "정리하면요")]
    plan = {
        "title": "모낭염, 연고 발라도 자꾸 재발하는 진짜 이유 3가지", "hooks": [{"from": hook, "to": hook}],
        "keywords": [], "skip": [], "cut": CUT,
        "chapters": [{"from": 0, "label": "연고 발라도 재발하는 이유"}, {"from": part[0], "label": "섞여 있는 병"},
                     {"from": part[1], "label": "바뀌는 균"}, {"from": part[2], "label": "스테로이드"},
                     {"from": part[3], "label": "구별법"}, {"from": part[4], "label": "정리"}],
        "progress": {"labels": ["섞인 병", "바뀐 균", "스테로이드", "구별법"], "chapters": [1, 2, 3, 4]},
        "hook_text": "잘 듣던 연고가\n**왜 갑자기 안 들을까?**",
        "speed": [{"from": 0, "to": len(sents) - 1, "rate": 1.25}], "pip": True,
        "fix": FIX, "slide_at": slide_at, "slide_skip": [], "slide_hide": [44], "sub_drop": [], "interviews": INTERVIEWS,
        "slide_max": {str(len(C)): 3.6, "04": 4.6, "11": 3.0, "21": 3.4, "26": 3.0, "35": 3.8, "38": 3.5, "40": 4.0, "43": 5.0},   # 긴 카드를 줄이고 뒤에 자료 (2026-12-25 전환 평균 5초 아래)
          # 마지막 카드는 끝 인터뷰 앞에서 끝낸다 (CTA 얼굴 위로 남지 않게)
    }
    broll = []
    for anchor, key, f in BROLL:
        sent, off = find(sents, words, anchor, key)
        broll.append({"at": sent, "offset": off, "asset": f, "mode": "full", "keep": True})
    # 훅('연고는 그대로인데 균이 바뀐 거라면…') 위: 질문 문구가 지나간 뒤 균이 바뀌는 그림 (2026-12-26 '앞 13초 더 액티브하게')
    broll.append({"hook": 0, "offset": 2.3, "len": 3.0, "asset": AI + "영상_3D_모낭_속_세균_사라지고_효모로_바뀜_minimax.mp4", "mode": "full"})
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/{NAME}.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    print(len(cards), "cards,", len(broll), "broll, hook", hook, "parts", part)
    for k, v in slide_at.items():
        print(k, v, cards[k].get("kind", "paper"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
