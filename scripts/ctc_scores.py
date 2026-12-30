"""한국어 음절 CTC 점수(20ms 간격)를 뽑는다: ctc_scores.py 소리16k.wav 폴더 → 폴더/ctc.npy, vocab.json (pip install transformers)"""
import json,sys,wave,numpy as np,torch
from transformers import Wav2Vec2ForCTC,Wav2Vec2Processor
torch.set_num_threads(2); N='kresnik/wav2vec2-large-xlsr-korean'
p=Wav2Vec2Processor.from_pretrained(N);m=Wav2Vec2ForCTC.from_pretrained(N).eval()
x=np.frombuffer(wave.open(sys.argv[1]).readframes(10**9),np.int16).astype('float32')/32768
L=len(x)//320;out=[]
step=20*50;pad=2*50
with torch.inference_mode():
    for s in range(0,L,step):
        a=max(0,s-pad);b=min(L,s+step+pad)
        y=x[a*320:b*320];y=(y-y.mean())/(y.std()+1e-7)
        g=torch.log_softmax(m(torch.tensor(y)[None]).logits[0],-1).numpy()
        g=np.pad(g,((0,max(0,b-a-len(g))),(0,0)),mode='edge')
        out.append(g[s-a:min(L,s+step)-a])
g=np.concatenate(out);np.save(sys.argv[2]+'/ctc.npy',g.astype('float16'));json.dump(p.tokenizer.get_vocab(),open(sys.argv[2]+'/vocab.json','w'),ensure_ascii=False)
i=g.argmax(1);v={k:t for t,k in p.tokenizer.get_vocab().items()};pr=None;s=''
for n,k in enumerate(i):
    if k!=pr and v[k] not in('[PAD]','<pad>'): s+=v[k]
    pr=k
print(g.shape,p.tokenizer.pad_token_id,s[:1500])
