"""피부장벽이 무너지는 신호 (원장님 직접 촬영 원본, 2026-12-07) 프로젝트: 슬라이드·카드 설정·편집 계획·자료 배치를 만든다.

같은 원고(원고 09 v3)로 만든 TTS 편 examples/장벽_경고_make_project.py의 카드·자료·논문 정보를 그대로 쓰고,
시각만 이 원본의 음성 인식(words.json)에서 낱말을 찾아 맞춘다 (카드는 그 낱말이 나올 때 뜬다).
이번 원본은 가편 없이 받았다: 1.25배속, 얼굴 보정 최대(--beauty-max), 말 씹힘·무음·앞의 테이크는 계획 cut으로 자른다.

사용법: python examples/피부장벽_신호_make_project.py 슬라이드.pptx(만들 경로) work/words.json
→ 슬라이드.pptx + examples/피부장벽_신호.{cards,plan,broll}.json
"""
import importlib.util
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from autoedit import cuts  # noqa: E402

_spec = importlib.util.spec_from_file_location("old", os.path.join(os.path.dirname(__file__), "장벽_경고_make_project.py"))
old = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(old)

EP = "deliverables/장벽_경고/"

# TTS 편 카드 번호(1부터) → 이 원본에서 카드를 띄울 낱말. None은 원장님이 이번에 말하지 않은 문장이라 뺀다.
ANCHOR = {
    1: "피부장벽이 무너지는", 2: "이 세 가지만 잘", 3: "영상 잠깐", 4: "까칠하게", 5: "하나라도 느껴진다면요",
    6: "겉으로는", 7: "10분 만에", 8: "사람 피부에서도", 9: "순서대로", 10: "특히 세 번째는",
    11: "누구한테 좀", 12: "항생제나", 13: "보습을 아무리", 14: "첫 번째 경고, 보습제를",
    15: "수분이 모자란 게 아닙니다", 16: "벽돌처럼", 17: "경표피 수분 손실이라고", 18: "이 수치가",
    19: "그 결과가", 20: "밑 빠진", 21: "두번째 경고 순하다는", 22: "바꿀수록", 23: "298명에게",
    24: "따가움은 얼마나", 25: None, 26: "장벽을 보강하는", 27: "뭘 발라도 신경까지", 28: "세번째 경고 아무것도",
    29: "염증이 켜진", 30: "각질세포가 스스로", 31: "물이 새서 염증이", 32: "논문에서도 말하죠", 33: "37명의",
    34: "28명은", 35: "무너진 자리와", 36: "세 번째 경고를 놓치면", 37: "구멍을", 38: "세안은 미지근한",
    39: "첫 번째 경고 보습에도", 40: "순한 제품도 따갑다면", 41: "아무것도 안 발라도 붉고", 42: None, 43: None,
    44: "치료가 안 되는", 45: "시간이 오래", 46: "또 돈 쓰고", 47: "전액 환불", 48: "고정 댓글을",
}

# 자료 영상: 낱말 → 파일 (TTS 편과 같은 장면, 이번에 말하지 않은 문장 것은 뺐다. 끝인사는 얼굴)
BROLL = [
    ("만성염증으로", "영상_욕실_거울_홍조_얼굴_만지는_여성.mp4"),
    ("당기네", "자료-ai클립/영상_욕실_세안후_붉고_당기는볼_여성.mp4"),
    ("붉은기가 안 빠진", "영상_거울_보며_홍조_볼_만지는_여성.mp4"),
    ("저희 병원에도 이런", "영상_지친_홍조_여성_소파.mp4"),
    ("인터뷰 한번 보실까요", "자료-ai클립/영상_밝은책상_노트북_영상보며_턱괴고_보는_여성_minimax.mp4"),
    ("더 두껍게", "영상_크림_통_들고_볼에_바르는_여성.mp4"),
    ("하얗게", "영상_코_피부_각질_만지는_여성_클로즈업.mp4"),
    ("이 틈으로", "영상_피부_장벽_수분_보습_vs_건조_도식.mp4"),
    ("채우기만", "영상_볼에_크림_바르는_홍조_여성.mp4"),
    ("제품을 바꾸기", "영상_화장대_라벨없는_화장품_뒤집어보는_여성.mp4"),
    ("그것도 따갑고", "영상_세면대_앰플세럼크림_겹겹이_바르다_따끔.mp4"),
    ("자극이 없는 걸로", "영상_볼_만지며_찡그린_여성_따가움.mp4"),
    ("세안만 했는데", "영상_세안후_볼코_붉어져_눈감는_여성.mp4"),
    ("망가진 장벽에서", "영상_현미경_피부_단면_물방울_장벽.mp4"),
    ("예민한 체질이라서가", "영상_거울_속_홍조_구진_볼_여성.mp4"),
    ("악화는", "영상_욕실_손에_크림_덜어_미소짓는_여성.mp4"),
    ("얼마든지", "영상_깨끗한피부_현관문_나서며_웃는_여성.mp4"),
    ("큰 돈", "영상_밤책상_병원영수증_한약봉지_한숨쉬는_여성.mp4"),
    # v2: 얼굴이 19%라 얼굴로 길게 남은 자리에 자료를 더 넣는다 (목표 10%)
    ("하루아침에", "영상_손거울_보며_홍조_걱정하는_여성.mp4"),
    ("이런 분들이 정말 많죠", "영상_피부과_대기실_홍조_여성.mp4"),
    ("보습제 바르라는", "자료-ai클립/영상_화장대_여러제품_겹겹이_바르는_여성.mp4"),
    ("화해나", "자료-ai클립/영상_소파_휴대폰_검색하며_읽는_여성_minimax.mp4"),
    ("세안제의", "영상_미지근한물_문지르지않고_세안하는_여성.mp4"),
    ("같은 성분이", "영상_흰_연고통_성분표_읽고_노란통과_비교.mp4"),
    ("각질 제거나", "자료-ai클립/영상_밝은욕실_수건으로_세게_문질러_붉어진_볼_여성_minimax.mp4"),
    ("이미 손상된", "영상_벽달력_짚어보고_옅어진_얼굴에_안도하는_여성.mp4"),
    ("비포 앤 애프터", "자료-ai클립/영상_창가_볼_만지며_안도_미소_새틴셔츠_grok.mp4"),
    ("어느 날 갑자기", "영상_거울앞_붉은볼_눌러보며_가라앉는_여성.mp4"),
]

# 원본 기준 잘라낼 구간 [시작, 끝] (소리 크기로 경계를 찾았다)
CUT = [
    [140.86, 142.70],   # '아니죠 뭐' 뒤 군말 '뭐'와 쉼
    [179.15, 201.05],   # '그 전에 / 건조하고 당기는 정도라면 세안을 가볍게 하고 그…' 멈춤 → 다시 '그 전에 이 영상이'만 남긴다
    [257.10, 258.80],   # 원고 제목 '(이) 세 가지 경고'를 읽은 곳
    [268.93, 271.40],   # v2 사용자 지적(2:38): '이걸 건조하다고 그렇…' 멈춤 → 다시 '건조해서 그렇다고'만 남긴다
    [424.60, 425.30],   # '손실이 늘었고 높았고' → '늘었고' (고쳐 말한 앞의 말)
    [752.62, 753.72],   # '때문에 그래서 저희는' → 앞 문장에 이미 '그래서'가 있어 겹친 '그래서'
]

INTERVIEWS = [  # 대본의 [환자 인터뷰 ①②] 자리 (TTS 편과 같은 클립)
    {"at": "첫 번째 경고, 보습제를", "clips": ["iv061", "iv129"]},
    # v2 사용자: iv148이 '안 맞는 것 같았는데'에서 끝나 어정쩡하다 → 같은 환자의 '지금은 자윤수액만 써도 잘 유지돼서 만족' (긍정으로 끝)
    {"at": "저희 병원에 오시는", "clips": ["iv032", {"video": "yt_ejjIsZWNx9o.mp4", "start": 288.5, "end": 298.35,
                                                  "label": "31세 변호사 · 주사피부염", "keep_h": 890}]},
]

# v2 사용자: '그거는 이 영상을 참조해 주시고요' CTA는 시청 지속을 위해 맨 끝(끝인사 앞)으로
MOVE = [("이미 손상된", "이 영상을 참조해", "이번 영상은 여기까지")]

FIX = dict(old.FIX)
FIX.update({
    "깨울러서": "게을러서", "장병 문제": "장벽 문제", "LED 프로토픽": "엘리델, 프로토픽", "한두 줄": "한두 주",
    "한자 인터뷰": "환자 인터뷰", "각제층": "각질층", "땅김": "당김", "세는 곳": "새는 곳", "브릭 앤 몰타르": "브릭 앤 모르타르",
    "경표피 수분 손실": "경표피수분손실", "각질 세포": "각질세포", "지루성 피부염": "지루성피부염", "염증물질": "염증 물질",
    "열려있으면": "열려 있으면", "쌓여있고": "쌓여 있고", "얘기에요": "얘기예요", "거에요": "거예요", "문제에요": "문제예요",
    "안맞나": "안 맞나", "두번째": "두 번째", "세번째": "세 번째", "여러번": "여러 번", "없을까봐": "없을까 봐",
    "소개해드린": "소개해 드린", "짚어드리겠습니다": "짚어 드리겠습니다", "해드리는": "해 드리는", "따져보고": "따져 보고",
    "쓸어보세요": "쓸어 보세요", "해보세요": "해 보세요", "걸리는데": "걸리는 데", "3번만": "세 번만", "그 중에": "그중에",
    "참조해 주시구요": "참조해 주시고요", "벗겨내고": "벗겨 내고", "녹여내거나": "녹여 내거나", "새어나가는": "새어 나가는",
    "보고가 되어": "보고돼", "피부 장벽": "피부장벽", "만성염증": "만성 염증", "바르라는 대로": "바르라는 대로",
    "화해나 이런 어플": "화해 같은 앱", "몰라가지고": "몰라서", "붉어지진": "붉어지지는",
    # v2: 끈 '그~'를 짧게 줄인 곳은 소리에 '그'가 남는데 자막에서 빠졌다 (렌더본을 다시 인식해 확인)
    "전에 이 영상이 누구한테": "그 전에 이 영상이 누구한테", "영상은요 보습을": "이 영상은요, 보습을",
    "번째 경고, 보습제를": "첫 번째 경고, 보습제를", "사이를 지질이": "그 사이를 지질이",
    "결과가 까칠함": "그 결과가 까칠함", "길목에서 먼저": "그 길목에서 먼저",
    "이걸 그렇다고": "이걸 건조해서 그렇다고",
})


def find(words, phrase, after=0.0):
    """낱말들을 이어 붙여 phrase가 시작하는 단어를 찾아 (문장 번호, 문장 시작에서 몇 초 뒤)를 돌려준다."""
    key = re.sub(r"[^가-힣A-Za-z0-9]", "", phrase)
    flat = [(i, re.sub(r"[^가-힣A-Za-z0-9]", "", w["w"])) for i, w in enumerate(words)]
    for k, (i, _) in enumerate(flat):
        if words[i]["s"] < after:
            continue
        s = "".join(t for _, t in flat[k:k + 8])
        if s.startswith(key):
            return i
    raise SystemExit(f"못 찾음: {phrase}")


def main(pptx, words_json):
    words = json.load(open(words_json, encoding="utf-8"))
    sents = cuts.split_sentences(words)
    sent_of = {}
    for s in sents:
        for i in s.word_ids:
            sent_of[i] = s

    def at(phrase, after=0.0, lead=0.25):
        i = find(words, phrase, after)
        s = sent_of[i]
        t = words[i]["s"] - lead
        for a, b in CUT:  # 잘려 나가는 자리에 걸리면 컷 끝으로 민다
            if a <= t < b:
                t = b + 0.02
        return s.idx, round(max(0.0, t - s.start), 2)

    kept = []
    for no, (sent, off, spec, bg) in enumerate(old.C, 1):
        if ANCHOR.get(no) is None:
            continue
        kept.append((no, ANCHOR[no], spec, bg))
    old.C[:] = [(0, 0, spec, bg) for _, _, spec, bg in kept]
    old.make_pptx(pptx)

    cards, slide_at = {}, {}
    for k, (no, phrase, spec, bg) in enumerate(kept, 1):
        bg_no = no + 1 if no >= 3 else no  # TTS 편 card_bg 번호
        spec = {kk: v for kk, v in spec.items() if kk != "paper"}
        if bg and os.path.exists(f"{EP}card_bg/card{bg_no}.jpg"):
            spec["bg"] = f"{EP}card_bg/card{bg_no}.jpg"
        cards[str(k)] = spec
        si, off = at(phrase)
        slide_at[str(k)] = [si, off] if off else si
    first = lambda p: at(p, lead=0.0)[0]  # noqa: E731
    plan = {
        "title": "피부장벽이 무너지는 신호",
        "hooks": [{"from": first("세 번째 경고까지 왔다고"), "to": first("장벽을 다시 잘 복구를")}],
        "keywords": [], "skip": [], "cut": CUT, "speed": [{"from": 0, "to": len(sents) - 1, "rate": 1.25}],
        "chapters": [{"from": 0, "label": "피부장벽 경고 3가지"}, {"from": first("첫 번째 경고, 보습제를"), "label": "보습해도 당긴다"},
                     {"from": first("두번째 경고 순하다는"), "label": "순한 제품도 따갑다"},
                     {"from": first("세번째 경고 아무것도"), "label": "안 발라도 붉다"},
                     {"from": first("정리하면요"), "label": "정리"}],
        "progress": {"labels": ["당김", "따가움", "붉은기"], "chapters": [1, 2, 3]},
        "hook_text": "따갑고 붉은 피부\n**다시 돌아올 수 있을까?**",
        "fix": FIX, "slide_at": slide_at, "slide_skip": [], "slide_hide": [],
        "interviews": [{"at": first(iv["at"]), "clips": iv["clips"]} for iv in INTERVIEWS],
        "move": [{"from": first(a), "to": first(b), "before": first(c)} for a, b, c in MOVE],
    }
    broll = list(old.BROLL_HOOK)
    for phrase, asset in BROLL:
        si, off = at(phrase)
        broll.append({"at": si, "offset": off, "asset": asset, "mode": "full", "keep": True})
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/피부장벽_신호.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    print(len(cards), "cards,", len(broll), "broll")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
