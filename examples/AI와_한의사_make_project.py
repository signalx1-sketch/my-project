"""'AI와 한의사' 편 (원장님 직접 촬영 원본, 대본 없음, 2026-12-15) 프로젝트: 카드 설정·편집 계획·자료 배치를 만든다.

대본·발표 슬라이드 없이 말로 찍은 32분 원본이다. 사용자 요청(2026-12-15): 'PT랑 석학 영상 끼워 넣고, 컷은 최대한 빡빡하게,
얼굴 보정 확실하게, 얼버무린 말은 다 잘라라'.
- PT 카드: 실제로 한 말에 맞춰 카드를 새로 쓰고, 발표 파일은 make_pptx로 카드마다 한 장씩 만든다.
- 빡빡한 컷: 문장째 빼는 곳은 skip, 문장 일부는 SPANS(구절~구절), 군말·앞 테이크는 조각 재인식(chunks.tsv)으로 찾은 CUT 초.
  15~16번 문장(수험생 극단적 선택 언급)은 민감해서 뺀다.
- 석학 인용: 힌턴(영상의학과), 아모데이(신입 화이트칼라), 토폴(진료 시간을 돌려준다). 원본은 사용자가 드라이브 '석학인용'에
  expert_유튜브ID.mp4로 올리면 넣는다 (없으면 interviews.insert가 건너뛴다).

사용법: python examples/AI와_한의사_make_project.py 작업/slides.pptx work/words.json  (pptx가 없으면 만든다)
→ examples/AI와_한의사.{cards,plan,broll}.json
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from autoedit import cuts  # noqa: E402

NAME = "AI와_한의사"
EP = f"deliverables/{NAME}/"
PX = "스톡_pexels/"
AI = "자료-ai클립/"

# 카드 (카드를 띄울 구절, 카드 설정). 번호는 순서대로 1부터.
C = [
    # 도입
    ("대한한의사협회 이사를", {"kind": "iconlist", "rows": [["graduation-cap", "경희대 한의대 졸업"], ["stethoscope", "임상 **20년**"],
                                                      ["building", "대한한의사협회 이사 **5년**"]]}),
    ("AI 시대에 뭘 해야", {"kind": "checklist", "title": "오늘 이야기", "items": ["AI 시대, **한의대** 가도 될까", "의치한약 **메디컬**은 어떻게",
                                                                       "AI에게 **먼저 뺏길 일**은"]}),
    ("고인물의 견해", {"kind": "punch", "lines": [["정답은 아니고"], ["고인물의", "견해"]], "box": "견해"}),
    # PART 1 한의대
    ("첫 번째로 지금 한의대", {"kind": "part", "num": 1, "total": 4, "title": "한의대 원서", "sub": "한의대, 써도 될까?"}),
    ("저희 집 애들은 쓰죠", {"kind": "icontext", "icon": "house", "text": ["우리 집 애들은 **씁니다**", "병원을 물려받을 수 있으니까"]}),
    ("AI에게 대체된다", {"kind": "icontext", "icon": "bot", "variant": "mark", "text": ["의사도 AI에게", "**대체된다?**"]}),
    ("상당히 나중에 대체가", {"kind": "icontext", "icon": "hourglass", "variant": "top", "text": ["대체는 되겠지만", "**상당히 나중에**"]}),
    ("면허로 보호가", {"kind": "icontext", "icon": "shield-check", "text": ["보건 · 의료는", "**면허로 보호**받는다"]}),
    ("우버랑 미국에서는", {"kind": "icons", "title": "택시를 보면", "items": [["해외는 우버", "car"], ["미국은 로보택시", "bot"], ["한국은 타다도 못 탐", "ban"]]}),
    ("보건의료 면허 종사자만", {"kind": "icontext", "big": "50만 명", "text": ["보건의료 면허 종사자", "식구까지 **수백만 명**"]}),
    ("조직화된 저항이", {"kind": "icontext", "icon": "users", "text": ["**조직화된 저항**", "의대 정원 때 보셨다시피"]}),
    ("메디카들은 상당히", {"kind": "punch", "lines": [["메디컬은"], ["가장 나중에", "대체"]], "box": "대체"}),
    ("영상의학과 같은 과들이", {"kind": "iconlist", "title": "과마다 다르다", "rows": [["scan", "영상의학 · 진단검사 → **빨리**"],
                                                                      ["scissors", "외과 · 정형 · 성형 → **늦게**"]]}),
    ("이미지상 판독만", {"kind": "icontext", "icon": "scan-eye", "text": ["이미지 판독만 하면 되니까", "**AI가 쉽게 대체**"]}),
    ("최종적으로 의사라는 책임을", {"kind": "iconlist", "rows": [["user-check", "있는 전문의는 **남는다**"], ["bot", "AI를 쓰며 생산성 ↑"],
                                                         ["trending-down", "**신규 수요는 크게 줄어든다**"]]}),
    ("한의사는 어떠냐", {"kind": "punch", "lines": [["그러면"], ["한의사는?"]], "box": "한의사는?"}),
    ("상당히 액팅이", {"kind": "icontext", "icon": "hand", "text": ["한의사는", "**손으로 하는 일(액팅)**이 많다"]}),
    ("그냥 평균 정도", {"kind": "icontext", "big": "평균", "text": ["대체 속도는", "의사 중 **평균 정도**"]}),
    ("한의학 DB가", {"kind": "icontext", "icon": "database", "text": ["한의학 DB는", "**이미 많이** 쌓여 있다"]}),
    ("디비화도 안 돼", {"kind": "iconlist", "rows": [["flask-conical", "개별 **복합처방** 노하우"], ["database", "DB로 안 돼 있고"],
                                                 ["bot", "AI가 **적용하기 어렵다**"]]}),
    ("대체가 힘든 거랑", {"kind": "punch", "lines": [["대체가 힘든 것과"], ["권하는 건", "별개"]], "box": "별개"}),
    ("한의대에 들어온 친구들은", {"kind": "checklist", "title": "냉정하게 말하면", "items": ["수시로 들어왔다면 → **그대로 다니기**",
                                                                           "정시 한두 문제 차이 → **의대 재도전**"]}),
    ("다시 한번 시험 봐서", {"kind": "icontext", "icon": "rotate-ccw", "text": ["다시 시험 봐서", "**의대로 가라**고 했습니다"]}),
    ("시장에 뛰어드는 게", {"kind": "icontext", "icon": "rocket", "text": ["한의대에 갔다면", "**최대한 빨리 시장으로**"]}),
    # PART 2 먼저 뺏길 일
    ("AI에게 가장 먼저 뺏길", {"kind": "part", "num": 2, "total": 4, "title": "먼저 뺏길 일", "sub": "사람을 덜 만날수록 빠르다"}),
    ("요즘에 CPA들이", {"kind": "icontext", "icon": "briefcase", "tone": "red", "text": ["신입 회계사 · 세무사", "**취업이 안 된다**"]}),
    ("엑셀 업무가 절반", {"kind": "icontext", "icon": "sheet", "text": ["업무의 절반 이상이", "**엑셀**"]}),
    ("보니까 주니어 CPA와", {"kind": "iconlist", "rows": [["trending-down", "주니어 → **갈 곳이 없다**"], ["trending-up", "시니어 · 빅펌 → **돈잔치**"]]}),
    ("휴먼 컨택트가", {"kind": "icontext", "icon": "handshake", "text": ["메디컬이 가장 늦게 뺏기는 이유", "**사람을 직접 대면**하니까"]}),
    ("특히 화물 이런", {"kind": "icons", "title": "대체가 빠른 일", "items": [["운전", "car"], ["화물", "truck"], ["엑셀 업무", "sheet"]]}),
    ("사람과의 면대면 접촉이", {"kind": "iconlist", "title": "AI 대체 속도", "rows": [["users", "사람을 많이 만날수록 → **늦게**"],
                                                                     ["monitor", "덜 만날수록 → **빨리**"]]}),
    ("받으러 오는가", {"kind": "punch", "lines": [["약을 받으러 올까"], ["들어주는", "시간일까"]], "box": "시간일까"}),
    ("10분, 20분씩", {"kind": "icontext", "big": "10~20분", "text": ["재진 환자마다", "**근황 토크**"]}),
    ("공감은 못하는 대신", {"kind": "icontext", "icon": "brain", "text": ["MBTI는 **T**", "공감은 못해도 **관심은 많다**"]}),
    ("거는 이제 AI가 할 수 없는", {"kind": "punch", "lines": [["환자에 대한 관심은"], ["AI가", "못 한다"]], "box": "못 한다"}),
    ("손으로 하는 일은 안전하냐", {"kind": "icontext", "icon": "hand", "variant": "mark", "text": ["그럼 손으로 하는 일은", "**안전할까?**"]}),
    ("고도의 심미적인", {"kind": "icontext", "icon": "sparkles", "text": ["시간차는 있어도 대체된다", "**심미적인 성형**은 늦게"]}),
    # PART 3 직접 써 보니
    ("AI가 정말 무섭다고", {"kind": "part", "num": 3, "total": 4, "title": "직접 써 보니", "sub": "편집 · 대본 · 디자인까지 AI가"}),
    ("영상도 아마 클로드가", {"kind": "icontext", "icon": "clapperboard", "text": ["지금 이 영상도", "**클로드가 편집**합니다"]}),
    ("편집자분에게 맡기면", {"kind": "icontext", "big": "1주일", "text": ["편집자에게 맡기면", "영상 한 편에 **1주일**"]}),
    ("10번 수정을 해도", {"kind": "iconlist", "title": "영상 편집", "rows": [["user", "편집자: 빨라도 **3일**, 보통 1주일"],
                                                              ["bot", "AI: 10번 고쳐도 **하루**"]]}),
    ("수정을 한 두세 번만", {"kind": "icontext", "icon": "badge-check", "text": ["이제는 두세 번만 고치면", "**바로 올려도 될 수준**"]}),
    ("초판부터 해가지고", {"kind": "iconlist", "title": "대본 · 논문 · PPT", "rows": [["clock", "예전: **2~3일**"], ["zap", "지금: **20~30분**"]]}),
    ("편집자분이 한 4명은", {"kind": "icontext", "big": "4명", "text": ["지금 수준의 영상이면", "편집자 **4명**이 붙어야 했다"]}),
    ("무서운 속도로", {"kind": "punch", "lines": [["AI 대체는"], ["무서운", "속도"]], "box": "속도"}),
    ("수능이 망해서", {"kind": "icontext", "icon": "graduation-cap", "text": ["우리 애가 수능을 망쳐서", "**재수**를 한다는데"]}),
    ("징역 1년에", {"kind": "punch", "lines": [["재수의 형량"], ["징역 1년", "벌금 5천만 원"]], "box": "벌금 5천만 원"}),
    ("대략 6년 후에", {"kind": "icontext", "icon": "trending-up", "text": ["메디컬이 아니라면", "**앤트로픽 주식**을 주는 게 낫다"]}),
    ("전화 응대를 하는 직원이", {"kind": "icontext", "icon": "phone-off", "tone": "red", "text": ["2~3년 안에", "**전화 응대 직원**이 필요 없어진다"]}),
    ("피클 같은 AI", {"kind": "icontext", "icon": "bot", "text": ["AI 비서가", "**식당 예약**까지 한다"]}),
    ("자본을 많이 투입하는", {"kind": "punch", "lines": [["작은 병원도 이런데"], ["대기업은?"]], "box": "대기업은?"}),
    # PART 4 동의보감을 다 배운 AI
    ("이 영상을 찍으면서", {"kind": "part", "num": 4, "total": 4, "title": "동의보감 AI", "sub": "동의보감을 다 배운 AI는?"}),
    ("AI가 동의보감을 전부", {"kind": "punch", "lines": [["동의보감을 다 배운 AI"], ["허준보다", "나을까?"]], "box": "나을까?"}),
    ("IBM 왓슨이라고", {"kind": "icontext", "icon": "cpu", "text": ["10년 전 IBM 왓슨", "병원들이 **수십억** 주고 도입"]}),
    ("USML이라고 있는데", {"kind": "icons", "title": "미국 의사시험 USMLE", "items": [["IBM 왓슨 50~60점", "cpu"], ["지금 AI 약 95점", "bot"]]}),
    ("제가 이제 좀 환자들", {"kind": "icontext", "icon": "stethoscope", "text": ["고민되는 환자는", "**AI도 돌려 본다**"]}),
    ("학습되어 있죠 동의보감이고", {"kind": "iconlist", "rows": [["book-open", "동의보감 · 동의수세보원 **다 학습**"], ["ban", "임상 적용은 **어렵다**"]]}),
    ("AI가 하기 힘든 것은", {"kind": "punch", "lines": [["AI가 하기 힘든 건"], ["사람도", "힘들다"]], "box": "힘들다"}),
    ("동익수세본을 쓴", {"kind": "icontext", "icon": "user-round", "text": ["이제마 같은 퍼포먼스는", "**AI가 내기 어렵다**"]}),
    ("한번 여러분의 생각을", {"kind": "icontext", "icon": "message-circle", "text": ["AI로 한의사는 어떻게 대체될까?", "**댓글**로 알려 주세요"]}),
]

# 자료 영상 (구절, 파일). 스톡은 2026-12-15 vidIQ 스톡 검색(Pexels), 출처는 deliverables/AI와_한의사/credits.json
BROLL = [
    ("원서 쓰는 철이", PX + "영상_밤에_공부하는_학생.mp4"),
    ("AI를 빼놓고", PX + "영상_밤_노트북_코딩_작업.mp4"),
    ("경희대 한의대를", PX + "영상_한약재_클로즈업.mp4"),
    ("한의사뿐만 아니라", "영상_피부과_진료실_의사_컴퓨터_여성_환자.mp4"),
    ("지금 한의대를 써도", PX + "영상_노트북_필기하는_학생.mp4"),
    ("실제로 AI에게 대체는", "영상_짧은_진료_의사_모니터로_돌아앉음_말_못하는_여성.mp4"),
    ("우리나라 택시를", PX + "영상_테슬라_자율주행_운전석.mp4"),
    ("개인 택시들의", PX + "영상_자율주행차_밤_도로_실내.mp4"),
    ("바로 이미지상 판독", PX + "영상_의사_MRI_영상_보기.mp4"),
    ("그리고 실제로 외과", PX + "영상_수술실_외과의사_수술.mp4"),
    ("이제 랩이나 이미지", PX + "영상_채혈관_검사.mp4"),
    ("파악을 할 수 있는", PX + "영상_검사실_기계에_검체_넣기.mp4"),
    ("물론 그런 과들도", PX + "영상_엑스레이_판독_설명.mp4"),
    ("내과 같은 과들이", "영상_피부과_의사_상담_돋보기_여성_환자.mp4"),
    ("보고가 돼 있잖아요", PX + "영상_약절구에_약초_빻기.mp4"),
    ("지금 저희 환자분 중에", "영상_상담실_손짓하며_이야기하고_상대가_메모.mp4"),
    ("한의대 계속 잘 다녀서", PX + "영상_노트북_필기하는_학생.mp4"),
    ("특히 신규 회계사", PX + "영상_계산기_두드리는_회계사.mp4"),
    ("그런데 지금 AI가 엑셀", "영상_밤_사무실_노트북_야근_지친_여성.mp4"),
    ("물론 지금 시니어들", PX + "영상_사무실_서류_함께_검토.mp4"),
    ("직접 대면이 많이", PX + "영상_의사_환자와_대화.mp4"),
    ("그냥 차에서 짐", PX + "영상_화물차에_짐_싣기.mp4"),
    ("보면 환자랑 떠드는", PX + "영상_의사_환자_이야기_듣기.mp4"),
    ("환자 얘기를 물어보고", "영상_피부과_진료실_의사_컴퓨터_여성_환자.mp4"),
    ("저희 채널 좀 꾸준히", AI + "영상_밝은책상_노트북_영상보며_턱괴고_보는_여성_minimax.mp4"),
    ("작년쯤부터 제가", PX + "영상_영상편집_타임라인_화면.mp4"),
    ("저희 편집자 분 정말", PX + "영상_영상편집자_작업.mp4"),
    ("논문도 다 제가 일일이", PX + "영상_밤_노트북_코딩_작업.mp4"),
    ("요즘 제수학원 기숙을", PX + "영상_밤에_공부하는_학생.mp4"),
    ("웬만한 콜 응대를", PX + "영상_콜센터_헤드셋_상담원.mp4"),
    ("병원에서도 직원이 직접", PX + "영상_전화_받는_여성_직원.mp4"),
    ("저도 이제 환자들 그 내용", "영상_짧은_진료_의사_모니터로_돌아앉음_말_못하는_여성.mp4"),
    ("그게 우리나라 아산병원", "영상_연구실_실험_기기_여성_연구원.mp4"),
]

# 문장째 빼는 곳 (시작 구절, 끝 구절). 조각 시각으로 단어 시각을 고치면 문장 나눔이 바뀌어 번호 대신 구절로 적는다.
SKIP = [
    ("제가 사실 이런 영상을 저번", "포함이 될 것 같습니다"),   # 수험생 극단적 선택 언급 (민감)
    ("간호사가 제일 많고", "50만 훨씬 넘을 것 같습니다"),     # 의사·한의사 수 셈하다 얼버무림
    ("그래서 대체가 일반적인", "조금 덜 된다"),               # '평균적인 위치한 중에서는…' 얼버무림 → '그냥 평균 정도일 것 같습니다'
    ("좀 전에 말씀드렸지만", "좀 전에 말씀드렸지만"),
    ("근데 이제 메디칼이", "근데"), ("아무래도 환자와의", "아무래도"),
    ("제가 환자들에게 공감을", "제가"),
    ("원래 초창기에는요", "원래"), ("그렇게 일주일 정도씩", "영상을 뽑았는데"),   # 바로 앞과 같은 말
    ("그런데 AI한테 맡기면 버전을", "딜레이 되는 시간 빼고"),   # '10번 돌려도 하루' 되풀이 + 씹힌 말
    ("그 정도 상태인 거죠", "상태인 거죠"),
    ("그래서 지금 굳이", "굳이"),
    ("지금 높은 수준의", "수준의"),                             # 다음 문장에서 다시 말함
    ("하지만 이게 한약에", "환자들은 사실"),                    # 열대사장애 이야기 얼버무림
    ("그거 해서 나아다는", "못 들어봤고"),                      # '그거 해서 나았다는 얘기도…' 얼버무림
    ("제가 그런 환자들을 안 보는", "환자분들이 오시는 거죠"),   # 길게 돌아감
    ("그리고 학습이 돼 있어도", "있어도"),                       # 되풀이
    ("여러분은 AI가", "어떻게 될까"),                            # 앞 테이크 → 'AI로 한의사가 어떻게 대체될까'
]

# 문장 일부를 빼는 곳 (시작 구절, 끝 구절): 시작 구절 첫 낱말부터 끝 구절 끝 낱말까지 자른다
SPANS = [
    ("이 동네", "이 동네"),                      # '이 동네 / 이 바닥' → '이 바닥'
    ("하다못해 딴 나라에서", "로보택시 FSD도"),     # 앞 문장과 같은 말 → '그런데 지금 보건의료 면허 종사자만'
    ("또 AI가 마음껏", "복합처방에 대한"),          # 씹힘 '한의사가 사를 대체할' → '복합처방의 단계에서는 그런 노하우가'
    ("2, 30분씩 30분은", "그런가요?"),             # '길면 [2, 30분씩 30분은 좀 그런가요?] 10분, 20분씩'
    ("버전을 한 두세 개", "정도?"),                # '두세 개 정도? / 수정을 한 두세 번만' → 뒤의 것
]

# 원본 초로 자르는 곳 (조각 재인식 chunks.tsv로 찾은 군말·앞 테이크·숨소리)
CUT = [
    # 조각 재인식으로 찾은 군말·앞 테이크. 0.1~0.8초짜리 '다음 영상에서 만나요·감사합니다·아멘' 조각은 실제로는
    # '받는데요·보니까·계신데' 같은 짧은 말이라 자르지 않는다 (CLAUDE.md 컷)
    [3.85, 4.35],      # 시작 전 '어우'
    [172.50, 173.10], [322.05, 322.55], [352.60, 353.70], [452.22, 452.64], [469.15, 470.00],   # 군말 '어…·예·그…'
    [528.58, 529.10], [532.45, 533.10], [542.36, 542.97], [623.50, 624.33], [661.75, 662.30],   # 군말 '으·그…·아…·어우'
    [698.10, 700.33],  # '엑셀 / 엑셀 업무가' → 뒤의 것
    [724.88, 725.95],  # '이제 대체된 / 대체가 되다' → 뒤의 것
    [727.00, 728.90],  # '주니어와 신이 그 / 주니어 CPA와' → 뒤의 것
    [772.62, 773.32],  # 알아듣기 어려운 말
    [782.22, 782.80], [790.92, 791.55],   # 군말 '그…·이제'
    [1125.80, 1126.02], [1130.60, 1131.48],   # 헛기침 '흠흠'
    [1186.60, 1187.23], [1206.09, 1206.80], [1234.00, 1234.62],   # 군말 '그…·뭐…'
    [1229.65, 1231.75],  # '지금 편집자도 / 편집자님도' → 뒤의 것
    [1317.00, 1317.72], [1361.14, 1361.80], [1388.26, 1388.80],   # 군말 '그…·어…'
    [1460.90, 1542.40],  # 80초 쉼 (헛기침)
    [1549.86, 1550.43], [1565.68, 1566.28], [1588.81, 1589.35], [1613.59, 1614.28], [1682.22, 1683.28],   # 군말 '어…·음…·그…'
    [1827.35, 1828.20],  # '나오지 / 나오기가' → 뒤의 것
    [1866.70, 1867.58],  # '그리고 어' 군말
]


# 석학 인용 (원본 음성 + 한국어 번역 자막). subs 시각은 클립 시작 기준, 영상을 받은 뒤 영어 인식 시각에 맞춘다.
EXPERTS = {
    "hinton": {"video": "expert_2HMPRXstSvQ.mp4", "start": 18.0, "end": 40.0, "mode": "video", "tag": "석학 인용",
               "label": "제프리 힌턴 · 토론토대 명예교수 · 2024 노벨물리학상", "source": "Creative Destruction Lab (2016.11.24)",
               "subs": [[0.0, 6.0, "영상의학과 의사라면 이미 절벽 끝을 넘어간 코요테 같습니다"],
                        [6.0, 10.5, "아직 아래를 안 봐서 발밑에 땅이 없다는 걸 모를 뿐이죠"],
                        [10.5, 14.5, "지금 당장 영상의학과 의사 양성을 멈춰야 합니다"],
                        [14.5, 19.5, "5년 안에 딥러닝이 영상의학과 의사보다 잘할 게 뻔합니다"],
                        [19.5, 22.0, "10년이 걸릴 수도 있겠지만요"]]},
    "amodei": {"video": "expert_Ln3PTyByci0.mp4", "start": 15.0, "end": 45.0, "mode": "video", "tag": "석학 인용",
               "label": "다리오 아모데이 · 앤트로픽 CEO", "source": "CBS 60 Minutes (2025.11.17)",
               "subs": [[0.0, 7.5, "신입 컨설턴트, 변호사, 금융 전문가들을 보면"],
                        [7.5, 15.0, "그 일의 상당 부분을 AI 모델이 이미 꽤 잘합니다"],
                        [15.0, 22.5, "신입 화이트칼라 일자리의 절반이 사라질 수도 있습니다"],
                        [22.5, 30.0, "이전의 어떤 기술보다 넓고 빠르게 일어날 겁니다"]]},
    "topol": {"video": "expert_TVjUlcLVVEM.mp4", "start": 872.0, "end": 900.0, "mode": "video", "tag": "석학 인용",
              "label": "에릭 토폴 · 스크립스 연구소 · 『딥 메디슨』 저자", "source": "Healthcare Uncomplicated (2023.01.12)",
              "subs": [[0.0, 7.0, "AI와 디지털로 환자와 의사의 관계를 되살려야 합니다"],
                       [7.0, 14.0, "가장 큰 걸음은 시간이라는 선물입니다"],
                       [14.0, 21.0, "환자와 더 오래 함께하며 그들의 말을 듣고"],
                       [21.0, 28.0, "그들의 이야기를 들을 시간을 돌려주는 거죠"]]},
}
# (이 문장 앞에 넣는다, 석학)
INTERVIEWS = [
    ("그러면 한의사는 어떠냐", "hinton"),      # 영상의학과 신규 수요가 줄 것 → 힌턴 2016 예언
    ("이제 메디칼이 AI에게 가장", "amodei"),  # 주니어 CPA·세무사 → 신입 화이트칼라
    ("그러면 손으로 하는 일은", "topol"),      # 들어 주는 시간 → AI가 진료 시간을 돌려준다
]

FIX = {
    "우리의 한의대에": "우리 애 한의대에", "요즘 주는 끝나고": "요즘 수능 끝나고", "옆계의": "업계의", "메디칼": "메디컬", "메디카들은": "메디컬들은",
    "메디카를": "메디컬을", "대치가": "대체가", "얼마가 할지": "얼마나 갈지", "공자로": "공짜로", "후구조사": "호구조사", "디비화": "DB화",
    "셧폼": "숏폼", "클로즈가": "클로드가", "목과": "몫과", "제수학원": "재수학원", "제수의": "재수의", "제수를": "재수를",
    "엔트로픽": "앤트로픽", "1년에 5천원씩": "1년에 5천만 원씩", "4 ,500만 원씩": "4, 500만 원씩", "허줌보다": "허준보다",
    "동익수세보험": "동의수세보원", "동익수세본": "동의수세보원", "이재마": "이제마", "USML": "USMLE", "안 낳는": "안 낫는",
    "아이사가": "한의사가", "올만한데": "올 만한데", "할만 하겠냐": "할 만하겠냐", "써주시면": "써 주시면", "찍어보겠습니다": "찍어 보겠습니다",
    "들어주시면": "들어 주시면", "뽑아본": "뽑아 본", "돌려보죠": "돌려 보죠", "넣어보거든요": "넣어 보거든요", "읽어봐 드려야": "읽어 드려야",
    "해보는": "해 보는", "해봅니다": "해 봅니다", "들어보고": "들어 보고", "해준다고": "해 준다고", "찍어 보는": "찍어 보는",
    "해먹은": "해 먹은", "업을 해서": "업해서", "주력 AI": "주력 AI", "들어주는": "들어 주는",
}


def norm(t):
    return re.sub(r"[^가-힣A-Za-z0-9]", "", t)


def find(words, phrase, after=0.0):
    key = norm(phrase)
    flat = [norm(w["w"]) for w in words]
    for i in range(len(words)):
        if words[i]["s"] < after:
            continue
        if "".join(flat[i:i + 10]).startswith(key):
            return i
    raise SystemExit(f"못 찾음: {phrase}")


def find_end(words, phrase, after):
    """구절 끝 낱말 번호."""
    i = find(words, phrase, after)
    key, acc, j = norm(phrase), "", i
    while len(acc) < len(key):
        acc += norm(words[j]["w"])
        j += 1
    return j - 1


def make_pptx(path):
    from pptx import Presentation
    from pptx.util import Inches, Pt
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    for _, spec in C:
        s = prs.slides.add_slide(prs.slide_layouts[6])
        tf = s.shapes.add_textbox(Inches(0.8), Inches(1.5), Inches(11.7), Inches(4)).text_frame
        tf.word_wrap = True
        words = spec.get("text") or spec.get("items") or [r[1] for r in spec.get("rows", [])] or \
            [" ".join(ln) for ln in spec.get("lines", [])] or [spec.get("title", "")]
        for i, t in enumerate(words):
            t = t[0] if isinstance(t, list) else t
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            r = p.add_run()
            r.text = str(t).replace("**", "")
            r.font.size = Pt(40)
    prs.save(path)


def main(pptx, words_json):
    if not os.path.exists(pptx):
        make_pptx(pptx)
    words = json.load(open(words_json, encoding="utf-8"))
    sents = cuts.split_sentences(words)
    sent_of = {i: s for s in sents for i in s.word_ids}

    cut = [list(c) for c in CUT]
    for a, b in SPANS + SKIP:
        i = find(words, a)
        j = find_end(words, b, words[i]["s"])
        nxt = words[j + 1]["s"] if j + 1 < len(words) else words[j]["e"] + 0.3
        cut.append([round(words[i]["s"] - 0.03, 2), round(nxt - 0.05, 2)])
    cut.sort()

    def at(phrase, lead=0.25):
        i = find(words, phrase)
        s = sent_of[i]
        t = words[i]["s"] - lead
        for a, b in cut:  # 잘려 나가는 자리에 걸리면 컷 끝으로 민다
            if a <= t < b:
                t = b + 0.02
        return s.idx, round(max(0.0, t - s.start), 2)

    first = lambda p: at(p, lead=0.0)[0]  # noqa: E731
    cards, slide_at = {}, {}
    for no, (phrase, spec) in enumerate(C, 1):
        spec = dict(spec)
        bg = f"{EP}card_bg/card{no}.jpg"
        if os.path.exists(bg):
            spec["bg"] = bg
        cards[str(no)] = spec
        si, off = at(phrase)
        slide_at[str(no)] = [si, off] if off else si
    parts = [first(C[i][0]) for i, (_, s) in enumerate(C) if s.get("kind") == "part"]
    plan = {
        "title": "AI 시대, 한의대 가도 될까",
        # 원장님 센 말 두 마디 → 질문 → 본편
        "hooks": [{"from": first("지금 한 2, 3년 이내로 병원에서도"), "to": first("직접 전화를 받아서 예약을")},
                  {"from": first("AI 대체는 지금 정말"), "to": first("대체는 지금 정말 무서운")}],
        "hook_text": "AI 시대, 한의대\n**가도 될까?**",
        "keywords": [], "cut": cut,
        "skip": [],
        "cut_tuning": {"SILENCE_DB": -38, "SILENCE_MIN": 0.18, "GAP_SPLIT": 0.18},   # 최대한 빡빡하게 (2026-12-15 사용자)
        "speed": [{"from": 0, "to": len(sents) - 1, "rate": 1.1}],
        "chapters": [{"from": 0, "label": "AI와 한의사"}, {"from": parts[0], "label": "한의대, 써도 될까"},
                     {"from": parts[1], "label": "먼저 뺏길 일"}, {"from": parts[2], "label": "직접 써 보니"},
                     {"from": parts[3], "label": "동의보감을 배운 AI"}],
        "progress": {"labels": ["한의대", "뺏길 일", "써 보니", "동의보감"], "chapters": [1, 2, 3, 4]},
        "keep_sentences": [first("저희 집 애들은 쓰죠"), first("약을 받으러 오는가")],  # 뒤 문장과 비슷해 앞 테이크로 잡혔다
        "fix": FIX, "slide_at": slide_at, "slide_skip": [], "slide_hide": [],
        "interviews": [{"at": first(p), "clips": [EXPERTS[k]]} for p, k in INTERVIEWS],
    }
    broll = []
    for phrase, asset in BROLL:
        si, off = at(phrase)
        broll.append({"at": si, "offset": off, "asset": asset, "mode": "full", "keep": True})
    for name, obj in (("cards", cards), ("plan", plan), ("broll", broll)):
        with open(f"examples/{NAME}.{name}.json", "w", encoding="utf-8") as fp:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
    print(len(cards), "cards,", len(broll), "broll,", len(cut), "cuts,", len(SKIP), "skips")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
