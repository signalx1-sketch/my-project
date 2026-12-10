"""마지막 문장 단어별 높이(반음, 그 생성본 중앙값 기준)·길이: python story_anim/last_words.py data/story/<이름>/takes_*/take*.mp3
질문("~나요?")에서 올라갔다가 "보내 주세요"까지 차근차근 내려와야 자연스러움. "영상·보내·주세요"가 같은 높이면 기계처럼 들림 (2026-12-10 화분 편)."""
import json,sys,librosa,numpy as np
for f in sys.argv[1:]:
    a=json.load(open(f.replace('.mp3','.json'))); ch,st,en=a['characters'],a['character_start_times_seconds'],a['character_end_times_seconds']
    txt=''.join(ch).rstrip(); i0=txt.rindex('\n')+1
    y,sr=librosa.load(f,sr=22050); f0=librosa.yin(y,fmin=80,fmax=320,sr=sr,frame_length=1024,hop_length=256)
    rms=librosa.feature.rms(y=y,frame_length=1024,hop_length=256)[0][:len(f0)]; t=librosa.times_like(f0,sr=sr,hop_length=256)
    ok=rms>np.percentile(rms,40); med=np.median(f0[ok])
    out=[];j=i0
    for w in txt[i0:].split(' '):
        a0,b0=st[j],en[j+len(w)-1]; m=(t>=a0)&(t<b0)&ok
        out.append(f"{w}{12*np.log2(np.median(f0[m])/med):+.0f}({b0-a0:.2f}s)" if m.any() else w)
        j+=len(w)+1
    gap=st[i0]-en[i0-2]
    print(f.split('/')[-2][-1]+f.split('/')[-1][4], ' '.join(out))
