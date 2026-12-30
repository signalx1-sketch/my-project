import json,re
W=[w for w in json.load(open('../work/words.json')) if w['s']>=1.0]
def idx(word,t): return min((i for i,w in enumerate(W) if re.sub(r'[,.?!]','',w['w'])==word),key=lambda i:abs(W[i]['s']-t))
def ins(word,t,new,f=True,after=False):   # word 앞에 new 넣기
    i=idx(word,t)+after; assert abs(W[i-after]['s']-t)<2.5,(word,W[i]); 
    for k,n in enumerate(new.split()): W.insert(i+k,dict(w=n,s=W[i]['s'],e=W[i]['s'],**({'filler':1} if f else {})))
def rep(word,t,new):
    i=idx(word,t);assert abs(W[i]['s']-t)<2.5,(word,W[i]);W[i]['w']=new
ins('같이',14.5,'어'); rep('보시면',89.9,'보시면은')
ins('후각이',240.8,'어 어')
rep('하면',248.5,'하면은'); ins('사모님이나',250.3,'이제'); ins('사모님이나',250.3,'우리',False); rep('엄마',251.2,'엄마나')
ins('생각을',256.7,'어'); ins('머리카락',263.5,'어')
ins('그리고',323.4,'이제'); ins('그런데',356.5,'이런')
ins('하루에',365,'뭐'); ins('2주',366.2,'뭐')
ins('머리를',396.8,'뭐'); ins('지루성',439.5,'지성 특'); 
ins('얼룩이나',474,'이제'); ins('유분으로',482,'이런',False)
rep('수습할',489.8,'수습해야'); ins('때가',490.3,'할',False)
i=idx('치료',507); ins('치료',507,'저희',False)
i=idx('있으면',349.5) if any(w['w']=='있으면' and 348<w['s']<351 for w in W) else None
if i: W[i]['w']='있으면은'
W[idx('그러니까',305.6)]['filler']=1
for w in W:
    if re.search(r'(는데|인데|거든요|니까|하고|이고|않고|했고|댔고|닦았고|지만|으면|하면|하면은|보면|면은|보시면|이나|때|거나|라든가|아니라|해서|돼서|인지)$',re.sub(r',','',w['w'])): w['clause']=1
json.dump(W,open('wv.json','w'),ensure_ascii=False)
print(' '.join(w['w']+('*' if w.get('filler') else '') for w in W if 245<w['s']<270 or 390<w['s']<412 or 436<w['s']<450 or 480<w['s']<510))
import sys;sys.path.insert(0,'/home/user/my-project')
from autoedit import cuts
W[idx('기름이잖아요',304.5)]['w']='기름이잖아요.'
V=[w for w in W if not w.get('filler')]
for a,b in zip(V,V[1:]):
    if cuts._ends_sentence(a['w']) and not re.search(r'(니까|거기다|갖다|^다|아까|같다)$',a['w']): a['sent']=1
print('문장 끝',[w['w'] for w in V if w.get('sent')])
json.dump(W,open('wv.json','w'),ensure_ascii=False)
