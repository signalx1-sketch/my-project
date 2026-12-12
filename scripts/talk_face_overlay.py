import json,subprocess,sys,re
W='/home/user/work_hwan/work/'
tl=json.load(open(W+'timeline.json'))
OFF=8.333
def ts(s):
    h,m,x=s.split(':');return int(h)*3600+int(m)*60+float(x)
def fmt(t):
    t=max(t,0);h=int(t//3600);m=int(t%3600//60);s=t%60;return f"{h}:{m:02d}:{s:05.2f}"
def make(name,v7start,L):
    m0=v7start-OFF; m1=m0+L
    parts=[]
    for x in tl:
        if x['kind']=='hook': continue
        d=(x['src_end']-x['src_start'])/x['speed']; a=x['out_start']; b=a+d
        lo,hi=max(a,m0),min(b,m1)
        if hi-lo>0.02:
            s=x['src_start']+(lo-a)*x['speed']; parts.append((s,(hi-lo)*x['speed'],x['speed']))
    print(name,parts)
    # ass: keep Cap + Logo, shift
    out=[]
    for l in open(W+'subs.ass'):
        if l.startswith('Dialogue:'):
            f=l.split(',',9)
            if f[3] not in('Cap','Logo'): continue
            a,b=ts(f[1])-m0,ts(f[2])-m0
            if b<=0 or a>=L: continue
            f[1],f[2]=fmt(a),fmt(b); l=','.join(f)
        out.append(l)
    open(name+'.ass','w').write(''.join(out))
    ins=[];fc=[]
    for i,(s,d,sp) in enumerate(parts):
        ins+=['-ss',f'{s:.3f}','-t',f'{d:.3f}','-i',W+'beauty_face_max_b5g11a215.mp4']
        fc.append(f'[{i}:v]setpts=(PTS-STARTPTS)/{sp},fps=60[v{i}]')
    fc.append(''.join(f'[v{i}]' for i in range(len(parts)))+f'concat=n={len(parts)}:v=1:a=0,trim=0:{L},setpts=PTS-STARTPTS,subtitles={name}.ass:fontsdir=/home/user/my-project/assets/fonts[o]')
    subprocess.run(['ffmpeg','-v','error','-y',*ins,'-filter_complex',';'.join(fc),'-map','[o]','-c:v','libx264','-crf','18','-preset','fast',name+'_face.mp4'],check=True)
for n,st,L in [('d1',108.62,4.0),('d2',151.13,3.7),('d3',367.62,3.5)]: make(n,st,L)
