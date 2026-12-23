import html
exec(open('script.py').read())
e=html.escape
def sents(lst, num0=1):
    rows=""
    for i,(t,role,why,fab) in enumerate(lst):
        rows+=f'<tr><td class="t{" fab" if fab else ""}">{e(t)}</td><td class="r">{e(role)}</td><td class="w">{e(why)}</td></tr>'
    return rows
full=INTRO["A"][1]+[x for _,ss in BODY for x in ss]
plain=" ".join(x[0] for x in full)
n=len(plain)
intro_html=""
for k,(name,lst) in INTRO.items():
    intro_html+=f'<div class="opt"><div class="oh"><b>{k}안</b> {e(name)}{" · 추천" if k=="A" else ""}</div><table>{sents(lst)}</table></div>'
body_tables=""
for name,lst in BODY:
    body_tables+=f'<h3>{e(name)}</h3><table class="an">{sents(lst)}</table>'
script_html="".join(f'<p class="{"fab" if fab else ""}">{e(t)}</p>' for t,_,_,fab in INTRO["A"][1])
for name,lst in BODY:
    script_html+=f'<h4>{e(name)}</h4>'+"".join(f'<p class="{"fab" if fab else ""}">{e(t)}</p>' for t,_,_,fab in lst)
flow=[("0:00","도입 (A안)","통념 뒤집기 → 18년 관찰 → 딱 3개 약속 → 세 가지의 공통점"),
      ("0:25","1. 이중세안","세정제는 화장만 못 골라 녹임 → 보호막 기름까지 → 순한 세안 한 번, 진한 화장 날만 두 번"),
      ("1:00","2. 향 좋은 제품","향료는 흔한 반응 성분 → 천연 오일도 예외 아님 → 몇 달 뒤 붉어짐 → 뒷면 확인"),
      ("1:40","3. 다섯 단계 기초","성분 수가 늘어나 범인을 못 찾음 → 하나씩 더하기"),
      ("2:10","남길 것","'다 빼면 건조하지 않나' 반론 → 세안제·보습제·자외선 차단제"),
      ("2:40","마무리","도입 콜백(더 사지 말고 하나만 빼기) → 구독 + 다음 편 예고")]
flow_html="".join(f'<tr><td class="tm">{a}</td><td><b>{e(b)}</b></td><td>{e(c)}</td></tr>' for a,b,c in flow)
refs=[("금지형 + 개수 한정","화장대 다 버리고 딱 2개만 남기세요","53만 / 채널 평균 4배","제목 틀과 '남길 것' 마무리"),
      ("좋은 줄 알았던 게 범인","좋은 줄 알았던 '그 음식'이 범인입니다","35만 / 94배","C안 도입"),
      ("의사 본인의 선택","필요한 것만 골라 받는 의사의 1년 관리 루틴(내가 안 하는 시술)","7.3만 / 13배","B안 도입"),
      ("흔한 대처 부정","시뻘건 얼굴, 화장품 바꾼다고 해결 안 됩니다","36만 / 3배","A안 첫 문장의 방향"),
      ("부정 인용 + 딱 3개","\"이소티논 소용 없습니다\" 망가진 피부 장벽 딱 3개면 해결됩니다","34만 / 8배","제목 2안"),
      ("우리 쇼츠 데이터","\"피부염인데 보습제? 환자는 안 쓰는 게 낫습니다\" 외 상위 3편","넘기지 않고 본 비율 85% 등","흔한 조언을 부정하는 첫 문장이 질문형(19.9%)보다 강함")]
ref_html="".join(f'<tr><td>{e(a)}</td><td>{e(b)}</td><td class="num">{e(c)}</td><td>{e(d)}</td></tr>' for a,b,c,d in refs)
doc=f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>코메닥 롱폼 1편 원고 구성</title>
<meta name="claude:search" content="유튜브 서브채널용 3분 TTS 롱폼 원고안. 주제, 제목, 썸네일 문구, 도입부 세 가지 안, 흐름, 전체 원고와 문장별 설계 이유, 참고한 고성과 영상 표를 한 페이지에 정리한 검토 문서. 화장대에서 먼저 뺄 화장품 세 가지를 다룬다.">
<style>
/* VOICE: 원장님이 한눈에 검토하는 원고 메모. 차분하고 정확하게
   IDEA: 진료실 차트처럼 요약 카드 → 원고 → 문장별 설계표
   PICTURE: 맨 위 구성 요약 카드(주제·제목·흐름)가 첫 화면을 채운다
   COLOUR/TYPE: 흰 바탕, 짙은 남색 글자, 초록 한 가지 강조, 확인 필요 문장만 주황. Pretendard 계열
   LAYOUT: 한 줄 760px 기둥, 표는 휴대폰에서 세로로 쌓인다 */
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#15171a);--ink:light-dark(#18202b,#e6e8eb);--mut:light-dark(#5d6672,#9aa3ad);--line:light-dark(#e3e6ea,#2b3036);--acc:#1f8a55;--card:light-dark(#f3f8f5,#1b2520);--fab:light-dark(#b85c00,#ffad5c);--fabbg:light-dark(#fff3e6,#2e2316)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 "Pretendard","Apple SD Gothic Neo","Malgun Gothic",sans-serif;overflow-x:clip}}
main{{max-width:820px;margin:0 auto;padding:clamp(20px,4vw,48px) 18px 80px}}
h1{{font-size:clamp(26px,4vw,36px);line-height:1.2;margin:0 0 6px;text-wrap:balance}}
.meta{{color:var(--mut);font-size:14px}}
h2{{font-size:21px;margin:44px 0 12px;padding-top:14px;border-top:1px solid var(--line)}}
h3{{font-size:17px;margin:26px 0 8px;color:var(--acc)}} h4{{font-size:15px;color:var(--acc);margin:22px 0 4px}}
.sum{{background:var(--card);border-radius:12px;padding:20px 22px;margin:22px 0}}
.sum dl{{display:grid;grid-template-columns:7em minmax(0,1fr);gap:8px 14px;margin:0}}
.sum dt{{color:var(--mut);font-size:14px;padding-top:2px}} .sum dd{{margin:0}}
.big{{font-size:19px;font-weight:700}}
table{{width:100%;border-collapse:collapse;font-size:15px}}
td,th{{border-bottom:1px solid var(--line);padding:8px 8px;vertical-align:top;text-align:left}}
th{{font-size:13px;color:var(--mut);font-weight:600}}
.tm{{white-space:nowrap;color:var(--mut);font-variant-numeric:tabular-nums}}
.num{{white-space:nowrap}}
.opt{{border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:12px 0}}
.oh{{font-size:15px;margin-bottom:4px}} .oh b{{color:var(--acc)}}
.t{{width:46%}} .r{{width:14%;color:var(--acc);font-size:14px;white-space:nowrap}} .w{{color:var(--mut);font-size:14px}}
.fab{{background:var(--fabbg);color:var(--fab)}}
.script p{{font-size:17px;margin:8px 0;padding:2px 6px;border-radius:4px}}
.note li{{margin:6px 0}}
.leg{{display:inline-block;padding:0 6px;border-radius:4px}}
.copy{{font:inherit;font-size:14px;padding:8px 14px;min-height:40px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer}}
@media(max-width:600px){{.an tr,.opt tr{{display:grid}} .an td,.opt td{{border:0;padding:2px 0;width:auto}} .an tr,.opt tr{{border-bottom:1px solid var(--line);padding:8px 0}} .r{{white-space:normal}} .sum dl{{grid-template-columns:1fr}}}}
</style></head><body><main>
<h1>코메닥 롱폼 1편: 화장대에서 먼저 뺄 3가지</h1>
<div class="meta">원고 구성안 · 3분 TTS · 원고 {n:,}자 · 2026-12-23 · <span class="leg fab">주황</span> = 원장님 확인이 필요한 문장</div>

<section class="sum"><dl>
<dt>주제</dt><dd>피부가 예민해질수록 더 사게 되는 화장품 중, 오히려 더 예민하게 만드는 세 가지(이중세안, 향 좋은 제품, 다섯 단계 기초)와 남길 것 두세 개</dd>
<dt>왜 이 주제</dt><dd>질환명 없이 누구나 해당(화장대가 있는 사람 전부). 고성과 24편에서 가장 많던 금지형 + 개수 한정 틀. 원장님이 본채널에서 하신 말(세정제가 장벽 기름을 빼앗는다, 겹겹이 바르면 자극만 는다)의 범위 안.</dd>
<dt>제목 1안</dt><dd class="big">비싼 거 사지 말고, 화장대에서 이 3개부터 버리세요</dd>
<dt>제목 2안</dt><dd>"이중세안 하지 마세요" 예민한 피부, 화장대에서 딱 3개만 빼면 됩니다</dd>
<dt>썸네일</dt><dd>위: 클렌징 오일·향 크림·앰플 세 병에 빨간 X / 아래 큰 글자 「<b>이 3개</b>부터 버리세요」</dd>
<dt>길이</dt><dd>원고 {n:,}자 → 지금 TTS 속도(1.1)로 약 2분 40초, 하이라이트와 제목을 더해 3분 안팎</dd>
</dl></section>

<h2>흐름</h2>
<table>{flow_html}</table>

<h2>도입부 세 가지 안</h2>
<p class="meta">추천은 A안입니다. 우리 쇼츠에서 가장 잘된 "흔한 행동 뒤집기" 첫 문장과 같은 틀이고, 확인할 사실이 없어 바로 만들 수 있습니다. B안은 레퍼런스에서 가장 강한 틀이지만 원장님 실제 습관이어야 쓸 수 있습니다. 아래 원고는 A안으로 썼습니다.</p>
{intro_html}

<h2>전체 원고 (A안)</h2>
<button class="copy" id="cp">원고 복사</button>
<div class="script" id="sc">{script_html}</div>

<h2>문장별 설계 이유</h2>
<p class="meta">도입부는 위 세 가지 안에 적었습니다. 장치는 문단마다 한두 개만 쓰고, 나머지 문장은 쉽게 흘러가게 두었습니다.</p>
{body_tables}

<h2>논문 카드</h2>
<div class="sum"><dl>
<dt>띄울 문장</dt><dd>"화장품 때문에 생기는 알레르기에서 가장 흔한 원인이 바로 향료라고 논문에서도 정리돼 있어요."</dd>
<dt>카드 한국어</dt><dd class="big">화장품 알레르기의 가장 흔한 원인<br>= <span style="color:var(--acc)">향료</span><br><span style="font-size:15px;font-weight:400">천연 성분도 예외 아님</span></dd>
<dt>원문</dt><dd>González-Muñoz P, Conde-Salazar L, Vañó-Galván S. Allergic contact dermatitis caused by cosmetic products. <i>Actas Dermosifiliogr</i> 2014;105(9):822-32. <a href="https://doi.org/10.1016/j.ad.2013.12.018">doi:10.1016/j.ad.2013.12.018</a><br>
<span class="meta">"Fragrances are the most common cause of allergy to cosmetics, followed by preservatives and hair dyes; however, all components, including natural ingredients, should be considered potential sensitizers."</span></dd>
<dt>함께 본 논문</dt><dd class="meta">Alinaghi F 외, Contact Dermatitis 2019 (일반 인구 메타분석: 접촉 알레르기 원인 1위 니켈, 2위 향료 혼합물) <a href="https://doi.org/10.1111/cod.13119">doi:10.1111/cod.13119</a>. 카드에는 쓰지 않고 참고로만 둡니다.</dd>
</dl></div>

<h2>참고한 영상과 데이터</h2>
<div style="overflow-x:auto"><table><tr><th>틀</th><th>참고 제목</th><th>성과</th><th>가져온 곳</th></tr>{ref_html}</table></div>
<p class="meta">출처: Drive 롱폼 레퍼런스 폴더 「2026-12-23_롱폼_아웃라이어_원장님공유_건강·피부_광역」, 본채널 쇼츠 수치(총괄 세션 정리). 주제는 따라 하지 않고 제목·도입 틀만 가져왔습니다.</p>

<h2>확인할 것</h2>
<ul class="note">
<li><b>주황 문장 네 곳:</b> 원장님 실제 습관(B안 "저는 이중세안을 하지 않습니다"), 진료실 사례("범인이 매일 쓰던 토너"), 기간 약속("이 주만 지켜보세요"), 다음 편 예고. 모두 제가 지어 넣은 문장이라 사실과 맞는지 봐 주세요.</li>
<li><b>길이:</b> 전달받은 기준은 3~4분에 900~1,300자였는데, 지난 환절기 편 실측(약 3,600자에 6분 10초)으로 보면 1,300자는 2분 20초 정도입니다. 그래서 1,500자 남짓으로 늘렸습니다. 4분에 가깝게 가려면 2,200자 정도가 필요합니다.</li>
<li><b>근거 문장:</b> 향료 문장에 논문 카드 한 장을 붙였습니다(위 "논문 카드"). 이중세안·다섯 단계 문장은 원리 설명이라 카드를 붙이지 않았습니다.</li>
<li><b>화면:</b> 생성형 장면(클렌징 오일로 세안, 향 좋은 크림 냄새 맡기, 화장품 뒷면 성분표, 다섯 병 늘어놓기)과 카드 위주로 만들 계획입니다. 자료 폴더의 세안·클렌저·성분표 읽는 영상도 쓸 수 있습니다.</li>
</ul>
</main>
<script>{{const b=document.getElementById('cp');b.addEventListener('click',async()=>{{const t=[...document.querySelectorAll('#sc p')].map(p=>p.textContent).join(' ');try{{await navigator.clipboard.writeText(t);b.textContent='복사했습니다'}}catch(e){{b.textContent='복사가 막혀 있어요'}}setTimeout(()=>b.textContent='원고 복사',2000)}})}}</script>
</body></html>'''
open('원고_구성안.html','w').write(doc)
open('원고_A안.txt','w').write(plain+"\n")
print(n)
