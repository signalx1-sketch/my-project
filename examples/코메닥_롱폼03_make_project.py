"""코메닥 롱폼 3편: 콜라겐 크림, 사기 전에 꼭 뒤집어 보세요 (얼굴 없는 TTS 편, 2026-12-27) 프로젝트.

대본: deliverables/코메닥_롱폼03/대본.txt (사용자 확정). 찾기·카드 배경·틈 메우기는 롱폼02 스크립트의 함수를 그대로 쓴다.
사용법: python examples/코메닥_롱폼03_make_project.py 작업/work 작업/slides.pptx
→ 작업/slides.pptx + examples/코메닥_롱폼03.{cards,plan,broll}.json
"""
import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
_s = importlib.util.spec_from_file_location("kmd02", os.path.join(HERE, "코메닥_롱폼02_make_project.py"))
base = importlib.util.module_from_spec(_s)
_s.loader.exec_module(base)
from autoedit import cuts  # noqa: E402

EP = "deliverables/코메닥_롱폼03/"
NAME = "코메닥_롱폼03"
AI = "자료-ai클립/"

# (대본 구절, 그 안의 낱말, 카드, 배경 영상)
C = [
    ("콜라겐이라는 이름은", None, {"kind": "punch", "lines": [["앞면엔 크게", "콜라겐"], ["뒷면엔 작게", "몇 퍼센트"]], "box": "몇 퍼센트"}, AI + "영상_화장대_크림통_뒤집어_휴대폰으로_찍는_40대_여성_minimax.mp4"),
    ("제품 이름에 콜라겐이", "콜라겐이", {"kind": "icontext", "icon": "search", "text": ["이름에 콜라겐이 있으면", "**몇 %인지 적게 돼 있다**"]}, "영상_흰_연고통_성분표_읽고_노란통과_비교.mp4"),
    ("50g 한 통에", None, {"kind": "punch", "lines": [["0.1%면", "50g 한 통에"], ["0.05g,", "쌀알 두세 알"]], "box": "쌀알 두세 알"}, AI + "영상_밝은화장대_크림통_옆_숟가락에_쌀알_놓는_손_minimax.mp4"),
    ("그럴 땐 뒷면", "페녹시에탄올을", {"kind": "icontext", "icon": "scan-search", "text": ["숫자가 없으면 찾을 이름", "**페녹시에탄올**"]}, "영상_흰_연고통_성분표_읽고_노란통과_비교.mp4"),
    ("콜라겐이 그 방부제보다", None, {"kind": "punch", "lines": [["방부제보다", "뒤에 있으면"], ["콜라겐도", "많아야 1%"]], "box": "많아야 1%"}, None),
    ("논문에서 피부를", None, {"paper": ["Bos JD, Meinardi MM · Exp Dermatol 2000",
                              "The 500 Dalton rule for the skin penetration of chemical compounds and drugs",
                              "the molecular weight (MW) of a compound must be under 500 Dalton to allow skin absorption"],
                    "ko": ["피부를 통과하는 크기", "**500달톤 미만**", "더 큰 분자는 각질층을 못 지나감"]}, None),
    ("맨 앞에 적힌", None, {"kind": "icontext", "icon": "layers", "text": ["성분 줄에서", "**맨 앞 다섯 개**"]}, AI + "영상_연구실_흰크림_비커에_젓는_손_minimax.mp4"),
    ("그걸 발랐을 때", "따갑지", {"kind": "checklist", "items": ["발랐을 때 **따갑지 않다**", "저녁까지 **안 당긴다**"], "caption": "나한테 좋은 크림"}, None),
    ("몇 퍼센트라고 적혀 있는지", None, {"kind": "icontext", "icon": "message-circle", "text": ["몇 %라고 적혀 있나요?", "**댓글로 알려 주세요**"]}, AI + "영상_화장대_크림통_뒤집어_휴대폰으로_찍는_40대_여성_minimax.mp4"),
]

# (대본 구절, 그 안의 낱말, 자료 파일)
BROLL = [
    ("10만 원 주고 산", None, AI + "영상_밝은화장대_크림통_옆_숟가락에_쌀알_놓는_손_minimax.mp4"),
    ("그런데 그만큼만", None, AI + "영상_매장_크림통_집었다_내려놓는_40대_여성_minimax.mp4"),
    ("저도 크림을 만드는", None, AI + "영상_연구실_흰크림_비커에_젓는_손_minimax.mp4"),
    ("알고는 사셔야", None, "영상_볼에_크림_바르는_여성_거울.mp4"),
    ("지금 쓰시는 크림에는", "얼마나", "영상_욕실_샴푸_세안제_크림_나란히_세우는_여성.mp4"),
    ("이런 말씀을 정말", "정말", AI + "영상_상담실_씁쓸하게_웃다_고개숙이는_40대_여성_minimax.mp4"),
    ("웃으면서 말씀하시는데", None, AI + "영상_밝은창가_화장품병_상자에_정리하는_걱정스러운_여성_minimax.mp4"),
    ("처음부터 비싼 걸", None, AI + "영상_소파_휴대폰_결제_망설이는_40대_여성_minimax.mp4"),
    ("시술은 무섭고", None, AI + "영상_밝은화장대_크림_향_맡는_여성_minimax.mp4"),
    ("그래서 아까워서", None, AI + "영상_밝은욕실_크림통_바닥_면봉으로_긁는_40대_여성_minimax.mp4"),
    ("그렇게 한 통을", "거울을", AI + "영상_밝은욕실_거울_볼_들어보며_체념하는_40대_여성_minimax.mp4"),
    ("내가 나이가 들어서", "그러고는", AI + "영상_밝은화장대_앰플병_들고_걱정_슬립원피스_grok.mp4"),
    ("나이 탓도 아니고", None, "영상_손거울_보며_볼_만지는_홍조_여성.mp4"),
    ("이제 통을 뒤집어", None, "영상_흰_연고통_성분표_읽고_노란통과_비교.mp4"),
    ("안 보이는 게", "정상입니다", AI + "영상_화장대_크림통_뒤집어_휴대폰으로_찍는_40대_여성_minimax.mp4"),
    ("반대로 7", None, "영상_크림_통_들고_볼에_바르는_여성.mp4"),
    ("콜라겐을 녹인 물", None, AI + "영상_연구실_비커_물에_금색방울_떨어뜨려_녹이는_손_minimax.mp4"),
    ("이름에는 안 넣고", None, AI + "영상_밝은책상_노트북_영상보며_턱괴고_보는_여성_minimax.mp4"),
    ("아주 작은 용량도", None, "영상_화장대_라벨없는_화장품_뒤집어보는_여성.mp4"),
    ("큰 맘 먹고 산", None, AI + "영상_밝은창가_화장품병_상자에_정리하는_걱정스러운_여성_minimax.mp4"),
    ("그럼 많이 든", None, AI + "영상_매장_크림통_집었다_내려놓는_40대_여성_minimax.mp4"),
    ("콜라겐은 많이", None, AI + "영상_3D_콜라겐_분자_피부표면에_얹힌채_못들어감_minimax.mp4"),
    ("그런데 그 촉촉함은", None, AI + "영상_소파_휴대폰_검색하며_읽는_여성_minimax.mp4"),
    ("유명한 성분 하나", None, AI + "영상_공방_크림에_오일_섞어_통에_담는_손_minimax.mp4"),
    ("그런데 만들어보니까", "편하게", AI + "영상_연구실_흰크림_비커에_젓는_손_minimax.mp4"),
    ("이름도 재미없고", None, "영상_볼에_크림_바르는_여성_거울_2.mp4"),
    ("그래서 저는 화장품을", None, AI + "영상_화장대_크림통_뒤집어_휴대폰으로_찍는_40대_여성_minimax.mp4"),
    ("만원짜리여도요", "이제", AI + "영상_창가화장대_크림_듬뿍_바르며_편안한_40대_여성_minimax.mp4"),
    ("듬뿍 바르세요", None, "영상_욕실_거울_앞_크림_바르는_여성_미소.mp4"),
    ("좋은 걸 못 써서 이렇게", None, AI + "영상_밝은욕실_거울_볼_들어보며_체념하는_40대_여성_minimax.mp4"),
    ("앞면이 말을", None, AI + "영상_창가_볼_만지며_안도_미소_새틴셔츠_grok.mp4"),
    ("오늘은 아무것도", "화장대에", "영상_욕실_샴푸_세안제_크림_나란히_세우는_여성.mp4"),
    ("이 영상은 크림", None, AI + "영상_소파_휴대폰_결제_망설이는_40대_여성_minimax.mp4"),
    ("구독해 두시면", None, AI + "영상_공방_크림에_오일_섞어_통에_담는_손_minimax.mp4"),
    ("다음에는 화장품을", None, AI + "영상_창가화장대_크림_듬뿍_바르며_편안한_40대_여성_minimax.mp4"),
]
INTERVIEWS = [
    {"at": "나이 탓도 아니고", "clips": [{"video": "yt_ck0LZwH-FW8.mp4", "start": 396.88, "end": 402.5, "label": "주사피부염", "keep_h": 890, "fix": {"좋았는데": "좋아진다", "좀": "정말"}}]},
]
# 인식기가 잘못 끊거나 잘못 적은 낱말 (시각은 그대로 두고 붙인다)
MERGE = [("하니까", "말씀드릴게요."), ("쌀알", "2,", "3알", "만큼"), ("70", "-80", "%라고"), ("넣었다", "뺐다", "하셨어요"), ("다", "썼는데"), ("살까", "말까"), ("되겠네", "하시죠."),
         ("그렇지", "뭐."), ("아까", "그"), ("보다", "수백", "배가"), ("크기보다", "수백", "배가"), ("앞에다", "크게"), ("콜라겐이라고", "쓰면"), ("앞에", "써", "붙이고"), ("더", "좋은", "걸", "못"), ("뒤에", "서"), ("쌀알", "두세알입니다."), ("논문에서", "피부를")]
FIX = {
    "2, 3알 만큼": "두세 알만큼", "2 3알 만큼": "두세 알만큼", "70 -80 %": "70~80%", "들어있다면": "들어 있다면",
    "10만 원": "십만 원", "10만원": "십만 원", "보시구요": "보시고요", "아껴바른": "아껴 바른", "적혀있으면": "적혀 있으면", "맞아요?": "맞아요", "쓰느냐?": "쓰느냐", "안 담기면": "안 당기면", "두세알 만큼": "두세 알만큼", "두세 알 만큼": "두세 알만큼", "두세알입니다": "두세 알입니다", "두세알": "두세 알", "큰 맘": "큰맘", "써놓고": "써 놓고",
    "써놨다는": "써 놨다는", "알려드린": "알려 드린", "적게 돼": "적게 돼", "키워보세요": "키워 보세요", "의심해보세요": "의심해 보세요",
    "0 .1 %": "0.1%", "0 .05g": "0.05g", "7 ,80 %": "70~80%", "1 %": "1%", "뒤집어봐도": "뒤집어 봐도", "성분줄": "성분 줄",
    "있으면은": "있으면", "쓰면은": "쓰면", "그러면은": "그러면", "만들어봐서": "만들어 봐서", "만들어보니까": "만들어 보니까", "써붙이고": "써 붙이고",
    "찼습니다": "찾습니다", "5개": "다섯 개", "만원짜리여도요": "만 원짜리여도요", "해줬을": "해 줬을", "알려주시면": "알려 주시면",
    "보내주세요": "보내 주세요", "들려 드릴게요": "들려드릴게요", "촉촉하게 해주는": "촉촉하게 해 주는",
}


def second_half(f):
    """같은 자료를 두 번째 쓸 때는 뒷부분만 잘라 다른 컷으로 쓴다 (편집기는 한 자료를 한 번만 놓는다)."""
    out = f"파생컷/{os.path.basename(f)[:-4]}_뒷부분.mp4"
    dst = os.path.expanduser("~/lib/" + out)
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", "3", "-i", os.path.expanduser("~/lib/" + f),
                        "-an", "-c:v", "libx264", "-crf", "16", dst], check=True)
    return out


def merge_words(work):
    p = os.path.join(work, "words.json")
    w = json.load(open(p, encoding="utf-8"))
    n = lambda t: t.strip(" .,?")  # noqa: E731
    for m in MERGE:
        for i in range(len(w) - len(m) + 1):
            if [n(x["w"]) for x in w[i:i + len(m)]] == [n(x) for x in m]:
                w[i:i + len(m)] = [{"w": " ".join(m), "s": w[i]["s"], "e": w[i + len(m) - 1]["e"]}]
                break
    json.dump(w, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    s = cuts.split_sentences(w)
    with open(os.path.join(work, "sentences.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(f"[{x.idx}] ({x.start:.1f}s) {x.text}" for x in s))


def main(work, pptx):
    base.fill_short_gaps(work)
    merge_words(work)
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
    p = [at(a) for a in ("이런 말씀을 정말", "이제 통을 뒤집어", "그럼 많이 든", "저도 크림을 만들어", "맨 앞에 적힌", "좋은 걸 못 써서 이렇게")]
    plan = {
        "title": "콜라겐 크림, 뒤집어 보세요", "hooks": [], "keywords": [], "skip": [], "cut": [],
        "chapters": [{"from": 0, "label": "콜라겐 크림의 속사정"}, {"from": p[0], "label": "아껴 바른 크림"},
                     {"from": p[1], "label": "통을 뒤집어 보세요"}, {"from": p[2], "label": "많이 든 걸 사면?"},
                     {"from": p[3], "label": "만들어 보니"}, {"from": p[4], "label": "먼저 볼 다섯 개"}, {"from": p[5], "label": "할 만큼 하셨어요"}],
        "hook_text": "십만 원짜리 크림에\n콜라겐은 **이만큼?**",
        "interviews": [dict(iv, at=at(iv["at"])) for iv in INTERVIEWS],
        "fix": FIX, "slide_at": slide_at, "slide_skip": [], "slide_max": {"06": 7.5}, "slide_hide": [], "pip": False,
        "cut_tuning": {"SILENCE_MIN": 1.2, "GAP_SPLIT": 1.2},  # 낭독의 쉼을 자르지 않는다 (기본 0.25초면 숨 쉴 틈이 다 사라져 이질감이 난다)
         # 얼굴이 없는 편이라 얼굴 동그라미도 끈다
    }
    broll, seen = [], set()
    for anchor, key, f in BROLL:
        sent, off = base.find(sents, words, anchor, key)
        assert os.path.exists(os.path.expanduser("~/lib/" + f)), f
        f = second_half(f) if f in seen else (seen.add(f) or f)
        broll.append({"at": sent, "offset": off, "asset": f, "mode": "full", "keep": True})
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/{NAME}.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    print(len(cards), "cards,", len(broll), "broll, chapters", p, "slides", slide_at)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
