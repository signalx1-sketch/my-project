import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import pathlib; R=str(pathlib.Path(__file__).resolve().parents[2])+'/'
BOLD=R+'assets/fonts/SBAggroM.woff'; HAND=R+'assets/fonts/thumb/NanumPenScript-Regular.ttf'
im=Image.open(R+'deliverables/코메닥_롱폼02/thumb/g1.jpg').convert('RGB').resize((1280,720),Image.LANCZOS)
# bottom shade
sh=Image.new('L',(1280,720),0); d=ImageDraw.Draw(sh)
for y in range(420,720): d.line([(0,y),(1280,y)],fill=int(235*min(1,(y-420)/170)))
im=Image.composite(Image.new('RGB',im.size,(0,0,0)),im,sh)
d=ImageDraw.Draw(im)
# numbered red circles on product groups
def num(cx,cy,n,r=40):
    d.ellipse((cx-r-5,cy-r-5,cx+r+5,cy+r+5),fill='white'); d.ellipse((cx-r,cy-r,cx+r,cy+r),fill='#E8262B')
    f=ImageFont.truetype(BOLD,int(r*1.5)); d.text((cx,cy+2),str(n),font=f,fill='white',anchor='mm')
# top quote
f=ImageFont.truetype(BOLD,50)
q='“비싼 앰플보다 이게 먼저예요”'
d.text((40,40),q,font=f,fill='white',stroke_width=7,stroke_fill='#111')
# bottom lines
S=12
def line(y,parts,size):
    f=ImageFont.truetype(BOLD,size)
    ws=[d.textlength(t,font=f)+(2*round(size*.1) if c.startswith('box') else 0) for t,c in parts]
    x=(1280-sum(ws))/2
    for (t,c),w in zip(parts,ws):
        if c.startswith('box'):
            px,py=round(size*.1),round(size*.07)
            bb=d.textbbox((x+px,y),t,font=f,stroke_width=S)
            d.rectangle((x,bb[1]-py,x+w,bb[3]+py),fill='#E8262B')
            d.text((x+px,y),t,font=f,fill='white',stroke_width=S,stroke_fill='#111')
        else:
            d.text((x,y),t,font=f,fill=c,stroke_width=S,stroke_fill='#111')
        x+=w
line(470,[('대부분 세안하고 ','white'),('이렇게','#FFE600'),(' 닦아요','white')],88)
line(582,[('그래서 ','white'),('더 따가워요','box')],112)
im.save(R+'deliverables/코메닥_롱폼02/썸네일_A.jpg',quality=93)
