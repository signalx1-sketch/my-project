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

IMG = "deliverables/내원안내_통합/img/"
# 환자 사례 사진은 레포에 올리지 않는다. 원본 캡처 두 장은 드라이브 비공개 폴더 '작업백업_내원안내통합'에 있다 (2026-12-09).
# 크롭: case1(2010년 5월→9월) = 사례_2010_5월_9월.jpg, case2(2017년 2월→2018년 1월 아토피) = 사례_아토피_2017_2018.jpg
CASE = os.environ.get("NAEWON_CASE", "/tmp/claude-0/s/803802698624/scratchpad/nw/case/")


def full(src, bg=5):
    return {"kind": "image", "full": True, "src": src, "bg": f"{BG}bg{bg}.jpg", "bg_blur": 9, "bg_bright": 0.6}


# (카드를 띄울 낱말, 카드 설정, 배경 그림 번호 또는 None). v4 (2026-12-08 사용자): 원본 슬라이드 화면(원장님 작은 화면)은 최소로,
# 슬라이드 내용을 문장마다 카드로. 사례 사진은 원본 사진만 크게 잘라 쓴다.
C = [
    # 안내
    ("특히 환자분들이", {"kind": "icons", "items": [["치료율", "target"], ["치료 기간", "hourglass"], ["비용", "wallet"]],
                     "caption": "진료 때 묻기 어려웠던 것들"}, None),
    ("제가 미리 설명드리려고", {"kind": "icontext", "icon": "message-circle-question", "text": ["진료 때 묻기 어려운 것", "**영상으로 먼저 설명드려요**"]}, 5),
    ("이 영상 보시고 오시면", {"kind": "icontext", "icon": "clipboard-check",
                          "text": ["이 영상 하나로", "**진료 전 궁금증 해결**"]}, 8),
    ("안녕하세요", {"kind": "icontext", "icon": "clipboard-list", "text": ["스킨룩스 진료 전", "**이것만 보고 오세요**"]}, 8),
    # 원장 소개
    ("원장 소개를", {"kind": "image", "src": IMG + "naver.png", "title": "원장 소개"}, None),
    ("경희대 한의대를", {"kind": "image", "src": IMG + "bio.png", "title": "선우유정 대표원장"}, None),
    ("스킨룩스 한의원은 2008년", {"kind": "icontext", "big": "16년", "text": ["2008년부터", "**스킨룩스 한의원**"]}, 2),
    ("제가 환자를 보면서", {"kind": "icontext", "icon": "flask-conical",
                        "text": ["진료 노하우를 담은", "**더마허브** (2015~)"]}, None),
    ("요거를 이제 화장품화", {"kind": "icontext", "big": "2015", "text": ["더마허브", "**화장품으로 생산**"]}, 7),
    ("tv 아마 이 채널", {"kind": "icons", "items": [["더마허브TV · 피부 정보", "smartphone"], ["코메닥TV · 환자 후기", "users"]],
                    "caption": "유튜브 채널 두 곳"}, None),
    ("치료 후기 인터뷰를 업로드", {"kind": "icontext", "icon": "users", "text": ["환자 치료 후기", "**코메닥TV**"]}, None),
    ("환자 후기 인터뷰 영상들", {"kind": "icontext", "icon": "users-round",
                           "text": ["환자 후기 인터뷰도", "**같이 보고 오세요**"]}, 6),
    # 적응증
    ("우선 저희 병원 치료 적응증", {"kind": "checklist", "items": [
        "다른 피부과·대학병원·한의원에서 효과 없던 분", "스테로이드·Elidel·이소티논을 끊고 싶은 분",
        "'평생 안고 살라'는 진단을 받은 분", "30대 이후에도 낫지 않는 아토피"], "caption": "이런 분이 오시면 좋습니다"}, None),
    ("저희 환자 인터뷰 영상 보면", {"kind": "icons", "items": [["한의원", "leaf"], ["피부과", "stethoscope"], ["대학병원", "hospital"]],
                               "caption": "여러 곳을 거쳐 오십니다"}, None),
    ("피부과는 워낙 많고", {"kind": "icontext", "icon": "hospital", "text": ["아산·한림대·성모병원", "**대학병원도 거쳐 오십니다**"]}, None),
    ("그리고 스테로이드, 엘리델", {"kind": "tags", "title": "겨우 버티게 해 주는 약", "cards": [
        {"head": "스테로이드", "text": "연고·주사", "icon": "syringe"}, {"head": "Elidel·Protopic", "text": "연고", "icon": "pill-bottle"},
        {"head": "사이폴·이소티논", "text": "먹는 약", "icon": "pill"}]}, None),
    ("이제 약을 좀 끊고 싶다", {"kind": "icontext", "icon": "pill", "text": ["평생 먹을 순 없으니", "**이제 끊고 싶다**"]}, 4),
    ("당신은 요거대로", {"kind": "bubble", "tone": "bad", "text": ["완치는 없으니", "평생 이대로 지내세요"],
                     "note": "이런 진단을 받으셨다면"}, None),
    ("라고 포기하신 분", {"kind": "punch", "lines": [["이런 분들은"], ["치료가", "잘 됩니다"]], "box": "잘 됩니다"}, None),
    ("10대 학생들은 바쁘잖아요", {"kind": "compare2", "title": "아토피", "mid": "vs",
                       "left": {"title": "10대 이전", "sub": "피부과부터", "bar": 0.35, "color": GRAY},
                       "right": {"title": "10대 이후 안 낫는 분", "sub": "오시면 좋습니다", "bar": 0.8, "color": GREEN}}, None),
    # 부적응증
    ("저희 병원 치료 부적응증", {"kind": "iconlist", "rows": [
        ["hospital", "대학병원 신약을 더 써 보고 싶다"], ["calendar", "생긴 지 한두 달 된 초기"],
        ["sparkles", "화장품·일상 관리로 나을 것 같다"]], "foot": "이런 분은 안 오셔도 됩니다"}, None),
    ("혹은 대학병원에서 신약", {"kind": "tags", "title": "대학병원 신약", "cards": [
        {"head": "사이폴", "text": "면역억제제", "icon": "pill"}, {"head": "Dupixent", "text": "주사제", "icon": "syringe"},
        {"head": "Rinvoq", "text": "먹는 약", "icon": "tablets"}]}, None),
    ("그냥 저희 치료하지 말고", {"kind": "bubble", "tone": "good", "text": ["대학병원 먼저", "가 보세요"],
                           "note": "안 나으면 그때 오셔도 됩니다"}, None),
    ("그런 분들은 집 앞에서", {"kind": "icontext", "icon": "wallet", "text": ["초기라면", "**집 앞 피부과로 충분**"]}, 3),
    ("일상관리나 화장품으로", {"kind": "icontext", "icon": "smartphone",
                          "text": ["일상 관리로 나을 정도면", "**유튜브만 보셔도 됩니다**"]}, None),
    # 효과 있는 이유
    ("사실 일상 관리로 완치가", {"kind": "icontext", "icon": "sparkles", "text": ["일상 관리로 낫는 건", "**아주 가벼운 초기**"]}, None),
    ("치료가 효과가 있는 이유", {"kind": "prompt", "title": "자주 받는 질문", "label": "환자분",
                           "text": "다른 데선 안 됐는데 여기선 어떻게 낫나요?"}, None),
    ("일단 열대사", {"kind": "punch", "lines": [["열 내리는 치료"], ["하지", "않습니다"]], "box": "않습니다"}, None),
    ("잘 안 낫는 경우가 많은데", {"kind": "icontext", "icon": "thermometer", "text": ["열 내리는 치료로는", "**잘 안 낫는 경우가 많습니다**"]}, None),
    ("일단 현상적으로는", {"kind": "icontext", "icon": "activity", "text": ["얼굴이 빨갛다면", "먼저 **혈관을 줄여야**"]}, 4),
    ("그래서 특히 주사 피부염의 경우", {"kind": "icontext", "icon": "flame", "text": ["주사·안면홍조엔", "피부과도 **혈관 레이저**"]}, None),
    ("하지만 혈관 레이저만", {"kind": "warning", "tag": "레이저만 하면",
                          "text": ["열에너지로 **화상**", "경과가 좋지 않습니다"]}, None),
    ("그럼 한약을 어떻게", {"kind": "prompt", "title": "그다음 질문", "label": "환자분", "text": "그럼 한약으로 어떻게요?"}, None),
    ("완전 무자극을 합니다", {"kind": "icontext", "icon": "shield-check",
                         "text": ["치료할 때 화장품 없이", "**완전 무자극**"]}, 2),
    ("그런 데들이 이제 화장품을", {"kind": "compare2", "title": "자극", "mid": "vs",
                              "left": {"title": "관리실", "sub": "화장품 사용", "bar": 0.75, "color": RED},
                              "right": {"title": "스킨룩스", "sub": "화장품 없이", "bar": 0.08, "color": GREEN}}, None),
    ("그리고 이 완전 무자극 때문에", {"kind": "bubble", "tone": "bad", "text": ["화장품은", "웬만하면 쓰지 마세요"],
                                "note": "완전 무자극을 위해서"}, None),
    ("혈관 억제 효과가 있는 천연물", {"kind": "icons", "items": [["혈관 억제", "activity"], ["피부층 재생", "layers"],
                                                    ["미백", "sun"], ["면역 조절", "shield"]],
                                  "caption": "치료에 쓰는 천연물의 네 가지 효과"}, None),
    ("허벌 컴포지션이", full(IMG + "paper_vasoconstrict.jpg", 4), None),
    ("거쳐가지고 이런 물질들이", full(IMG + "paper_shikonin.jpg", 4), None),
    ("피부층을 두껍게", {"kind": "icontext", "icon": "layers", "text": ["자극에 덜 빨개지게", "**피부층을 두껍게**"]}, 7),
    ("자극도 덜해지고", {"kind": "iconlist", "rows": [["flame", "금방 빨개지지 않고"], ["shield", "자극도 덜하고"],
                                                    ["sprout", "주름도 덜, 재생은 빠르게"]], "foot": "피부층이 두꺼워지면"}, None),
    ("허벌 포뮬라가", full(IMG + "paper_woundhealing.jpg", 7), None),
    ("합성을 해주는 천연", {"kind": "icontext", "icon": "sprout", "text": ["콜라겐 합성을 돕는", "**천연물로 재생**"]}, None),
    ("미백 효과가 있는 천연물", {"kind": "icons", "items": [["미백", "sun"], ["면역 조절", "shield-plus"]],
                             "caption": "논문이 너무 많은 두 가지"}, None),
    ("염증으로 얼굴이 좀", {"kind": "icontext", "big": "PIH", "text": ["염증 후 색소침착", "**함께 좋아집니다**"]}, None),
    ("얼굴이 타는 거", {"kind": "icontext", "icon": "thermometer-sun", "text": ["얼굴이 까매지는 것까지", "**함께 치료**"]}, 3),
    ("이백효과가 있는 약물들을", full(IMG + "paper_licochalcone.jpg", 2), None),
    ("이런 약물들은 많이 있기", {"kind": "icontext", "icon": "scan-search",
                            "text": ["무자극 · 알레르기 없는 것만", "**골라서 씁니다**"]}, 1),
    ("이걸 너 무조건", {"kind": "punch", "lines": [["무조건 열 내리는"], ["치료가", "아닙니다"]], "box": "아닙니다"}, None),
    # 치료 방법
    ("이런 약물들을 먹어서", {"kind": "icons", "items": [["먹는 약 · 한약/환", "pill"], ["뿌리는 약 · 자윤수액", "spray-can"],
                                            ["내원 치료 · 광선/산소/주입", "hospital"]], "caption": "치료는 세 갈래"}, None),
    ("광선 치료나 산소 치료로", {"kind": "image", "src": CASE + "case_strip.jpg", "title": "내원 치료 사례"}, None),
    ("먹는 약은 이제 한약", {"kind": "compare2", "title": "먹는 약", "mid": "or",
                         "left": {"title": "한약", "sub": "기본", "bar": 0.8, "color": GREEN},
                         "right": {"title": "환제", "sub": "물약이 부담되면", "bar": 0.35, "color": ORANGE}}, None),
    ("한제를 복용하시면", {"kind": "icontext", "icon": "pill-bottle", "text": ["물약이 부담스러우면", "**환제로 복용**"]}, None),
    ("뿌리는 약인데", {"kind": "icontext", "icon": "spray-can", "text": ["뿌리는 약 **자윤수액**", "성분·효능별 4종"]}, 8),
    ("간혹 스테로이드 관련해서", {"kind": "warning", "tag": "치료 시작 전", "text": ["스테로이드는 **끊고** 시작합니다"]}, None),
    ("3분의 1은", {"kind": "icontext", "big": "1/3", "text": ["저희 환자 셋 중 한 명은", "**스테로이드 부작용**"]}, None),
    ("가로 끊기 좀", {"kind": "bubble", "tone": "good", "text": ["바로 끊기 어렵다면", "줄여 가며 치료해도 됩니다"],
                   "note": "tapering"}, None),
    ("다만 테이퍼링을 안 하면", {"kind": "compare2", "title": "Tapering", "mid": "vs",
                            "left": {"title": "바로 끊기", "sub": "기간 더 짧음", "bar": 0.45, "color": GREEN},
                            "right": {"title": "서서히 줄이기", "sub": "기간 더 김", "bar": 0.75, "color": GRAY}}, None),
    ("내원관리치료에 대해서", {"kind": "icontext", "icon": "sun", "text": ["광선 치료", "약 없이 **염증 줄이기**"]}, 5),
    ("산소치료를 해주면", {"kind": "icontext", "icon": "wind", "text": ["산소 치료", "약 없이 **피부 재생**"]}, None),
    ("30배에서 50배", {"kind": "icontext", "big": "30~50배",
                     "text": ["전기·초음파 영동으로", "뿌리는 것보다 **깊이 주입**"]}, 4),
    ("40에서 50분", {"kind": "timer", "big": "40~50분", "text": ["한 번 내원하면", "**전신·압출·흉터까지**"]}, None),
    ("여드름이 있으신 분들이", {"kind": "icons", "items": [["전신 치료", "users"], ["여드름 압출", "pipette"], ["흉터 치료", "bandage"]],
                             "caption": "추가 비용 없이 함께"}, None),
    ("흉터치료는 별도", {"kind": "icontext", "icon": "bandage", "text": ["흉터 치료도", "**별도 비용 없이**"]}, None),
    ("내원치료는 증상이 심하면", {"kind": "timeline", "title": "내원 주기",
                              "nodes": [["매일", "증상이 심할 때"], ["주 1~2회", "대전 정도"], ["월 1회", "부산·대구·광주"]], "accent": 0}, None),
    # 기간
    ("대전 정도에서는", {"kind": "icontext", "icon": "car", "text": ["멀리서 오시면", "**월 1회 내원도 가능**"]}, 1),
    ("치료기간은 얼마나 걸릴까요", {"kind": "prompt", "title": "가장 많이 묻는 질문", "label": "환자분",
                              "text": "치료 기간은 얼마나 걸리나요?"}, None),
    ("이 약물들의 리바운드", {"kind": "graph", "title": "약을 끊은 뒤", "lines": ["서서히 회복", "리바운드"]}, None),
    ("1에서 2주 이내", {"kind": "timeline", "title": "약을 끊으면",
                     "nodes": [["마지막 사용", ""], ["1~2주", "리바운드 시작"], ["6~8주", "잦아듦"]], "accent": 1}, None),
    ("약물 사용 기간에 따라", {"kind": "icontext", "big": "6~8주", "text": ["넓게 잡으면", "**리바운드 기간**"]}, 5),
    ("그래서 이 시기에는", {"kind": "icontext", "icon": "hospital", "text": ["이 시기를 잘 넘기려면", "**내원 치료 집중**"]}, None),
    ("다른 병원에서 주사라고", full(CASE + "case1_before.jpg"), None),
    ("처음 내어 놓은 게", full(CASE + "case1_raw_before.jpg"), None),
    ("2010년 9월 3일", full(CASE + "case1_raw_after.jpg"), None),
    ("100일 정도 됐네요", {"kind": "icontext", "big": "100일", "text": ["약 3개월이면", "**이만큼 좋아집니다**"]}, None),
    ("이 환자 같은 경우에는 스테로이드를 제법", full(CASE + "case1.jpg"), None),
    ("대충 한 빠르면", {"kind": "icontext", "big": "3개월", "text": ["빠르면", "**최소 3개월 ± 2개월**"]}, None),
    ("그래서 3에서 한 6개월", {"kind": "compare2", "title": "증상에 따라", "mid": "vs",
                           "left": {"title": "가벼운 증상", "sub": "3~6개월", "bar": 0.3, "color": GREEN},
                           "right": {"title": "중증 · 약 5~10년", "sub": "앓은 기간의 10~20%", "bar": 0.8, "color": ORANGE}}, None),
    ("라고 하거나 아니면 스테로이드를", {"kind": "icontext", "icon": "hourglass", "text": ["중증이거나 오래 썼다면", "**앓은 기간 기준으로**"]}, None),
    ("그래서 스테로이드를 한 5년", {"kind": "icontext", "big": "6개월~1년", "text": ["스테로이드 5년 쓴 지루성", "**앓은 기간의 10~20%**"]}, None),
    ("그리고 아토피가 뭐 한 10년", {"kind": "icontext", "big": "1~2년", "text": ["아토피 10~20년이면", "**1~2년은 잡아야**"]}, 6),
    ("1년 정도 아토피는", full(CASE + "case2.jpg", 7), None),
    ("2017년 2월부터", full(CASE + "case2_raw_before.jpg", 7), None),
    ("보통 아토피가 여기서", full(CASE + "case2_raw_after.jpg", 7), None),
    ("총 유병기간에 한 10에서 20", {"kind": "icontext", "big": "10~20%",
                               "text": ["치료 기간은", "**앓은 기간의 10~20%**"]}, 5),
    ("한두 달 되신 분들은", {"kind": "bubble", "tone": "good", "text": ["생긴 지 한두 달이면", "집 앞 피부과부터"],
                        "note": "그래도 안 나으면 연락 주세요"}, None),
    ("대개는 집 앞에 피부과", {"kind": "icontext", "icon": "hospital", "text": ["오시는 분 대부분", "**반년 넘게, 다른 곳에서 실패**"]}, 6),
    ("내가 증상이 한 달밖에", {"kind": "icontext", "icon": "calendar", "text": ["한 달 된 증상이면", "**집 앞 피부과 먼저**"]}, None),
    ("주사나 심한 안면홍조", {"kind": "iconlist", "rows": [["calendar", "습진·지루성 · 3~6개월"], ["flame", "주사·심한 홍조 · 6개월~2년"],
                                                   ["hourglass", "아토피 · 3개월~2년"]], "foot": "증상 50~80% 개선 기준"}, None),
    ("아토피 같은 경우는 경증이", {"kind": "icontext", "big": "2년", "text": ["자주 악화되는 아토피는", "**2년씩 잡기도**"]}, None),
    ("앞에서 말씀드린 거에서 2배", {"kind": "segments", "title": "치료 방식별 기간", "segs": [
        {"label": "내원 포함 1배", "w": 0.13, "color": GREEN}, {"label": "비대면 2배", "w": 0.2, "color": ORANGE},
        {"label": "환제 3~4배", "w": 0.3}, {"label": "자윤수액만 5배+", "w": 0.37, "color": RED}]}, None),
    ("관리치료의 효과가", {"kind": "icontext", "big": "40~50%", "text": ["전체 치료 효과 중", "**내원 관리 치료 몫**"]}, None),
    ("한약이 조금 먹기 불편하거나", {"kind": "icontext", "icon": "pill", "text": ["한약이 부담되면", "**환제로도 처방**"]}, 2),
    ("이런 경우는 환제랑", {"kind": "icontext", "big": "1/4~1/5", "text": ["환제는 한약보다 용량이 적어", "**기간 3~4배**"]}, None),
    ("자연수액만 쓰고 싶다는", {"kind": "prompt", "title": "이런 분도 계십니다", "label": "환자분", "text": "자윤수액만 써 보면 안 될까요?"}, None),
    ("말씀드린 거에서 치료기간이 한 5배", {"kind": "icontext", "big": "5배+", "text": ["자윤수액만 쓰면", "**기간 5배 이상**"]}, 8),
    ("심플하게 얘기해서", {"kind": "icontext", "icon": "spray-can", "text": ["같은 자윤수액도 주입하면", "**5배 이상 들어갑니다**"]}, None),
    # 성공률·재발
    ("유효성분이 직접 피부에", {"kind": "icontext", "icon": "droplets", "text": ["유효 성분이", "**피부에 직접 들어갑니다**"]}, 8),
    ("그냥 집에서 자연수액만", {"kind": "compare2", "title": "피부에 들어가는 자윤수액", "mid": "vs", "left": {"title": "집에서 뿌리기만", "sub": "1", "bar": 0.15, "color": GRAY}, "right": {"title": "먹는 약 + 주입", "sub": "5배 이상", "bar": 0.8, "color": GREEN}}, None),
    ("치료가 과연 되나요", {"kind": "prompt", "title": "솔직한 질문", "label": "환자분", "text": "치료가 과연 되나요?"}, None),
    ("치료 성공률이", {"kind": "icontext", "big": "92~95%", "text": ["충분히 치료했을 때", "**치료 성공률**"]}, 6),
    ("말씀드린 저희 치료 적응증에", {"kind": "icontext", "icon": "target",
                                "text": ["다른 병원에서 낫지 않은", "**난치 환자 기준**"]}, None),
    ("치료 난이도를 봤을 때", {"kind": "iconlist", "rows": [["flame", "아토피 · 가장 오래"], ["thermometer-sun", "심한 홍조 · 주사"],
                                                   ["thumbs-up", "지루성 · 스테로이드 부작용"]], "foot": "치료 난이도 순서"}, None),
    ("심한 장기간의 홍조", {"kind": "icontext", "icon": "hourglass", "text": ["아토피·심한 홍조는 오래", "**지루성은 빠른 편**"]}, None),
    ("저도 치료 못하는 질환", {"kind": "warning", "tag": "한계",
                          "text": ["중증 건선 · 류마티스 · 경피증", "완치가 **어렵습니다**"]}, None),
    ("건선 같은 경우에는", {"kind": "icontext", "icon": "octagon-x", "text": ["건선은 좋아져도", "**완치는 어렵습니다**"]}, None),
    ("재발은 안 되냐", {"kind": "prompt", "title": "또 많이 묻는 질문", "label": "환자분", "text": "완치는 되나요? 재발은요?"}, None),
    ("완치는 충분히 가능합니다", {"kind": "punch", "lines": [["완치는"], ["충분히", "가능합니다"]], "box": "가능합니다"}, None),
    ("자연 재발률 거의", {"kind": "icontext", "icon": "shield-check", "text": ["자연 재발은", "**거의 없습니다**"]}, 1),
    ("정말 드물게 부득이하게", {"kind": "warning", "tag": "부득이한 경우",
                            "text": ["암 치료 등으로", "스테로이드를 **써야 할 때**"]}, None),
    ("10년 전에 치료받고", {"kind": "icontext", "big": "10년", "text": ["10년 만에 다시 온 환자", "**피부과에서 스테로이드를 다시 써서**"]}, 3),
    ("12년 만에 다시 오신", {"kind": "icontext", "big": "12년", "text": ["12년 만에 다시 온 환자", "**항암 때문에 쓴 스테로이드**"]}, 4),
    ("암 때문에 항암을", {"kind": "icontext", "icon": "shield-alert", "text": ["항암 중 쓴 스테로이드는", "**부득이한 경우**"]}, None),
    ("이대 목동에서 항암을", {"kind": "icontext", "icon": "hospital", "text": ["항암은 대학병원에서", "**부작용 치료는 스킨룩스에서**"]}, 9),
    ("불필요한 자극, 레이저 시술", {"kind": "icontext", "icon": "repeat",
                               "text": ["재발은 대부분", "**자극·스테로이드 재사용**"]}, None),
    # 비용
    ("항상 물어보시는 건 치료 비용", {"kind": "iconlist", "rows": [
        ["spray-can", "자윤수액 1팩 1만 원"], ["droplet", "크림·클렌저 2.49만 원"], ["pill", "자윤수환 14일분 8만 원"],
        ["hospital", "피부 치료 1회 18만 원"], ["leaf", "한약 30일분 60만 원"]], "foot": "치료 비용"}, None),
    ("대량 구매하시면", {"kind": "icontext", "big": "1.5만 원", "text": ["크림 대량 구매 시", "**1개 15,000원**"]}, None),
    ("자연수환이라는", {"kind": "icontext", "icon": "pill", "text": ["자윤수환", "한약 **반 이하 용량**, 비용도 낮게"]}, 2),
    ("저희 치료 한번 하는데", {"kind": "icontext", "big": "18만 원", "text": ["피부 치료 1회", "수십 회면 **10만 원 이하**"]}, None),
    ("집 앞에서 PT하시는", {"kind": "compare2", "title": "1회 비용", "mid": "vs",
                        "left": {"title": "동네 PT", "sub": "1회 약 10만 원", "bar": 0.6, "color": GRAY},
                        "right": {"title": "피부 치료", "sub": "10만 원 이하", "bar": 0.55, "color": GREEN}}, None),
    ("이러면 저희 치료 프로그램 비용을", {"kind": "icontext", "big": "100%", "text": ["2년 프로그램", "효과 없으면 **전액 환불**"]}, 4),
    ("그리고 이제 3개월, 6개월", {"kind": "icons", "items": [["3개월", "calendar"], ["6개월", "calendar-range"], ["1년", "calendar-clock"], ["2년", "award"]], "caption": "치료 프로그램"}, None),
    ("책임지원제라는", {"kind": "icontext", "icon": "infinity",
                    "text": ["**책임 지원제**", "나을 때까지 추가 비용 없이"]}, 1),
    ("할 때까지 무제한으로", {"kind": "punch", "lines": [["나을 때까지"], ["추가 비용", "없이"]], "box": "없이"}, None),
    ("벌써 500회", {"kind": "icontext", "big": "500회", "text": ["중증 아토피 환자", "**추가 비용 없이** 내원 중"]}, None),
    ("근데 이거는 완치될 때까지", {"kind": "icontext", "icon": "shield-check", "text": ["완치까지", "**책임지는 프로그램**"]}, 7),
    ("무야내원이 가능하고", {"kind": "icontext", "big": "무제한", "text": ["내원 횟수", "**별도 치료비 없음**"]}, 2),
    ("400회 내원하는", {"kind": "icontext", "big": "400회", "text": ["중증 홍조 환자", "**90%까지 무제한 내원**"]}, None),
    ("이런 환자들에 비해서는", {"kind": "compare2", "title": "비용 비교", "mid": "vs", "left": {"title": "V-beam 5회", "sub": "수백만 원", "bar": 0.8, "color": GRAY}, "right": {"title": "책임 지원제", "sub": "나을 때까지 무제한", "bar": 0.45, "color": GREEN}}, None),
    ("최단치료 횟수", {"kind": "icontext", "big": "10회", "text": ["10년 된 지루성도", "**10번 만에 거의 완치**"]}, 5),
    ("저희는 항상 환자 완치까지", {"kind": "icontext", "icon": "heart-handshake", "text": ["스킨룩스는", "**완치까지 함께합니다**"]}, None),
    ("치료 중단의 중요한 원인이", {"kind": "icontext", "icon": "heart-handshake",
                             "text": ["치료를 멈추는 이유는", "**효과가 아니라 비용**"]}, 7),
    ("치료를 한 번, 두 번", {"kind": "icontext", "icon": "repeat", "text": ["한 번, 두 번, 열 번…", "**완치까지 멀게 느껴집니다**"]}, 4),
    ("좋아지긴 좋아지는데", {"kind": "bubble", "tone": "bad", "text": ["좋아지긴 하는데", "완치까지 너무 멀다"],
                        "note": "그래서 중단하십니다"}, None),
    ("그래서 2년 프로그램을", {"kind": "icontext", "icon": "infinity", "text": ["2년 프로그램", "나을 때까지 **무제한**"]}, None),
    ("그래서 효과만 있으면", {"kind": "icontext", "big": "6개월+30회", "text": ["비용은 여기까지만", "**상한 설정**"]}, 3),
    # 일상 관리
    ("일상관리로는 낫지 않습니다", {"kind": "punch", "lines": [["일상 관리로는"], ["낫지", "않습니다"]], "box": "않습니다"}, None),
    ("저혈당식이", {"kind": "checklist", "items": ["설탕 많은 음식", "맵고 뜨거운 음식", "술",
                                             "심한 운동·사우나"], "caption": "피하면 악화를 막습니다"}, None),
    ("좋은 논문을 근거해서", full(IMG + "paper_nutrition.jpg", 6), None),
    ("보니까 아토피 내가 먹었을", {"kind": "icontext", "icon": "egg", "text": ["아토피라면", "**알레르기 음식만 주의**"]}, None),
    ("화장품 관련해서 문의가", {"kind": "compare2", "title": "화장품", "mid": "vs",
                            "left": {"title": "가벼운 증상", "sub": "더마허브 사용 OK", "bar": 0.4, "color": GREEN},
                            "right": {"title": "심한 증상", "sub": "화장품 줄이기", "bar": 0.8, "color": RED}}, None),
    ("근데 다른 피부과에서도", {"kind": "bubble", "tone": "bad", "text": ["화장품으로", "심한 증상을 고친다?"], "note": "맞지 않습니다"}, None),
    ("선크림 바르면", {"kind": "bubble", "tone": "bad", "text": ["증상이 심하면", "선크림·보습제·클렌저도 줄이기"],
                   "note": "가벼우면 써도 괜찮습니다"}, 3),
    ("이런 질문들 하시는데", {"kind": "warning", "tag": "심한 증상이라면",
                          "text": ["화장품은 증상에", "**마이너스**입니다"]}, None),
    ("추가로 궁금하신 부분은", {"kind": "icontext", "icon": "phone", "text": ["비용 등 궁금한 점은", "**전화로 안내해 드립니다**"]}, 6),
    ("고맙습니다", {"kind": "icontext", "icon": "heart-handshake", "text": ["스킨룩스 한의원", "**완치까지 함께합니다**"]}, 2),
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
    ("피부과 레이저 이런 거", "영상_시술후_얼굴_붉어져_손거울보며_굳는_여성.mp4"),
    ("생각 없이 연고를", "영상_더붉어진얼굴_뾰루지_연고_다시꺼내는_여성.mp4"),
    # 비용 파트의 500회·400회 사례 동안 원본 화면에 다른 피부과 이벤트 가격표가 떠 있다 (맥락인 길 건너 피부과 비교는 잘랐다) → 덮는다
    ("비용 때문에 치료 중단", "영상_소파_시술영수증_읽고_이마짚는_여성.mp4"),
    ("너무 맵고 뜨거운", "영상_매운_음식_찌개_먹고_홍조_열감_여성.mp4"),
    ("사우나 등", "영상_사우나_땀_홍조_여성_열감.mp4"),
    ("익히지 않는 수산물", "영상_굴_먹는_여성_음식.mp4"),
    ("모든 화장품을", "영상_욕실_화장품_쓰레기통에_버리는_홍조_여성.mp4"),
    # v5: 얼굴 3% 이내 → 남은 얼굴 구간에 맞는 자료 (2026-12-08)
    ("열대사장애랑 별로", "영상_진료실_의사_고개젓자_표정굳는_여성.mp4"),
    ("리바운드나", "영상_연고_바르고_가라앉았다_다시_붉어지는_여성.mp4"),
    ("한약을 같이 처방할", "영상_벽달력_날짜에_동그라미_치는_여성.mp4"),
    ("다른 병원에서 낫지 않아서", "영상_피부과_건물_앞_홍조_여성_답답함.mp4"),
    ("가장 시간이 오래", "영상_소파_가려워_턱이마_긁는_여성_구진.mp4"),
    ("자연 재발률은", "영상_깨끗한피부_창가_머그컵_미소_여성.mp4"),
    ("한약 먹는 게 조금", "영상_물_마시는_여성_머리수건.mp4"),
    ("비싸다고 생각하시는", "영상_병원_수납_카드_내고_영수증_받는_여성.mp4"),
    ("써도 상관없습니다", "영상_욕실_손에_크림_덜어_미소짓는_여성.mp4"),
    ("설명란에 안내해", "영상_식탁_휴대폰_메모앱_입력하는_여성.mp4"),
    ("같이 한번 보시고", "영상_병원_상담실_상담_실장과_여성.mp4"),
    ("최후의 희망이다", "영상_지친_홍조_여성_소파.mp4"),
    ("치료 중단의 이유가", "영상_밤책상_병원영수증_한약봉지_한숨쉬는_여성.mp4"),
    ("상처 치유도 도와주고", "영상_현미경_피부_조직_단면_흑백_400배.mp4"),
    ("2년 잡아야", "영상_벽달력_짚어보고_옅어진_얼굴에_안도하는_여성.mp4"),
]

# 자막 교정 (음성 인식 오타 → 슬라이드·원장님 확인 표기)
FIX = {
    "스킨 룩스": "스킨룩스", "스킨록스": "스킨룩스", "뇌원": "내원", "안의원": "한의원", "채득": "체득",
    "더마워브TV": "더마허브TV", "더마어부TV": "더마허브TV", "더마워브": "더마허브", "더마어브": "더마허브", "더마어부": "더마허브",
    "자연수액": "자윤수액", "자연 수액": "자윤수액", "자연수행": "자윤수액", "잔수액": "자윤수액", "자연쇠해 칸팩": "자윤수액 한 팩",
    "자연수환": "자윤수환", "한제를": "환제를", "항온성": "항원성", "피선에": "피지선에", "치료기관": "치료 기간",
    "책임지원제": "책임 지원제", "증상의 마이너스": "증상에 마이너스",
    "주사나 불성 피부염": "주사나 지루성 피부염", "엘리델 프로토픽, 사이폴렌": "Elidel, Protopic, 사이폴",
    "사이포리나 듀피젠트 림버크": "사이폴이나 Dupixent, Rinvoq", "중고등등": "중고등학생들",
    "나올 수도 있지 않을까": "나을 수도 있지 않을까", "나올 수도 있잖아요": "나을 수도 있잖아요",
    "재미있으신 분들": "미련이 있으신 분들", "나오면 좋고 안 나오면": "나으면 좋고 안 나으면", "나갈 수도": "나을 수도",
    "지루성 폐병": "지루성 피부염", "세로이드": "스테로이드", "류마토에이드나 병피증": "류마티스나 경피증", "혈관념": "혈관염",
    "화학은이": "화근이", "써머지": "써마지", "VBM5에 찍음하고": "V-beam 5회 찍고", "무야내원": "무제한 내원",
    "완치된 때까지": "완치될 때까지", "뇌원 10번만에": "내원 10번 만에", "끓은": "앓은", "50초 할 수 있을 것 같아요": "50% 정도인 것 같아요",
    "우수에 뿌리고": "수액 뿌리고", "불운기가": "붉은기가", "현대선에": "다른 데선", "낳을 때까지": "나을 때까지",
    "치료는 한 3회": "치료는 한 30회", "열대사장애": "열대사 장애", "VBM": "V-beam", "허벌 컴포지션이 바소 컨트릭션": "herbal composition이 vasoconstriction",
    "운드 힐링": "wound healing(상처 치유)", "피부증도 두겁게": "피부층도 두껍게", "PIA": "PIH", "이소티노인, 이소트리티노인": "이소티논, 이소트레티노인",
    "니네는": "너네는", "낳느냐": "낫느냐", "제발 질문": "재발 질문", "제발 될까": "재발될까", "이댄 목동": "이대목동",
    "저혈당식이": "저혈당 식이", "2천만 원": "2천만 원", "로데이터": "원본 데이터", "가속적": "가급적", "절병원": "저희 병원", "저병원": "저희 병원", "재병원": "저희 병원",
    # v5 새 인식 (2026-12-09)
    "이백효과": "미백효과", "더마와부": "더마허브", "격리한": "경미한", "절 병원": "저희 병원", "제 병원": "저희 병원",
    "평생 살고 많지는 없다": "평생 살 수밖에 없다", "열대사장이니까": "열대사장애니까", "다행하거든요": "다양하거든요",
    "그런 거에 이제 있으신": "그런 거에 이제 미련이 있으신", "한두 달 정도 작거든요": "한두 달 정도 잡거든요",
    "작아줘야": "잡아줘야", "치료하고 있어요": "치료하고 있어요?", "더마어브인": "더마허브인",
    "이소티노인 이소티레티노인": "이소티논, 이소트레티노인", "치료성 폐병이나": "지루성 피부염이나", "한 요 환자분": "이 환자분",
    "유한자는": "이 환자는", "유한자": "이 환자", "이대 목동": "이대목동", "자연쉐 칸텍 만원": "자윤수액 한 팩 만 원",
    "vbm 5에 찍음하고": "V-beam 5회 찍고", "60, 70 정도": "60~70% 정도", "알아봤었고": "앓아왔었고",
    "연계되었습니다": "오게 되었습니다", "혈관 확장애 치료가": "혈관 확장은 치료가", "두겁게": "두껍게",
    # v1 자막 검수 (2026-12-07)
    "의학식품 대학원": "의약식품대학원", "유튜버도": "유튜브도", "아토피가 안 나와서": "아토피가 안 나아서",
    "사이포리나": "사이폴이나", "림버크": "린버크", "재정원단에": "저희 병원에", "베이리엄 시너지 제네시스": "V-beam, Synergy, Genesis",
    "바속 컨트릭션을": "vasoconstriction을", "플라겐": "콜라겐", "Inflamatory": "Inflammatory", "약대입니다": "약자입니다",
    "가로 끊기": "바로 끊기", "이소티노인, 이소티레티노인": "이소티논, 이소트레티노인", "처음 내어 놓은 게": "처음 내원한 게",
    "10 %면 6개월이죠": "10%면 6개월이죠", "10 %면 1년": "20%면 1년", "10 %": "10%", "20 %": "20%", "50 %": "50%", "90 %": "90%",
    "주어진다고": "좋아진다고", "치유기간의": "치료기간의", "안 나서": "안 나아서", "혈관 확장에 치료가": "혈관 확장은 치료가",
    "경증이 아토피면": "경증의 아토피면", "자연식이나": "자윤수환이나", "92에서 95 정도": "92에서 95% 정도",
    "재발율": "재발률", "한 요한자분": "이 환자분", "요한자분": "이 환자분", "요한자는": "이 환자는", "요한자": "이 환자",
    "가도 보시고요": "가서 보시고요", "잔슈에 칸텍 만 원": "자윤수액 한 팩 만 원", "24 ,000원": "24,000원", "15 ,000원": "15,000원",
    "몇 10회씩": "몇십 회씩", "6, 70 정도": "60~70% 정도", "VBIM5에 찌듬하고": "V-beam 5회 찍는 데", "10번만에": "10번 만에",
    "알아왔었고": "앓아왔었고", "확 가라는": "확 가라앉는", "승번": "스무 번", "함께합니다. 라고": "함께합니다라고",
    "많이 들어온 음식": "많이 들어간 음식", "붉어지면 모든": "붉어지는 모든", "익히지 않는": "익히지 않은",
    "안 나올 정도": "안 나을 정도", "잔유색만": "자윤수액만", "보즙제": "보습제",
    # v7 맞춤법·영어 표기 검수 (2026-12-10 사용자: 맞춤법, 한국어 발음으로 쓴 영어는 영어로). 앞 교정 결과에 이어서 고친다
    "브이빔": "V-beam", "듀피젠트": "Dupixent", "린버크": "Rinvoq", "엘리델": "Elidel", "프로토픽": "Protopic",
    "이소트레티노인": "isotretinoin", "테이퍼링": "tapering", "tv": "TV",
    "허벌 포뮬라가": "herbal formula가", "허벌 컴포지션이": "herbal composition이", "바소컨스트릭션을": "vasoconstriction을",
    "포스트 인플라메이토리 하이퍼 피그멘테이션": "Post-Inflammatory Hyperpigmentation",
    "한약제": "한약재", "시컴해지는": "시커메지는", "관리샵": "관리숍", "미백효과": "미백 효과", "열대사장애니까": "열대사 장애니까",
    "치료기간": "치료 기간", "유병기간": "유병 기간", "치료시간": "치료 시간", "치료비용": "치료 비용", "광선치료": "광선 치료",
    "산소치료": "산소 치료", "전신치료": "전신 치료", "흉터치료": "흉터 치료", "관리치료": "관리 치료", "내원치료": "내원 치료",
    "일상관리": "일상 관리", "분위기가?": "붉은기가?", "못하니까": "못 하니까",
    "치료 못하는": "치료 못 하는", "재발 될까": "재발될까", "함께 한다고": "함께한다고", "함께 하냐": "함께하냐",
    "함께 합니다 라고": "함께합니다라고", "함께 합니다": "함께합니다", "되겠다 라고": "되겠다라고", "부담스럽다 라고": "부담스럽다라고",
    "싶다 라고": "싶다라고", "중증이다 라고": "중증이다라고", "낫니? 라는": "낫니?라는", "어떻게? 라는": "어떻게?라는",
    "팩 만 원": "팩 1만 원", "치료 한번 하는데": "치료 한 번 하는 데", "몇 백만원": "몇백만 원", "요 중에서": "이 중에서",
    "기간에 대략적인": "기간의 대략적인", "Elidel Protopic, 사이폴렌": "Elidel, Protopic, 사이폴", "더마허브 TV": "더마허브TV",
    "되나 라고": "되나라고", "Hyperpigmentation 이라고": "Hyperpigmentation이라고", "PIH Post-Inflammatory": "PIH, Post-Inflammatory",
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
        # v5 (2026-12-08 사용자): 1배속, 맨 앞 인사만 얼굴, 무음·공백 더 바짝
        # v6 (2026-12-10 사용자): 원본 얼굴 화면은 구워진 자막을 흐림으로 가려 얼굴까지 흐려진다 → 흐림이 걸리는 곳은 다 덮는다.
        # 맨 앞·사례 썸네일 화면·끝인사도 카드로. 원본 화면은 인터뷰(흐림 없는 유튜브본)만 남긴다
        "face_intro": 0, "outro_face": False,
        "card_min": 10.2,
        "keep_src": [[1110.8, 1145.75]],
        "cut_tuning": {"SILENCE_DB": -38, "SILENCE_MIN": 0.18, "SILENCE_KEEP": 0.06, "GAP_SPLIT": 0.18},
        "chapters": [],  # 원본 슬라이드에 섹션 제목이 있어 위쪽 탭·라벨은 겹친다 (v1 검수)
        "hook_text": "",  # v7: 첫 카드 글자와 겹쳐서 첫 카드에 넣음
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
