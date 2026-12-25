import html
exec(open('script.py').read())
e=html.escape
def sents(lst, num0=1):
    rows=""
    for i,(t,role,why,fab) in enumerate(lst):
        rows+=f'<tr><td class="t{" fab" if fab else ""}">{e(t)}</td><td class="r">{e(role)}</td><td class="w">{e(why)}</td></tr>'
    return rows
full=INTRO["B"][1]+[x for _,ss in BODY for x in ss]
plain=" ".join(x[0] for x in full)
n=len(plain)
intro_html=""
for k,(name,lst) in INTRO.items():
    intro_html+=f'<div class="opt"><div class="oh"><b>{k}안</b> {e(name)}{" · 채택" if k=="B" else ""}</div><table>{sents(lst)}</table></div>'
body_tables=""
for name,lst in BODY:
    body_tables+=f'<h3>{e(name)}</h3><table class="an">{sents(lst)}</table>'
script_html="".join(f'<p class="{"fab" if fab else ""}">{e(t)}</p>' for t,_,_,fab in INTRO["B"][1])
for name,lst in BODY:
    script_html+=f'<h4>{e(name)}</h4>'+"".join(f'<p class="{"fab" if fab else ""}">{e(t)}</p>' for t,_,_,fab in lst)
flow=[("0:00","도입 (B안)","비싼 앰플 부정 → 화장품 만드는 18년 관찰 → 답: 세안 직후 몇 분 (1편 예고 회수)"),
      ("0:20","왜 세안 직후인가","물만 닿아도 보습 성분이 빠짐(논문 카드) → 물기가 마르며 수분을 끌고 감 → 예민 피부는 더 많이"),
      ("0:55","1. 물 온도","뜨거운 물은 수분 손실 두 배 넘게(논문 카드) → 손등에 미지근한 물"),
      ("1:15","2. 수건","젖은 피부는 마찰에 약함 → 눌러서 물기만, 촉촉함 남기기"),
      ("1:35","3. 바를 거면 마르기 전에","남은 물기를 덮어 가두기 → 붉고 따가울 땐 안 바르는 것도 방법"),
      ("2:00","그럼 앰플은?","반론 → 무너진 벽에 앰플은 자극 → 순서가 먼저"),
      ("2:20","마무리","세 가지 요약 + 돈 안 듦 → 구독 + 다음 편 예고(노보습)")]
flow_html="".join(f'<tr><td class="tm">{a}</td><td><b>{e(b)}</b></td><td>{e(c)}</td></tr>' for a,b,c in flow)
refs=[("OO 아닙니다, 가장 중요한 것","레티놀, 비타민C 아닙니다. 노화 관리에 가장 중요한 것 | 14년차 대기업 화장품 연구원","10.3만 / 구독 대비 67.5배","제목·A안 첫 문장, 직함을 제목에"),
      ("돈 아끼는 약속","10만원 보톡스가 100만원 리프팅을 대신합니다","41.4만 / 채널 중앙값 5.5배","B안, 마무리 '돈은 하나도 안 듭니다'"),
      ("돈 아끼는 약속(쇼츠)","세럼 아껴 쓰다 돈만 버립니다, 딱 세 방울만","채널 중앙값 4.6~4.7배","'비싼 걸 더 사기 전에' 마무리"),
      ("1편과 다른 틀","코메닥 롱폼 01 '화장대에서 이 3개부터 버리세요'(금지형)","12/24 21:00 공개","틀별 성과 비교를 위해 금지형을 피함")]
ref_html="".join(f'<tr><td>{e(a)}</td><td>{e(b)}</td><td class="num">{e(c)}</td><td>{e(d)}</td></tr>' for a,b,c,d in refs)
doc=f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>코메닥 롱폼 2편 원고 구성</title>
<meta name="claude:search" content="유튜브 서브채널용 3분 TTS 롱폼 원고안. 주제, 제목, 썸네일 문구, 도입부 세 가지 안, 흐름, 전체 원고와 문장별 설계 이유, 참고한 고성과 영상 표를 한 페이지에 정리한 검토 문서. 예민 피부에 비싼 앰플보다 중요한 세안 직후 몇 분(물 온도, 수건, 바로 바르기)을 다룬다.">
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
<h1>코메닥 롱폼 2편: 비싼 앰플 아닙니다, 세안 직후 몇 분</h1>
<div class="meta">원고 구성안 · 3분 TTS · 원고 {n:,}자 · 2026-12-24 · <span class="leg fab">주황</span> = 원장님 확인이 필요한 문장</div>

<section class="sum"><dl>
<dt>주제</dt><dd>예민한 피부에 비싼 앰플보다 중요한 건 세안하고 나서 처음 몇 분. 물 온도, 수건, 바로 바르기 세 가지만 바꾸기</dd>
<dt>왜 이 주제</dt><dd>총괄이 전한 'OO 아닙니다, 가장 중요한 것' 틀(구독 대비 67배)과 '돈 아끼는 약속' 틀을 함께 씀. 1편 끝에서 예고한 '세안할 때 대부분 놓치는 한 가지'를 회수. 1편(금지형)과 틀이 달라 성과 비교가 됨.</dd>
<dt>제목 1안</dt><dd class="big">비싼 앰플 아닙니다, 예민한 피부에 가장 중요한 건 세안 직후입니다</dd>
<dt>제목 2안</dt><dd>화장품 만드는 의사가 말하는 예민 피부 1순위, 앰플이 아니라 세안 후 몇 분</dd>
<dt>썸네일</dt><dd>왼쪽: 비싼 앰플 병들에 빨간 X / 오른쪽: 세안 직후 물기 있는 얼굴(한국인) / 위 따옴표 "앰플보다 이게 먼저" / 아래 큰 글자 「비싼 앰플 <b>아닙니다</b> / 가장 중요한 건 <b>세안 직후</b>」</dd>
<dt>길이</dt><dd>원고 {n:,}자 → TTS 속도 1.1로 약 2분 20초, 하이라이트·제목·인터뷰를 더해 3분 안팎</dd>
</dl></section>

<h2>흐름</h2>
<table>{flow_html}</table>

<h2>도입부 세 가지 안</h2>
<p class="meta">추천은 A안입니다. 레퍼런스 틀(흔한 정답 부정 + 직함)을 그대로 쓰면서 1편 예고를 회수합니다. B안은 돈 약속이 세지만 "십만 원" 같은 가격이 들어가 확인이 필요합니다. 아래 원고는 A안으로 썼습니다.</p>
{intro_html}

<h2>전체 원고 (B안)</h2>
<button class="copy" id="cp">원고 복사</button>
<div class="script" id="sc">{script_html}</div>

<h2>문장별 설계 이유</h2>
<p class="meta">도입부는 위 세 가지 안에 적었습니다. 장치는 문단마다 한두 개만 쓰고, 나머지 문장은 쉽게 흘러가게 두었습니다.</p>
{body_tables}

<h2>논문 카드 두 장</h2>
<div class="sum"><dl>
<dt>카드 1 문장</dt><dd>"물에 잠깐 담갔다 뺀 피부를 재 본 논문이 있는데요, 피부 속 보습 성분이 줄어들었고, 네 시간이 지나도 촉촉함이 다 돌아오지 않았다고 해요."</dd>
<dt>카드 1 한국어</dt><dd class="big">물에 잠깐 담근 피부<br>보습 성분 <span style="color:var(--acc)">감소</span>, 4시간 뒤에도 촉촉함 회복 안 됨</dd>
<dt>원문</dt><dd>Robinson M, Visscher M, Laruffa A, Wickett R. Natural moisturizing factors (NMF) in the stratum corneum (SC). II. Regeneration of NMF over time after soaking. <i>J Cosmet Sci</i> 2010;61(1):23-9. PMID 20211114<br><span class="meta">"Stratum corneum hydration values ... were depressed 0.5 hours post-soaking and remained low four hours later." 보습 성분(NMF) 자체는 4시간쯤 다시 차올랐고, 촉촉함 수치는 낮은 채였습니다. 원고는 '촉촉함이 다 돌아오지 않았다'로만 씀.</span></dd>
<dt>카드 2 문장</dt><dd>"뜨거운 물에 닿은 피부는 수분이 빠져나가는 양이 두 배 넘게 늘었다는 논문이 있어요."</dd>
<dt>카드 2 한국어</dt><dd class="big">뜨거운 물 뒤 수분 손실<br>25.8 → <span style="color:var(--acc)">58.6</span> (2.3배), 붉은기도 증가</dd>
<dt>원문</dt><dd>Herrero-Fernandez M 외. Impact of Water Exposure and Temperature Changes on Skin Barrier Function. <i>J Clin Med</i> 2022;11(2):298. <a href="https://doi.org/10.3390/jcm11020298">doi:10.3390/jcm11020298</a><br><span class="meta">건강한 성인 50명 손 실험. 뜨거운 물 노출 뒤 경피수분손실 25.75→58.58 g/h/m², 붉은기 249→286. 찬물도 25.75→34.96으로 늘어 '미지근한 물'이 맞습니다. 부위가 손이라 원고에는 '피부'로만 씀.</span></dd>
</dl></div>

<h2>참고한 영상과 데이터</h2>
<div style="overflow-x:auto"><table><tr><th>틀</th><th>참고 제목</th><th>성과</th><th>가져온 곳</th></tr>{ref_html}</table></div>
<p class="meta">출처: Drive 롱폼 레퍼런스 폴더 「2026-12-23_롱폼_아웃라이어_원장님공유_건강·피부_광역」, 본채널 쇼츠 수치(총괄 세션 정리). 주제는 따라 하지 않고 제목·도입 틀만 가져왔습니다.</p>

<h2>확인할 것</h2>
<ul class="note">
<li><b>주황 문장:</b> 원장님 관찰("같은 크림을 써도 언제·어떻게 바르느냐에서 갈린다"), B안 가격("십만 원짜리 앰플"), 보상("따가움이 줄어드는 분들이 많다"), 다음 편 예고(보습제 얼마나). 제가 지어 넣은 문장이라 사실과 맞는지 봐 주세요.</li>
<li><b>쇼츠와 겹침:</b> 쇼츠 K05(세안 꼼꼼히 하지 마세요)·K07(세안 횟수)과 소재가 가깝습니다. 이 편은 세정제·횟수가 아니라 '씻은 뒤 몇 분'만 다뤄 겹치지 않게 했습니다.</li>
<li><b>길이:</b> 1,332자로 1편(1,517자)보다 조금 짧습니다. 1편처럼 3분대로 맞추려면 인터뷰 한 곳을 넣거나 문장 두세 개를 더하면 됩니다.</li>
<li><b>화면:</b> 1편 피드백대로 카드는 적게(10장 안팎), 영상 위주로. 세면대에서 미지근한 물 세안, 수건으로 꾹꾹 누르기, 세면대 앞에서 바로 보습제 바르기, 앰플 따가움 장면을 생성·자료에서 고릅니다. 인터뷰는 '세안 뒤 따가움/당김'이 나아진 환자 말로 한 곳 정도.</li>
</ul>
</main>
<script>{{const b=document.getElementById('cp');b.addEventListener('click',async()=>{{const t=[...document.querySelectorAll('#sc p')].map(p=>p.textContent).join(' ');try{{await navigator.clipboard.writeText(t);b.textContent='복사했습니다'}}catch(e){{b.textContent='복사가 막혀 있어요'}}setTimeout(()=>b.textContent='원고 복사',2000)}})}}</script>
</body></html>'''
open('원고_구성안.html','w').write(doc)
open('원고_A안.txt','w').write(plain+"\n")
print(n)
