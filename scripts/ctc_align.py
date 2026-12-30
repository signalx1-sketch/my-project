"""받아쓰기(words.json: w, s, 군말은 filler=1, 문장 끝 sent=1, 절 끝 clause=1)를 음절 시각에 맞춘다: ctc_align.py words.json 결과.json [ctc.npy 있는 폴더]"""
import json,re,sys,os,numpy as np
os.chdir(sys.argv[3]) if len(sys.argv)>3 else None
g=np.load('ctc.npy').astype('float32');V=json.load(open('vocab.json'));pad=V.get('[PAD]',V.get('<pad>'))
W=json.load(open(sys.argv[1]));W=[w for w in W if w['s']>=1.0]
star=np.delete(g,pad,1).max(1)
NUM={'0':'영','1':'일','2':'이','3':'삼','4':'사','5':'오','6':'육'}
E=[];S=[]   # 상태: emission, (word,syl) ; 짝수=blank 홀수=글자
sp=V.get('|',V.get(' '))
gap=np.maximum(g[:,pad],star-2.5)
if sp is not None: gap=np.maximum(gap,g[:,sp])
E.append(gap);S.append(None)
for i,w in enumerate(W):
    t=re.sub(r'[^가-힣0-9a-zA-Z]','',w['w'])
    if t[:1]=='3' : t='세'+t[1:]
    if t[:1]=='4': t='네'+t[1:]
    if t[:1]=='2': t='이'+t[1:]
    for k,c in enumerate(t):
        c=NUM.get(c,c)
        E.append(g[:,V[c]] if c in V else star-1.5);S.append((i,k))
        E.append(g[:,pad]);S.append(None)
    E[-1]=gap
E=np.stack(E,1);T,N=E.shape;odd=np.array([s is not None for s in S])
D=np.full(N,-1e9,'float32');D[0]=E[0,0];D[1]=E[0,1];B=np.zeros((T,N),'int8')
for t in range(1,T):
    c0=D;c1=np.r_[-1e9,D[:-1]];c2=np.r_[-1e9,-1e9,D[:-2]].astype('float32');c2=np.where(odd,c2,-1e9)
    M=np.stack([c0,c1,c2]);k=M.argmax(0);B[t]=k;D=M[k,np.arange(N)]+E[t]
n=N-1 if D[N-1]>D[N-2] else N-2;P=np.empty(T,int)
for t in range(T-1,-1,-1): P[t]=n;n-=int(B[t,n])
out=[]
for i,w in enumerate(W): out.append(dict(w=w['w'],old=[w['s'],w['e']],syl=[],**{k:w[k] for k in('filler','clause','sent') if k in w}))
for n in range(N):
    if S[n]:
        f=np.where(P==n)[0];i,k=S[n]
        if len(f): out[i]['syl'].append([round(f[0]*.02,2),round((f[-1]+1)*.02,2),round(float(np.exp(E[f,n].max())),2)])
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False)
bad=[(o['w'],o['old'][0],o['syl'][0][0] if o['syl'] else None,[s[2] for s in o['syl']]) for o in out if not o['syl'] or np.mean([s[2] for s in o['syl']])<.35]
print(len(W),N,'낮은 신뢰',len(bad));print(*bad,sep='\n')
d=[o['syl'][0][0]-o['old'][0] for o in out if o['syl']];print('시각 차 중앙값',np.median(d),'|차|>0.2:',sum(abs(x)>.2 for x in d))

# 받아쓰기에 없는 소리(모델은 글자로 들음)를 앞 낱말의 extra에 적는다: 끄는 말·숨소리로 잘못 자르지 않게
R={v:k for k,v in V.items()};i=g.argmax(1)
o=out
O=[w for w in o if w['syl']]
for w in O:w['extra']=[]
st=np.array([w['syl'][0][0] for w in O]);pr=-1;L=[]
sy=np.array([s[0] for w in O for s in w['syl']]);se=np.array([s[1] for w in O for s in w['syl']])
for n,k in enumerate(i):
    t=n*.02
    if k!=pr and R[k] not in('[PAD]','<pad>','|') and np.exp(g[n,k])>.45 and not ((sy-.045<=t)&(t<=se+.045)).any():
        j=int(np.searchsorted(st,t))-1
        if j>=0:O[j]['extra'].append(round(t,2));L.append((round(t,2),R[k],O[j]['w']))
    pr=k
json.dump(O,open(sys.argv[2],'w'),ensure_ascii=False);print(len(L),L)
