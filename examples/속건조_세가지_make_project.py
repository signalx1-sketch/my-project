"""속건조: 수분크림 바르기 전에 끊어야 할 세 가지 (얼굴 없는 TTS 편, 2026-12-21) 프로젝트.

원장님 클론 목소리 낭독(scripts/tts_episode.py 방식, 문단마다 여러 번 만들어 높이가 맞는 것)에 카드·한국인 모델 자료·환자 인터뷰를 얹는다.
레퍼런스 ECOczI5AWn8(내레이션 다큐: 장 구조, 인용마다 출처 표기, 3~5초 컷)를 따라 인용 문장마다 논문 카드를 띄운다.
외국 스톡은 쓰지 않는다 (2026-12-21 사용자: 한국인 모델 자료로, 인터뷰는 충분히).

사용법: python examples/속건조_세가지_make_project.py 슬라이드.pptx [자료 폴더(~/lib)]
→ 슬라이드.pptx + examples/속건조_세가지.{cards,plan,broll}.json, 카드 배경 deliverables/속건조_세가지/card_bg/cardN.jpg(자료 영상에서 한 장)
문장 번호와 '몇 초 뒤'는 낭독 음성 인식(sentences.txt, words.json) 기준. 인용 연구는 deliverables/속건조_세가지/논문출처.md.
"""
import json
import os
import subprocess
import sys

EP = "deliverables/속건조_세가지/"
AI = "자료-ai클립/"
RED = "#e5484d"

# 카드: (문장 번호, 몇 초 뒤, 카드 설정, 배경 자료 영상 또는 None)
C = [
    (0, 2.7, {"kind": "punch", "lines": [["문제는"], ["수분 부족이", "아닙니다"]], "box": "아닙니다"}, "영상_볼에_크림_바르는_여성_거울_2.mp4"),
    (2, 0.0, {"kind": "icontext", "icon": "wallet", "text": ["크림값과 몇 달을 쓰고도 그대로", "**게을러서가 아닙니다**"]}, "영상_화장대_화장품_고르는_여성.mp4"),
    (4, 0.0, {"kind": "compare2", "left": {"title": "넣기", "sub": "크림이 한다", "bar": 0.9},
              "right": {"title": "남기기", "sub": "피부가 한다", "bar": 0.3, "color": RED}, "mid": "≠",
              "caption": "얼마나 넣느냐와 얼마나 남느냐는 **다른 문제**"}, None),
    (6, 0.0, {"kind": "icontext", "big": "3", "text": ["수분크림 바르기 전에", "**끊어야 할 세 가지**"]}, "영상_욕실_샴푸_세안제_크림_나란히_세우는_여성.mp4"),
    (7, 0.0, {"kind": "iconlist", "rows": [["shower-head", "세정력 센 **세안**"], ["eraser", "과한 **각질 제거**"], ["hand", "문지르는 **마찰**"]]}, None),
    (8, 0.0, {"paper": ["Rawlings AV, Harding CR · Dermatologic Therapy 2004 · 리뷰", "Moisturization and skin barrier function"],
              "ko": ["속건조는 물이 없는 상태라기보다", "각질층의 **수분 유지력이 무너진 상태**"]}, None),
    (13, 0.0, {"paper": ["Verdier-Sévrain S, Bonté F · J Cosmet Dermatol 2007 · 리뷰", "Skin hydration: a review on its molecular mechanisms"],
               "ko": ["각질층이 물을 붙잡는 장치 두 가지", "**천연보습인자 · 세포 사이 지질**"]}, None),
    (14, 0.0, {"kind": "iconlist", "rows": [["droplets", "물을 끌어안는 **천연보습인자**"], ["brick-wall", "세포 사이를 채우는 **지질**"]],
               "foot": "물을 붙잡아 두는 두 장치"}, None),
    (17, 3.2, {"kind": "icontext", "icon": "trending-up", "text": ["빠져나가는 수분 **경표피수분손실 ↑**", "**각질층 수분 ↓**"]}, None),
    (19, 0.0, {"kind": "warning", "tag": "한계", "text": ["연구 대부분은 **팔·다리 피부**", "얼굴에 그대로 맞는다고 단정하긴 어려워요"]}, None),
    (21, 0.7, {"paper": ["Kim S et al. · J Dermatolog Treat 2022 · 건조 피부 52명 · 2주",
                         "A consistent skin care regimen leads to objective and subjective improvements in dry human skin"],
               "ko": ["순한 세정제 + 보습제를 같이 쓴 쪽이", "세정제만 쓴 쪽보다 **건조가 나아졌다**"]}, None),
    (23, 0.0, {"kind": "icontext", "icon": "building-2", "text": ["다만 이 연구는", "**기업이 후원**했다는 점"]}, None),
    (25, 0.0, {"paper": ["Muhammad P et al. · Arch Dermatol Res 2024 · 노인 36명",
                         "Effectiveness of topical hyaluronic acid of different molecular weights in xerosis cutis treatment in elderly"],
               "ko": ["저분자 히알루론산 · 4주", "**수분 수치는 올랐는데**"]}, None),
    (25, 5.6, {"kind": "compare2", "left": {"title": "수분 수치", "sub": "올랐다", "bar": 0.9},
               "right": {"title": "수분 손실·증상", "sub": "차이 없음", "bar": 0.5, "color": "#9aa0a6"}, "mid": "but"}, None),
    (26, 0.0, {"kind": "punch", "lines": [["수치가 오르는 것과"], ["속건조가 낫는 건", "다른 얘기"]], "box": "다른 얘기"}, None),
    (27, 3.0, {"kind": "icontext", "icon": "trending-down", "text": ["남기는 쪽을 매일 깎고 있으면", "**아무리 넣어도 오후엔 비어 있다**"]}, "영상_손거울_보며_볼_만지는_홍조_여성.mp4"),
    # 첫 번째: 세안
    (28, 0.0, {"kind": "part", "num": 1, "total": 3, "title": "세정력 센 세안", "sub": "뽀드득한 개운함, 잘 씻긴 걸까"}, None),
    (32, 0.0, {"kind": "icontext", "icon": "waves", "text": ["뽀드득한 개운함은", "**지질까지 씻겨 나간 신호**"]}, "영상_세면대_세안_홍조_여성_수건.mp4"),
    (33, 0.0, {"paper": ["Hoffman L et al. · Dermatologic Therapy 2008 · 겨울 건조 피부",
                         "Benefits of an emollient body wash for patients with chronic winter dry skin"],
               "ko": ["보습 성분 바디워시: **건조 증상이 줄었다**", "일반 비누바: **오히려 나빠졌다**"]}, None),
    (33, 6.2, {"kind": "compare2", "left": {"title": "보습 바디워시", "sub": "건조 증상 ↓", "bar": 0.35},
               "right": {"title": "일반 비누바", "sub": "오히려 악화", "bar": 0.9, "color": RED}, "mid": "vs"}, None),
    (34, 0.0, {"paper": ["Voegeli D · J Wound Ostomy Continence Nurs 2008 · 15명",
                         "The effect of washing and drying practices on skin barrier function"],
               "ko": ["비누로 씻자", "**수분 손실 ↑ · 산성도 깨짐 · 붉은기**"]}, None),
    (35, 0.0, {"paper": ["Symanzik C et al. · Contact Dermatitis 2022",
                         "Effects of skin washing frequency on the epidermal barrier function and inflammatory processes of the epidermis"],
               "ko": ["순한 세정제로 5~11번 씻어도", "**영향은 경미했다**"]}, None),
    (36, 4.4, {"kind": "punch", "lines": [["얼마나 자주보다"], ["뭘로", "씻느냐"]], "box": "씻느냐"}, "영상_드럭스토어_화장품_클렌저_고르는_여성.mp4"),
    (38, 0.0, {"kind": "iconlist", "rows": [["ban", "비누바"], ["ban", "알칼리성 세안 비누"], ["ban", "거품 풍성하고 뽀드득한 클렌징폼"]],
               "foot": "**줄일 대상**"}, None),
    (39, 0.0, {"kind": "checklist", "items": ["씻고 나서도 편안한 세정제", "물은 미지근하게", "세안은 짧게"], "caption": "이렇게 바꾸세요"}, None),
    (41, 0.0, {"kind": "icontext", "icon": "scan-face", "text": ["세안 후 아무것도 안 발랐는데", "**금방 당기면 세안부터 점검**"]}, "영상_세안후_볼코_붉어져_눈감는_여성.mp4"),
    # 두 번째: 각질 제거
    (43, 0.0, {"kind": "part", "num": 2, "total": 3, "title": "과한 각질 제거", "sub": "하얗게 일어난 각질, 벗겨야 할까"}, None),
    (46, 0.0, {"kind": "iconlist", "rows": [["eraser", "스크럽 · 필링 패드"], ["flask-conical", "고농도 산 성분 제품"], ["pill-bottle", "레티노이드 계열"]],
               "foot": "벗겨 내는 제품들"}, None),
    (48, 3.4, {"kind": "icontext", "big": "3~4", "text": ["각질 제거 제품을", "**서너 개씩 돌려 쓰는 분들**"]}, AI + "영상_밝은창가_화장품병_상자에_정리하는_걱정스러운_여성_minimax.mp4"),
    (49, 0.0, {"kind": "icontext", "icon": "badge-alert", "text": ["각질은 벗겨 낼 대상이 아니라", "**수분 유지력이 떨어졌다는 신호**"]}, "영상_코_피부_각질_만지는_여성_클로즈업.mp4"),
    (51, 0.0, {"kind": "punch", "lines": [["신호를 벗겨도"], ["원인은", "그대로"]], "box": "그대로"}, None),
    (52, 0.0, {"kind": "warning", "tag": "근거", "text": ["이쪽 근거는 첫 번째보다", "**약하고 엇갈립니다**"]}, None),
    (53, 1.2, {"paper": ["Effendy I et al. · Acta Derm Venereol 1995 · 6명",
                         "Functional changes in human stratum corneum induced by topical glycolic acid: comparison with all-trans retinoic acid"],
               "ko": ["12% 글리콜산 · 2주", "**수분 손실 ↑ · 각질층 수분 ↓ · 붉어짐**"]}, None),
    (54, 0.0, {"paper": ["Berardesca E et al. · Br J Dermatol 1997 · 11명", "Alpha hydroxyacids modulate stratum corneum barrier function"],
               "ko": ["8% 산 · 4주", "**수분 손실에 차이가 없었다**"]}, None),
    (55, 0.0, {"kind": "iconlist", "rows": [["beaker", "농도"], ["repeat", "횟수"], ["shield", "피부가 이미 얼마나 약해져 있나"]],
               "foot": "여기에 달린 문제"}, None),
    (58, 0.0, {"kind": "cycle", "items": [["sparkles", "쓴 날은 매끈"], ["wind", "며칠 뒤 푸석"], ["repeat", "또 쓴다"], ["trending-down", "유지력 ↓"]],
               "center": ["쓸수록", "**더 자주**"], "hot": 3}, None),
    (59, 0.0, {"kind": "iconlist", "rows": [["ban", "문질러 벗기는 스크럽은 **끊기**"], ["trending-down", "산 성분 제품은 **횟수부터 줄이기**"]],
               "foot": "당김이 가라앉는지 보세요"}, None),
    (61, 0.0, {"kind": "warning", "tag": "주의", "text": ["처방받은 **레티노이드**는 마음대로 끊지 말고", "**처방한 선생님과 상의**"]}, None),
    # 세 번째: 마찰
    (62, 0.0, {"kind": "part", "num": 3, "total": 3, "title": "문지르는 마찰", "sub": "제품이 아니라 손"}, None),
    (65, 0.0, {"paper": ["Fei C et al. · Skin Res Technol 2021 · 40명", "Effect of scratching and friction on human skin in vivo"],
               "ko": ["팔에 사포로 문지르기 vs 메스로 긁기", "각각 **80번씩** 비교"]}, None),
    (65, 5.8, {"kind": "compare2", "left": {"title": "문지르기", "sub": "수분 손실 더 크게 ↑", "bar": 0.9, "color": RED},
               "right": {"title": "긁기", "sub": "수분 손실 ↑", "bar": 0.5}, "mid": ">"}, None),
    (66, 0.0, {"kind": "warning", "tag": "한계", "text": ["일부러 손상을 준 실험", "**일상 세안이 이 정도라는 뜻은 아닙니다**"]}, None),
    (67, 0.0, {"kind": "punch", "lines": [["근거는 약한 편"], ["방향만", "잡으세요"]], "box": "잡으세요"}, None),
    (69, 0.0, {"kind": "iconlist", "rows": [["shower-head", "세수"], ["waves", "수건질"], ["eraser", "화장 지울 때"], ["hand", "당긴다고 문지를 때"]],
               "foot": "같은 자리를 **하루에 여러 번**"}, None),
    (70, 0.0, {"kind": "icontext", "icon": "shield-alert", "text": ["속건조로 약해진 피부에는", "**작은 마찰도 부담**"]}, "영상_거울_보며_홍조_볼_만지는_여성.mp4"),
    # 순서
    (73, 0.0, {"kind": "icontext", "icon": "circle-help", "text": ["세 가지를 한꺼번에 끊으면", "**뭐가 효과였는지 알 수 없어요**"]}, "영상_욕실_샴푸_세안제_크림_나란히_세우는_여성.mp4"),
    (74, 0.0, {"kind": "timeline", "nodes": [["세안제 바꾸기", "먼저"], ["각질 제거 쉬기", "1주 뒤"], ["마찰 습관 고치기", "그다음"]], "accent": 0}, None),
    (76, 0.9, {"kind": "icontext", "icon": "award", "text": ["세안이 먼저인 이유", "**근거가 가장 단단하다**"]}, None),
    (77, 0.0, {"kind": "icontext", "icon": "user-check", "text": ["각질 제거 · 마찰은", "**해당되는 분만**"]}, "영상_붉은볼에_스크럽_문지르는_여성.mp4"),
    (79, 0.0, {"kind": "punch", "lines": [["끊을 건 크림이 아니라"], ["깎는", "습관"]], "box": "습관"}, "영상_크림_통_들고_볼에_바르는_여성.mp4"),
    (81, 3.2, {"kind": "icontext", "icon": "list-checks", "text": ["한 번에 **하나씩만** 남기기", "뭘 바꿨을 때 달라졌는지 알 수 있게"]}, None),
    # 지켜보기 · 정리
    (84, 0.8, {"kind": "checklist", "items": ["당김이 오후까지 가는 시간이 줄었나", "하얗게 일어나는 게 덜한가"], "caption": "한두 주 지켜볼 것"}, None),
    (85, 0.0, {"kind": "iconlist", "rows": [["circle-check", "변화가 있다 → **방향이 맞는 것**"], ["scan-search", "아무 변화 없다 → **다른 원인의 신호**"]]}, None),
    (86, 0.0, {"paper": ["Fluhr JW et al. · J Eur Acad Dermatol Venereol 2024 · 리뷰",
                         "Epidermal barrier function in dry, flaky and sensitive skin: A narrative review"],
               "ko": ["속건조는 물이 모자란 문제이면서", "**물을 붙잡는 힘이 깎인 문제**"]}, None),
    (87, 0.0, {"kind": "merge", "chips": ["세정력 센 세안", "과한 각질 제거", "문지르는 마찰"], "result": "물을 붙잡는 힘을 깎는다"}, None),
    (88, 0.0, {"kind": "punch", "lines": [["넣는 건 크림"], ["남기는 건", "피부"]], "box": "피부"}, "영상_욕실_거울_앞_크림_바르는_여성_미소.mp4"),
    (89, 0.0, {"kind": "timer", "big": "3분", "text": ["오늘 저녁 세안 후", "**바르지 않고 지켜보기**"]}, None),
    (91, 4.6, {"kind": "warning", "tag": "경고", "text": ["끊어도 당기고 따갑고 붉다면", "**장벽이 무너지는 신호**일 수 있어요"]}, None),
    (92, 0.0, {"kind": "icontext", "icon": "clapperboard", "text": ["다음 영상", "**피부장벽 경고 3가지**"]}, "영상_욕실_거울_홍조_얼굴_만지는_여성.mp4"),
    (94, 3.0, {"kind": "punch", "lines": [["넣기 전에"], ["깎는 것부터", "끊어 보세요"]], "box": "끊어 보세요"}, "영상_깨끗한피부_창가_머그컵_미소_여성.mp4"),
]

# 자료 영상: (문장, 몇 초 뒤, 파일[, 길이]). 모두 한국인 모델(기존 라이브러리 + MiniMax 생성)
BROLL = [
    (0, 0.0, "영상_볼에_크림_바르는_여성_거울.mp4", 2.7),  # 수분크림을 아무리 발라도 (위에 질문 문구)
    (1, 0.0, "영상_얼굴_감싸는_여성_세안_후.mp4", 3.0),  # 세수하고 3분만 지나면 얼굴이 당기고
    (1, 3.0, AI + "영상_창가_손거울_화장_들뜬_볼_눌러보는_여성_minimax.mp4", 3.6),  # 오후엔 화장이 들뜨고
    (3, 0.0, AI + "영상_밝은화장대_스포이드_수분앰플_볼에_바르는_여성_minimax.mp4"),  # 넣는 법은 다들 알려 줘도
    (11, 0.0, "영상_욕실_거울_앞_볼_눌러보며_혼란스러운_여성.mp4", 3.5),  # 오늘 아침 세수하고 얼굴이 당겼는지
    (11, 3.5, "영상_손거울_보며_볼_만지는_홍조_여성.mp4", 3.4),  # 그 답이 첫 번째 이야기에서
    (16, 0.0, AI + "영상_3D_피부장벽_벽돌_지질시멘트_빠져_틈생김_minimax.mp4"),  # 지질이 증발을 막아 준다 (과학 설명)
    (17, 0.0, "영상_피부_장벽_수분_보습_vs_건조_도식.mp4", 3.2),  # 이 둘이 줄거나 흐트러지면
    (18, 0.0, "영상_겨울거리_쇼윈도_코옆_각질_만지는_여성.mp4"),  # 당기고 푸석해지고 하얗게 일어납니다
    (20, 0.0, "영상_볼에_크림_바르는_홍조_여성.mp4", 2.5),  # 크림이 소용없다는 말이냐고요
    (27, 0.0, "영상_세면대_앰플세럼크림_겹겹이_바르다_따끔.mp4", 3.0),  # 넣는 건 크림이 하고
    (30, 0.0, "영상_거품_세안_헤어밴드_여성.mp4"),  # 개운하다, 깨끗하게 씻겼다
    (32, 4.0, "영상_세정제_계면활성제_피부_지질_씻겨나감_도식.mp4"),  # 지질까지 같이 씻겨 나간 (과학 설명)
    (33, 6.2, AI + "영상_밝은욕실_고체비누_거품내어_볼_문지르는_여성_minimax.mp4", 3.5),  # 일반 비누바를 쓴 쪽은 오히려 나빠졌다 (v1: 비교 카드 20번은 숨김)
    (38, 3.1, "영상_세면대_클렌저_덜어_세안_홍조_여성.mp4"),  # 거품이 풍성하고 뽀드득한 클렌징폼
    (42, 0.0, "영상_미지근한물_문지르지않고_세안하는_여성.mp4"),  # 매일 하는 세안이
    (45, 0.0, "영상_코_피부_각질_만지는_여성_클로즈업.mp4"),  # 각질이 하얗게 일어나잖아요
    (48, 0.0, "영상_화장대_라벨없는_화장품_뒤집어보는_여성.mp4", 3.4),  # 저희 병원에 오시는 분들 화장대를 보면
    (56, 0.0, AI + "영상_밝은화장대_필링패드로_볼_닦는_여성_minimax.mp4"),  # 쓰면 그날은 매끈, 며칠 뒤 또
    (63, 0.0, AI + "영상_밝은욕실_수건으로_세게_문질러_붉어진_볼_여성_minimax.mp4", 3.1),  # 비비는 손, 수건으로 박박
    (63, 3.1, "영상_화장솜_토너_볼_닦는_홍조_여성.mp4"),  # 화장솜으로 닦아 내기 ~ 매일 쌓이잖아요
    (68, 0.6, "영상_욕실_거울_홍조_얼굴_만지는_여성.mp4"),  # 얼굴은 하루에 몇 번씩 손이 가요
    (71, 0.0, "영상_거품_세안_홍조_여성_미소.mp4", 2.7),  # 거품을 올려서 굴리듯이
    (71, 2.7, AI + "영상_밝은욕실_수건으로_톡톡_눌러_닦는_여성_minimax.mp4"),  # 수건은 톡톡 눌러서 ~ 화장솜 습관도
    (75, 0.0, "영상_욕실_손에_크림_덜어_미소짓는_여성.mp4", 3.2),  # 수분크림은 하나만 세안 직후에
    (81, 0.0, AI + "영상_밝은화장대_앰플병_들고_걱정_슬립원피스_grok.mp4", 3.2),  # 앰플이나 팩을 겹겹이
    (83, 0.0, "영상_벽달력_날짜에_동그라미_치는_여성.mp4", 3.0),  # 한두 주쯤 지켜보세요
    (91, 0.0, AI + "영상_세안후_볼_화끈거려_손바닥_대는_여성_minimax.mp4", 4.6),  # 당기고 따갑고 붉은기까지
    (94, 0.0, "영상_창가거울_볼_만지며_안도_미소_여성.mp4", 3.0),  # 크림이 모자라서가 아니었습니다
]

# 환자 인터뷰 (대본의 #IV1~4 자리): 세안 → 각질 제거 → 마찰 → 결과
INTERVIEWS = [
    {"at": 35, "clips": [{"video": "yt_ck0LZwH-FW8.mp4", "start": 60.7, "end": 72.8, "keep_h": 890,
                          "label": "28세 · 홍조·주사피부염 10년"}]},  # 세안을 열심히 했더니 빨개지기 시작, 폼클렌징 하루 3~4번
    {"at": 49, "clips": ["iv136", "iv170"]},  # 박피·필링을 일주일에 한 번씩 → 필링으로 예민해져 빨개지고 열이
    {"at": 65, "clips": [{"video": "yt_rwNtMRZnhJo.mp4", "start": 364.6, "end": 367.9, "keep_h": 880,
                          "label": "23세 대학생 · 필링 뒤 습진·홍조", "fix": {"드는": "대는"}}]},  # 얼굴에 손 안 대는 게 제일 좋은 것 같아요
    # 외국 전문가 인용 (미국피부과학회 공식 유튜브, vidIQ trim_media로 받은 가로 원본). band: 원본에 구워진 영어 자막을 띠로 덮는다
    {"at": 56, "clips": [{"id": "ex_dunn", "video": "expert_5Yw_m-fXAkw.mp4", "start": 8.6, "end": 28.62, "mode": "video", "band": 832,
                          "tag": "미국피부과학회 AAD", "label": "찰리 던 · 피부과 전문의",
                          "source": "American Academy of Dermatology (2026.02.06)",
                          "subs": [[0.2, 2.6, "각질 제거를 얼마나 자주 할지는"], [2.6, 4.7, "피부 타입과 방법에 따라 다릅니다"],
                                   [4.7, 8.5, "내 피부에 맞는 주기를 찾는 게 중요합니다"], [8.8, 11.5, "보통 각질 제거가 강할수록"],
                                   [11.5, 13.9, "더 드물게 해야 합니다"], [14.1, 16.8, "지나치게 하지 않도록 조심하세요"],
                                   [16.8, 20.0, "피부가 붉어지고 자극받을 수 있습니다"]]}]},
    {"at": 73, "clips": [{"id": "ex_agarwal", "video": "expert_biIzSPOEQgQ.mp4", "start": 30.45, "end": 42.75, "mode": "video", "band": 832,
                          "tag": "미국피부과학회 AAD", "label": "프리타 아가왈 · 피부과 전문의",
                          "source": "American Academy of Dermatology (2026.01.02)",
                          "subs": [[0.2, 3.6, "씻고 난 뒤에는 가볍게 두드려 말리세요"], [3.7, 8.3, "물기를 말리고 몇 분 안에 보습제를 바르세요"],
                                   [8.7, 12.3, "보습제는 피부에 이미 있는 수분을 가둡니다"]]}]},
    {"at": 83, "clips": ["iv148", "iv196"]},  # 이것만 써도 될까 했는데 건조하지 않아 → 자윤수액만 써도 잘 유지돼요
]

FIX = {
    "크리미하고": "크림이 하고", "세정제의 보습제를": "세정제에 보습제를", "순환 세정제": "순한 세정제", "영양이 경미": "영향이 경미",
    "벗겨 나이게": "벗겨 내게", "고농도산": "고농도 산", "사주 동안": "4주 동안", "산성분": "산 성분", "경표 피수분 손실": "경표피수분손실",
    "세정력, 센 세안": "세정력 센 세안", "표면에 산성도": "표면의 산성도", "수분 손실의 차이": "수분 손실에 차이", "씻느냐 보다": "씻느냐보다",
    "브러쉬": "브러시", "닦아내기": "닦아 내기", "떼어내세요": "떼어 내세요", "고쳐보세요": "고쳐 보세요", "줄여보세요": "줄여 보세요",
    "비어있겠죠": "비어 있겠죠", "벗겨낼": "벗겨 낼", "벗겨낸": "벗겨 낸", "클렌징 폼": "클렌징폼", "12 %": "12%", "8 %": "8%",
    "3가지": "세 가지", "3개를": "세 개를", "끊어보세요": "끊어 보세요", "짚어볼": "짚어 볼", "피부장벽 경고 신호 세 가지 영상": "'피부장벽 경고 신호 세 가지' 영상",
    "그 다음": "그다음", "막아줍니다": "막아 줍니다", "알려줘도": "알려 줘도", "알려주지": "알려 주지",
    "올랐는데": "올랐는데",  # 카드의 '안 발랐는데'로 잘못 바꾸는 자동 교정 막기
}


def card_bg(lib, video, out):
    """자료 영상에서 한 장 뽑아 카드 배경으로 (없을 때만)."""
    src = os.path.join(lib, video)
    if os.path.exists(out) or not os.path.exists(src):
        return os.path.exists(out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", "2.5", "-i", src, "-frames:v", "1", "-q:v", "3", out], check=False)
    return os.path.exists(out)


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
                [" ".join(l) for l in spec.get("lines", [])] or spec.get("chips") or [n[0] for n in spec.get("nodes", [])] or \
                [r[1] for r in spec.get("items", [])] or [spec.get("title") or spec.get("left", {}).get("title", "")]
            for i, t in enumerate(words):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                r = p.add_run(); r.text = str(t).replace("**", ""); r.font.size = Pt(40)
    prs.save(path)


def main(pptx, lib):
    make_pptx(pptx)
    cards, slide_at = {}, {}
    for no, (sent, off, spec, bg) in enumerate(C, 1):
        spec = {k: v for k, v in spec.items() if k != "paper"}
        if bg and card_bg(lib, bg, f"{EP}card_bg/card{no}.jpg"):
            spec["bg"] = f"{EP}card_bg/card{no}.jpg"
        cards[str(no)] = spec
        slide_at[str(no)] = [sent, off] if off else sent
    plan = {
        "title": "속건조, 끊어야 할 세 가지", "hooks": [], "keywords": [], "skip": [], "cut": [],
        "chapters": [{"from": 0, "label": "속건조가 그대로인 이유"}, {"from": 28, "label": "세정력 센 세안"},
                     {"from": 43, "label": "과한 각질 제거"}, {"from": 62, "label": "문지르는 마찰"}, {"from": 73, "label": "끊는 순서"},
                     {"from": 86, "label": "정리"}],
        "progress": {"labels": ["세안", "각질 제거", "마찰"], "chapters": [1, 2, 3]},
        "hook_text": "수분크림 발라도\n**왜 속건조는 그대로?**",
        "fix": FIX, "slide_at": slide_at, "slide_skip": [], "slide_hide": [20],
        "interviews": INTERVIEWS,
    }
    broll = []
    for b in BROLL:
        if not os.path.exists(os.path.join(lib, b[2])):
            print("  자료 없음:", b[2])
        it = {"at": b[0], "offset": b[1], "asset": b[2], "mode": "full", "keep": True}
        if len(b) > 3:
            it["len"] = b[3]
        broll.append(it)
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/속건조_세가지.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    print(len(cards), "cards,", len(broll), "broll,", sum(1 for c in cards.values() if c.get("bg")), "카드 배경")


if __name__ == "__main__":
    main(sys.argv[1], os.path.expanduser(sys.argv[2] if len(sys.argv) > 2 else "~/lib"))
