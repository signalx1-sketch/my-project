import glob, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
# 사용법: python tools/cards/make_cards.py <출력폴더>
S = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out"
S.mkdir(parents=True, exist_ok=True); (S / "gen").mkdir(exist_ok=True)
OUT = S / "img"; OUT.mkdir(exist_ok=True)
F = HERE / "fonts"

BASE = f"""
<style>
@font-face{{font-family:P;src:url('file://{F}/Pretendard-Regular.woff2');font-weight:400}}
@font-face{{font-family:P;src:url('file://{F}/Pretendard-Bold.woff2');font-weight:700}}
@font-face{{font-family:P;src:url('file://{F}/Pretendard-ExtraBold.woff2');font-weight:800}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1080px;height:1080px;font-family:P,sans-serif;color:#1f2a2e;background:#f6f3ee;position:relative;overflow:hidden}}
.wrap{{padding:0 80px;height:1000px;display:flex;flex-direction:column;justify-content:center}} .wrap>.kicker{{align-self:flex-start}}
.kicker{{display:inline-block;font-size:30px;font-weight:700;color:#fff;background:#2f7d6d;padding:10px 22px;border-radius:40px;letter-spacing:-.5px}}
.kicker.red{{background:#c2453d}}
h1{{font-size:68px;font-weight:800;line-height:1.22;letter-spacing:-2px;margin:34px 0 0}}
h1 em{{font-style:normal;color:#c2453d}}
h1 i{{font-style:normal;color:#2f7d6d}}
.sub{{font-size:34px;color:#5b6569;margin-top:22px;line-height:1.5;letter-spacing:-.5px}}
.foot{{position:absolute;left:80px;right:80px;bottom:54px;font-size:24px;color:#9aa1a3;display:flex;justify-content:space-between}}
</style>"""
FOOT = "<div class='foot'><span>My Skin Doctor · 더마허브 TV</span><span>피부장벽 SOS 신호</span></div>"

CARDS = {}

CARDS["card_01_selfcheck"] = """
<div class=wrap>
<span class=kicker>30초 자가 체크</span>
<h1>손끝으로 뺨을<br><i>가볍게 3번</i> 쓸어보세요</h1>
<div style="margin-top:60px;display:flex;flex-direction:column;gap:26px">
 <div class=row><b>까칠하게</b> 걸리는 곳이 있나요?</div>
 <div class=row><b>따끔</b>하거나 쓰라린가요?</div>
 <div class=row><b>열이 오르는</b> 느낌이 드나요?</div>
</div>
<div class=res>하나라도 해당되면 → <b>피부장벽 점검이 필요한 상태</b></div>
</div>
<style>
.row{font-size:42px;background:#fff;border-radius:22px;padding:30px 36px 30px 100px;position:relative;box-shadow:0 4px 0 #e6e0d6;letter-spacing:-1px}
.row:before{content:'';position:absolute;left:36px;top:50%;width:38px;height:38px;margin-top:-19px;border:4px solid #2f7d6d;border-radius:10px}
.row b{color:#2f7d6d}
.res{margin-top:54px;font-size:38px;letter-spacing:-1px;color:#1f2a2e}
.res b{color:#c2453d}
</style>"""

def bricks(gaps):
    rows = []
    for r in range(4):
        cells = []
        n = 5
        for c in range(n):
            broken = (r, c) in gaps
            cells.append(f"<div class='br{' broken' if broken else ''}'>{'' }</div>")
        rows.append(f"<div class='brow {'off' if r % 2 else ''}'>{''.join(cells)}</div>")
    return "".join(rows)

CARDS["card_02_brick"] = f"""
<div class=wrap>
<span class=kicker>첫 번째 신호 · 보습해도 당긴다</span>
<h1 style="font-size:60px">수분이 <em>모자란</em> 게 아니라<br>수분이 <em>새고</em> 있는 겁니다</h1>
<div class=dia>
 <div class=col>
  <div class=cap>정상 장벽</div>
  <div class=wall>{bricks(set())}</div>
 </div>
 <div class=col>
  <div class=cap style="color:#c2453d">손상된 장벽</div>
  <div class="wall dmg">{bricks({(0,2),(1,1),(1,3),(2,2),(3,0),(3,4)})}
   <div class=drop style="left:40%;top:-8px">💧</div><div class=drop style="left:22%;top:80px">💧</div><div class=drop style="left:64%;top:150px">💧</div>
  </div>
 </div>
</div>
<div class=legend><span><i class=lb></i>각질세포 = 벽돌</span><span><i class=lm></i>지질 = 시멘트</span><span>💧 경표피수분손실</span></div>
</div>
<style>
.dia{{display:flex;gap:56px;margin-top:56px}}
.col{{flex:1}}
.cap{{font-size:34px;font-weight:700;margin-bottom:18px;color:#2f7d6d}}
.wall{{background:#e9d9a6;padding:10px;border-radius:14px;position:relative}}
.wall.dmg{{background:#efe6cc}}
.brow{{display:flex;gap:10px;margin-bottom:10px}}
.brow:last-child{{margin-bottom:0}}
.brow.off{{padding-left:30px}}
.br{{flex:1;height:78px;background:#f4b8a0;border-radius:8px}}
.brow.off .br:last-child{{flex:.4}}
.br.broken{{background:transparent;border:3px dashed #c2453d}}
.drop{{position:absolute;font-size:44px}}
.legend{{margin-top:44px;display:flex;gap:34px;font-size:30px;color:#5b6569}}
.legend i{{display:inline-block;width:28px;height:28px;border-radius:6px;vertical-align:-4px;margin-right:10px}}
.lb{{background:#f4b8a0}} .lm{{background:#e9d9a6}}
</style>"""

CARDS["card_03_sting"] = """
<div class=wrap>
<span class=kicker>두 번째 신호 · 순한 제품도 따갑다</span>
<h1 style="font-size:60px">범인은 제품이 아니라<br><em>뚫린 장벽</em>일 수 있습니다</h1>
<div class=study>여성 298명 따끔거림 연구 결과</div>
<div class=grid>
 <div class="c yes"><div class=t>따끔거림과 관련 <b>있었던 것</b></div><div class=v>경표피수분손실<br><small>(장벽에서 새는 수분)</small></div></div>
 <div class="c no"><div class=t>관련 <b>없었던 것</b></div><div class=v>수분량<br>유분량<br>산도</div></div>
</div>
<div class=note>장벽 보강 크림을 4주간 바르자 <b>따끔거림이 줄었다</b>는 연구도 있습니다</div>
</div>
<style>
.study{margin-top:52px;font-size:32px;font-weight:700;color:#5b6569}
.grid{display:flex;gap:28px;margin-top:22px}
.c{flex:1;border-radius:24px;padding:36px 34px;min-height:290px}
.yes{background:#2f7d6d;color:#fff}
.no{background:#fff;color:#1f2a2e;box-shadow:0 4px 0 #e6e0d6}
.t{font-size:30px;opacity:.9}
.v{font-size:48px;font-weight:800;margin-top:28px;line-height:1.3;letter-spacing:-1.5px}
.v small{font-size:28px;font-weight:400;opacity:.85}
.no .v{color:#9aa1a3;font-size:40px;line-height:1.35}
.note{margin-top:40px;font-size:34px;letter-spacing:-1px;line-height:1.5}
.note b{color:#2f7d6d}
</style>"""

CARDS["card_04_cycle"] = """
<div class=wrap>
<span class="kicker red">세 번째 신호 · 안 발라도 붉고 화끈</span>
<h1 style="font-size:58px">장벽 문제가 <em>염증의 악순환</em>으로<br>넘어간 상태입니다</h1>
<div class=cyc>
 <div class="n a">① 장벽 틈으로<br>수분이 샌다</div>
 <div class="n b">② 각질세포가<br>염증 물질 분비</div>
 <div class="n c">③ 염증이 장벽을<br>다시 망가뜨림</div>
 <div class="n d">④ 망가진 장벽에서<br>수분이 더 샌다</div>
 <div class=ring></div>
 <div class=mid>반복</div>
</div>
</div>
<style>
.cyc{position:relative;width:820px;height:600px;margin:40px auto 0}
.ring{position:absolute;left:210px;top:110px;width:400px;height:380px;border:6px dashed #e3a49e;border-radius:50%}
.mid{position:absolute;left:350px;top:265px;width:120px;text-align:center;font-size:40px;font-weight:800;color:#c2453d}
.n{position:absolute;width:330px;background:#fff;border-radius:22px;padding:26px 20px;text-align:center;font-size:33px;font-weight:700;line-height:1.35;letter-spacing:-1px;box-shadow:0 4px 0 #e6e0d6;z-index:2}
.a{left:245px;top:0}
.b{right:0;top:230px}
.c{left:245px;bottom:0}
.d{left:0;top:230px}
.b,.c{border:3px solid #c2453d}
</style>"""

CARDS["card_05_care"] = """
<div class=wrap>
<span class=kicker>지금 당장 할 수 있는 것</span>
<h1 style="font-size:62px">새는 곳을 막으려면<br><i>구멍 내는 것</i>부터 멈추세요</h1>
<div class=list>
 <div><span>1</span><p>세안은 <b>미지근한 물</b>로 가볍게</p></div>
 <div><span>2</span><p>바르는 제품 <b>가짓수 줄이기</b></p></div>
 <div><span>3</span><p>새 제품은 <b>한 번에 하나씩</b>만</p></div>
 <div><span>4</span><p>각질 제거 · 필링 <b>중단</b></p></div>
</div>
<div class=sm>※ 악화를 막는 단계입니다. 장벽 복구와 염증 조절은 그다음 단계예요.</div>
</div>
<style>
.list{margin-top:56px;display:flex;flex-direction:column;gap:22px}
.list div{font-size:42px;background:#fff;border-radius:22px;padding:28px 34px;display:flex;align-items:center;gap:28px;letter-spacing:-1px;box-shadow:0 4px 0 #e6e0d6}
.list span{flex:none;width:60px;height:60px;border-radius:50%;background:#2f7d6d;color:#fff;font-weight:800;font-size:34px;display:flex;align-items:center;justify-content:center}
.list b{color:#2f7d6d}
.sm{margin-top:36px;font-size:28px;color:#5b6569}
</style>"""

CARDS["card_06_summary"] = """
<div class=wrap>
<span class=kicker>한눈에 정리</span>
<h1 style="font-size:62px">피부장벽이 보내는<br><em>SOS 신호 3가지</em></h1>
<div class=sig>
 <div><em>1</em><p><b>보습해도 금방 당긴다</b><br>→ 수분이 새고 있다</p></div>
 <div><em>2</em><p><b>순한 제품도 따갑다</b><br>→ 장벽이 손상됐다</p></div>
 <div class=hot><em>3</em><p><b>안 발라도 붉고 화끈거린다</b><br>→ 염증이 시작됐다</p></div>
</div>
</div>
<style>
.sig{margin-top:50px;display:flex;flex-direction:column;gap:24px}
.sig div{display:flex;gap:30px;align-items:center;background:#fff;border-radius:24px;padding:30px 36px;box-shadow:0 4px 0 #e6e0d6}
.sig em{font-style:normal;flex:none;width:86px;height:86px;border-radius:20px;background:#2f7d6d;color:#fff;font-size:50px;font-weight:800;display:flex;align-items:center;justify-content:center}
.sig .hot em{background:#c2453d}
.sig .hot{border:3px solid #c2453d}
.sig p{font-size:36px;line-height:1.45;letter-spacing:-1px;color:#5b6569}
.sig p b{color:#1f2a2e;font-size:42px}
</style>"""

# 클라우드 컨테이너에는 /opt/pw-browsers 에 크롬이 있음. PC에서는 playwright install chromium 후 기본값 사용
_c = glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=_c[0]) if _c else p.chromium.launch()
    pg = b.new_page(viewport={"width": 1080, "height": 1080}, device_scale_factor=1)
    for name, body in CARDS.items():
        h = S / "gen" / f"{name}.html"
        h.write_text(f"<!doctype html><html><head><meta charset=utf-8>{BASE}</head><body>{body}{FOOT}</body></html>", encoding="utf-8")
        pg.goto(h.as_uri()); pg.wait_for_timeout(400)
        pg.screenshot(path=str(OUT / f"{name}.png"))
        print("ok", name)
    b.close()
