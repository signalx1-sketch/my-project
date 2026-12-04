"""피부장벽이 무너지는 경고 3가지 (얼굴 없는 TTS 편, 2026-12-03) 프로젝트: 슬라이드·카드 설정·편집 계획·자료 배치를 만든다.

원장님 촬영본 없이 대본을 원장님 클론 목소리(scripts/tts_voice.py)로 읽혀 만든다. 화면은 카드·자료 영상·인터뷰뿐이고,
얼굴 자리에는 카드 바탕과 같은 어두운 배경이 깔린다 (raw.mp4 = 배경 루프 + 낭독). 발표 슬라이드가 없어서
카드마다 슬라이드 한 장을 python-pptx로 만들어(논문 카드는 출처·원문, 나머지는 문구) 편집기에 넘긴다.

사용법: python examples/장벽_경고_make_project.py 슬라이드.pptx(만들 경로)
→ 슬라이드.pptx + examples/장벽_경고.{cards,plan,broll}.json
문장 번호는 낭독 음성 인식(sentences.txt) 기준. 낭독은 1.1배 속도로 생성해 따로 배속하지 않는다.
2026-12-04 v4: 사용자가 윤문한 원고(인사말 문장 삭제 등)를 다시 학습한 목소리로 문단마다 3번 생성해 높이가 맞는 것으로 읽혔다.
문장 번호는 새 낭독 기준으로 옮겼다 (인사말 카드 삭제). 카드 배경 card_bg/cardN.jpg의 N은 예전 카드 번호(BG_NO)를 쓴다.
"""
import json
import os
import sys

EP = "deliverables/장벽_경고/"

# 카드: (문장 번호, 몇 초 뒤, 카드 설정, 배경 자료 영상 또는 None)
C = [
    (0, 0.0, {"kind": "icontext", "icon": "shield-alert", "text": ["피부장벽이 무너지는 경고", "**딱 세 가지**"]}, "영상_욕실_거울_홍조_얼굴_만지는_여성.mp4"),
    (3, 0.0, {"kind": "icontext", "icon": "shield", "text": ["이 세 가지만 알아도", "**그 길목에서 먼저 막는다**"]}, "영상_창가거울_볼_만지며_안도_미소_여성.mp4"),
    (4, 0.0, {"kind": "icontext", "icon": "hand", "text": ["영상 잠깐 멈추고", "**손끝으로 뺨을 세 번**"]}, "영상_거울_보며_홍조_볼_만지는_여성.mp4"),
    (7, 0.0, {"kind": "checklist", "items": ["까칠하게 걸리는 데", "따끔한 느낌", "열이 오르는 느낌"], "caption": "손끝에 느껴지나요?"}, None),
    (10, 0.0, {"kind": "punch", "lines": [["하나라도 느껴지면"], ["끝까지", "보셔야 해요"]], "box": "보셔야 해요"}, None),
    (12, 0.0, {"kind": "icontext", "icon": "eye", "text": ["장벽은 상당히 무너져도", "**겉으로는 멀쩡해 보인다**"]}, "영상_홍조_볼_여성_얼굴_클로즈업.mp4"),
    (14, 0.0, {"paper": ["Wood LC et al. · J Invest Dermatol 1996",
                         "Barrier disruption stimulates interleukin-1α expression and release from a pre-formed pool in murine epidermis",
                         "After acute barrier disruption with tape-stripping, IL-1α increased in the epidermis and dermis within 10 min"],
               "ko": ["쥐 실험 · 테이프로 장벽을 벗기자", "**10분 만에 염증 물질(IL-1α) 증가**"]}, None),
    (15, 1.8, {"paper": ["Nickoloff BJ, Naidu Y · J Am Acad Dermatol 1994",
                         "Perturbation of epidermal barrier function correlates with initiation of cytokine cascade in human skin"],
               "ko": ["사람 피부 · 장벽을 벗기자", "몇 시간 안에 **각질세포 활성화**", "염증 세포가 오기도 전에"]}, None),
    (22, 0.0, {"kind": "icontext", "icon": "search", "text": ["장벽이 무너지는 경고", "**순서대로 짚어 드릴게요**"]}, "영상_거울_속_홍조_구진_볼_여성.mp4"),
    (23, 0.0, {"kind": "warning", "tag": "특히", "text": ["세 번째는", "**장벽 문제가 염증으로 바뀐 신호**"]}, None),
    (24, 0.0, {"kind": "punch", "lines": [["이 영상이"], ["누구한테", "필요할까요?"]], "box": "필요할까요?"}, None),
    (27, 0.0, {"kind": "icontext", "icon": "pill", "text": ["항생제·엘리델로 좋아졌다면", "**이 영상도 병원도 필요 없어요**"]}, "영상_크림_통_들고_볼에_바르는_여성.mp4"),
    (30, 0.0, {"kind": "checklist", "items": ["보습제를 바꿔도 따가운 분", "약을 끊으면 더 붉어지는 분",
                                          "더 해볼 게 없다는 말을 들은 분"], "caption": "이 영상이 필요한 분"}, None),
    # 첫 번째 경고
    (33, 0.0, {"kind": "part", "num": 1, "total": 3, "title": "당긴다", "sub": "보습제를 발라도 몇 시간이면 다시 당기고 각질"}, None),
    (38, 0.0, {"kind": "punch", "lines": [["수분이 모자란 게 아니라"], ["물이", "새는 것"]], "box": "새는 것"}, None),
    (40, 1.0, {"kind": "icontext", "icon": "brick-wall", "text": ["각질세포는 **벽돌**", "지질은 **시멘트**"]}, None),
    (42, 0.0, {"kind": "icontext", "icon": "droplets", "text": ["피부에서 물이 새어 나가는 양", "**경표피수분손실**"]}, "영상_현미경_피부_단면_물방울_장벽.mp4"),
    (43, 0.0, {"kind": "icontext", "icon": "trending-up", "text": ["염증이 생기면", "**수분 손실 ↑ · 각질층 수분 ↓**"]}, None),
    (44, 0.0, {"kind": "iconlist", "rows": [["scan-face", "까칠함"], ["layers", "벗겨짐"], ["split", "갈라짐"]], "foot": "물이 새면 이렇게 나타나요"}, None),
    (45, 0.0, {"kind": "punch", "lines": [["밑 빠진 독에"], ["물을", "붓고 있었다"]], "box": "붓고 있었다"}, None),
    # 두 번째 경고
    (50, 0.0, {"kind": "part", "num": 2, "total": 3, "title": "따갑다", "sub": "순하다는 제품을 발라도 따끔거린다"}, None),
    (55, 0.0, {"kind": "icontext", "icon": "spray-can", "text": ["바꿀수록 쓸 제품만 줄어든다", "**따가운 건 제품 탓이 아닐 수도**"]}, "영상_화장대_라벨없는_화장품_뒤집어보는_여성.mp4"),
    (57, 2.0, {"paper": ["Contact Dermatitis 2007;57(3):158-62",
                         "Comparison and correlation between stinging responses to lactic acid and bioengineering parameters",
                         "There was a positive correlation between stinging responses and TEWL evaluation."],
               "ko": ["여성 298명 · 젖산 따끔거림 검사", "따끔거림이 심할수록", "**경표피수분손실이 높았다**"]}, None),
    (59, 0.0, {"kind": "punch", "lines": [["촉촉함이 아니라"], ["장벽이", "열린 정도"]], "box": "열린 정도"}, None),
    (60, 0.0, {"paper": ["2006 · 민감 피부 32명 vs 일반 피부 30명", "Objective biophysical findings in patients with sensitive skin"],
               "ko": ["민감한 피부는", "**수용성 물질이 더 쉽게 스며든다**"]}, None),
    (61, 1.5, {"paper": ["Nojiri H et al. · Arch Dermatol Res 2018",
                         "Amelioration of lactic acid sensations in sensitive skin by stimulating the barrier function and improving the ceramide profile"],
               "ko": ["민감 피부 여성 39명", "장벽 보강 크림 4주", "**따끔거림이 줄었다**"]}, None),
    (64, 0.0, {"kind": "icontext", "icon": "zap", "text": ["장벽이 열려 있으니", "**뭘 발라도 신경까지 닿는다**"]}, "영상_볼_만지며_찡그린_여성_따가움.mp4"),
    # 세 번째 경고
    (67, 0.0, {"kind": "part", "num": 3, "total": 3, "title": "붉다", "sub": "안 발라도 화끈, 붉은기가 안 빠진다"}, None),
    (70, 0.0, {"kind": "punch", "lines": [["장벽만의 문제가 아니라"], ["염증이", "켜졌다"]], "box": "켜졌다"}, None),
    (72, 0.0, {"kind": "icontext", "icon": "alarm-clock", "text": ["장벽이 뚫리면", "**각질세포가 스스로 염증 신호**"]}, None),
    (74, 0.0, {"kind": "iconlist", "rows": [["droplets", "물이 새고"], ["flame", "염증이 생기고"], ["brick-wall", "장벽이 또 망가지고"]],
               "foot": "**악순환**"}, None),
    (76, 2.0, {"paper": ["J Eur Acad Dermatol Venereol 2023 · 리뷰", "Epidermal barrier function in dry, flaky and sensitive skin"],
               "ko": ["건조한 피부에서 염증은", "**원인이면서 결과**", "악순환을 만든다"]}, None),
    (78, 0.0, {"paper": ["Rousel J et al. · Exp Dermatol 2024",
                         "Lesional skin of seborrheic dermatitis patients is characterized by skin barrier dysfunction and correlating alterations in the stratum corneum ceramide composition"],
               "ko": ["지루성피부염 환자 37명", "병변 피부는 **장벽이 무너지고**", "**세라마이드 구성도 달라져**"]}, None),
    (79, 0.0, {"paper": ["Darlenski R et al. · Exp Dermatol 2013", "Rosacea: nasolabial fold vs. volar forearm"],
               "ko": ["주사 환자 28명", "코 옆 팔자주름: **수분 손실 ↑ 수분량 ↓**", "팔 안쪽은 정상"]}, None),
    (81, 0.0, {"kind": "punch", "lines": [["장벽이 무너진 자리"], ["=", "붉은 자리"]], "box": "붉은 자리"}, None),
    (84, 0.0, {"kind": "warning", "tag": "놓치지 마세요", "text": ["**세 번째 경고**", "장벽이 무너진 자리에서 염증이 돈다"]}, None),
    (86, 0.0, {"kind": "icontext", "icon": "ban", "text": ["새는 곳을 막으려면", "**구멍 내는 걸 먼저 멈추기**"]}, "영상_화장솜_토너_볼_닦는_홍조_여성.mp4"),
    (87, 0.0, {"kind": "checklist", "items": ["미지근한 물로 가볍게 세안", "제품은 줄이기", "새 제품은 한 번에 하나씩", "각질 제거·필링 쉬기"],
               "caption": "지금 당장 할 일"}, None),
    (90, 0.0, {"kind": "icontext", "big": "1", "text": ["보습해도 당긴다", "**물이 새는 것**"]}, None),
    (91, 0.0, {"kind": "icontext", "big": "2", "text": ["순한 제품도 따갑다", "**장벽이 열린 것**"]}, "영상_세면대_앰플세럼크림_겹겹이_바르다_따끔.mp4"),
    (92, 0.0, {"kind": "icontext", "big": "3", "text": ["안 발라도 붉고 화끈", "**염증이 켜진 것**"]}, "영상_소파_달아오른_볼에_손등_대고_눈감는_여성.mp4"),
    # 마무리
    (94, 0.0, {"kind": "icontext", "icon": "thumbs-up", "text": ["구독 · 좋아요 · **하이프**", "부탁드립니다"]}, None),
    (96, 0.0, {"kind": "icontext", "icon": "send", "text": ["제품을 바꾸고 또 바꾸는 분께", "**몇 달이 달라질 수 있어요**"]}, "영상_화장대_라벨없는_화장품_뒤집어보는_여성.mp4"),
    (98, 0.0, {"kind": "punch", "lines": [["세 번째 경고여도"], ["치료가", "됩니다"]], "box": "됩니다"}, None),
    (100, 0.0, {"kind": "icontext", "icon": "hourglass", "text": ["다만", "**시간이 오래 걸릴 뿐**"]}, "영상_창가거울_볼_만지며_안도_미소_여성.mp4"),
    (104, 0.0, {"kind": "icontext", "icon": "wallet", "text": ["또 돈 쓰고", "**또 효과가 없을까**"]}, "영상_밤책상_병원영수증_한약봉지_한숨쉬는_여성.mp4"),
    (105, 2.5, {"kind": "icontext", "icon": "badge-check", "text": ["충분히 치료하고도 효과가 없으면", "**치료비 전액 환불**"]}, None),
    (106, 0.0, {"kind": "iconlist", "rows": [["message-circle", "치료 문의 → **고정 댓글**"], ["users", "인터뷰 · 비포앤애프터 → **설명란**"]],
                "foot": "고맙습니다"}, None),
]

# 자료 영상: (문장, 몇 초 뒤, 파일)
BROLL = [
    (2, 0.0, "영상_욕실_거울_홍조_얼굴_만지는_여성.mp4"),  # 만성 염증으로 넘어가는 길목
    (18, 0.0, "자료-ai클립/영상_욕실_세안후_붉고_당기는볼_여성.mp4"),  # 당기네, 따끔하네
    (20, 0.0, "영상_거울_보며_홍조_볼_만지는_여성.mp4"),  # 붉은기가 안 빠지는 얼굴
    (25, 0.0, "영상_미지근한물_문지르지않고_세안하는_여성.mp4"),  # 세안을 가볍게 하고 보습제 하나
    (30, 6.2, "영상_지친_홍조_여성_소파.mp4"),  # v2: 체크리스트가 6초에서 끝나 빈 자리  # 저희 병원에도 이런 분들이 많이 오시는데요
    (35, 0.0, "영상_크림_통_들고_볼에_바르는_여성.mp4"),  # 보습제를 더 두껍게, 더 자주
    (37, 0.0, "영상_코_피부_각질_만지는_여성_클로즈업.mp4"),  # 또 당기고 하얗게 일어난다면
    (41, 0.0, "영상_피부_장벽_수분_보습_vs_건조_도식.mp4"),  # 틈으로 물이 빠져나가요 (과학 설명)
    (47, 0.0, "영상_볼에_크림_바르는_홍조_여성.mp4"),  # 채우기만 했으니
    (48, 0.0, "영상_화장대_라벨없는_화장품_뒤집어보는_여성.mp4"),  # 제품을 바꾸기 시작
    (52, 0.0, "영상_세면대_앰플세럼크림_겹겹이_바르다_따끔.mp4"),  # 더 순한 걸로 바꿔도 따가워요
    (63, 0.0, "영상_볼_만지며_찡그린_여성_따가움.mp4"),  # 순한 걸로 바꾸면 끝났어야죠
    (69, 0.0, "영상_세안후_볼코_붉어져_눈감는_여성.mp4"),  # 세안만 했는데 붉어지고
    (82, 0.0, "영상_거울_속_홍조_구진_볼_여성.mp4"),  # 얼굴이 붉은 건 체질이 아니라
    (88, 0.6, "영상_욕실_손에_크림_덜어_미소짓는_여성.mp4"),  # 자극을 쉬면 악화는 막을 수 있습니다 (v2: 26번과 같은 클립이라 빠졌던 자리)
    (75, 2.6, "영상_현미경_피부_단면_물방울_장벽.mp4"),  # 물이 새서 염증 → 악순환 (과학 설명, v2: 빈 자리)
    (93, 0.0, "영상_창가거울_볼_만지며_안도_미소_여성.mp4"),  # 환자 인터뷰 마저 보실까요
    (99, 0.0, "영상_깨끗한피부_현관문_나서며_웃는_여성.mp4"),  # 얼마든지 돌아와요
    (102, 0.0, "영상_밤책상_병원영수증_한약봉지_한숨쉬는_여성.mp4"),  # 병원 몇 군데 큰돈
    (108, 0.0, "자료-ai클립/영상_창가_볼_만지며_안도_미소_새틴셔츠_grok.mp4"),  # 끝인사
    (31, 1.2, "자료-ai클립/영상_밝은책상_노트북_영상보며_턱괴고_보는_여성_minimax.mp4"),  # v4: 많이 오시는데요 → 환자 인터뷰 한번 보실까요 (인터뷰 앞 3.5초 빈 배경)
    (95, 0.0, "자료-ai클립/영상_소파_휴대폰_검색하며_읽는_여성_minimax.mp4"),  # v4: 모바일 화면 댓글란에 슬라이드 (끝인사가 빈 배경)
]
# 하이라이트(콜드 오픈) 위 자료: 질문 문구(2.2초) 뒤부터 (v4: 하이라이트 7초가 빈 배경)
BROLL_HOOK = [{"hook": 0, "offset": 2.3, "len": 4.5, "asset": "영상_깨끗한피부_현관문_나서며_웃는_여성.mp4", "mode": "full", "keep": True}]

# 대본의 [환자 인터뷰 ①②] 자리 (사용자 대본에 직접 적힘)
INTERVIEWS = [
    {"at": 33, "clips": ["iv061", "iv129"]},  # 병원 MD 제품도 자극 → 따갑고 가려운 게 제일 심했어요
    {"at": 94, "clips": ["iv032", "iv148"]},  # 따가웠는데 지금은 거의 없어요 → 이것만 써도 건조하지 않아
]

FIX = {
    "208명": "298명", "스킨룩스 한 의원": "스킨룩스한의원", "붉은 귀": "붉은기", "경표 피수분 손실": "경표피수분손실",
    "경표피수분 손실": "경표피수분손실", "유불량": "유분량", "쓰면은": "쓰면", "만성염증": "만성 염증",
    "그 중에": "그중에", "손 끝으로": "손끝으로", "피부 장벽은": "피부장벽은", "얘기에요": "얘기예요", "큰 돈": "큰돈",
    "비포 앤 애프터": "비포앤애프터", "비포앤 애프터": "비포앤애프터", "LED를": "엘리델을", "세는 곳": "새는 곳", "물이 세는": "물이 새는",
    "2, 3시간": "두세 시간", "피부 장벽이": "피부장벽이", "지루성 피부염": "지루성피부염", "첫 번째 경고 보습해도": "첫 번째 경고, 보습해도",
    "두 번째 순한": "두 번째, 순한", "세 번째 아무것도 안 발라도 붉고": "세 번째, 아무것도 안 발라도 붉고", "큰 돈": "큰돈", "벗겨내고": "벗겨 내고", "새어나가는": "새어 나가는", "녹여내거나": "녹여 내거나", "각질 세포가": "각질세포가", "슬라이드 하시면": "슬라이드하시면", "쌓여있고": "쌓여 있고", "열려있으면": "열려 있으면", "열려있으니": "열려 있으니",
}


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
            for i, t in enumerate(words):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                r = p.add_run(); r.text = str(t).replace("**", ""); r.font.size = Pt(40)
    prs.save(path)


def main(pptx):
    make_pptx(pptx)
    cards, slide_at = {}, {}
    for no, (sent, off, spec, bg) in enumerate(C, 1):
        bg_no = no + 1 if no >= 3 else no  # v4에서 3번(인사말) 카드를 빼서 배경 파일 번호가 하나씩 밀린다
        spec = {k: v for k, v in spec.items() if k != "paper"}
        if bg:
            img = f"{EP}card_bg/card{bg_no}.jpg"
            if os.path.exists(img):
                spec["bg"] = img
        cards[str(no)] = spec
        slide_at[str(no)] = [sent, off] if off else sent
    plan = {
        "title": "피부장벽 경고 3가지", "hooks": [{"from": 98, "to": 99}],  # 세 번째 경고까지 왔다고 해서 치료가 안 되는 게 아닙니다…
        "keywords": [], "skip": [], "cut": [],
        "chapters": [{"from": 0, "label": "피부장벽 경고 3가지"}, {"from": 33, "label": "보습해도 당긴다"},
                     {"from": 50, "label": "순한 제품도 따갑다"}, {"from": 67, "label": "안 발라도 붉다"}, {"from": 90, "label": "정리"}],
        "progress": {"labels": ["당김", "따가움", "붉은기"], "chapters": [1, 2, 3]},
        "hook_text": "따갑고 붉은 피부\n**다시 돌아올 수 있을까?**",
        "fix": FIX, "slide_at": slide_at, "slide_skip": [], "slide_hide": [],
        "interviews": INTERVIEWS,
    }
    broll = BROLL_HOOK + [{"at": b[0], "offset": b[1], "asset": b[2], "mode": "full", "keep": True} for b in BROLL]
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/장벽_경고.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    print(len(cards), "cards,", len(broll), "broll")


if __name__ == "__main__":
    main(sys.argv[1])
