"""python teks.py framedir outdir : perbesar ke 1080x1920 + teks per 1-3 kata"""
import json,sys,os,glob
from PIL import Image,ImageDraw,ImageFont
C=[]
for a,b,s in json.load(open('t.json')):
    w=s.split();g=[];c=[]
    for x in w:
        c.append(x)
        if len(c)==3 or len(' '.join(c))>=13 or x[-1] in '.,?!':g.append(' '.join(c));c=[]
    if c:g.append(' '.join(c))
    L=[len(x)+2.5+(4 if x[-1] in '.,' else 0) for x in g];t=a
    for x,l in zip(g,L):d=(b-a)*l/sum(L);C.append((t,t+d,x.strip('.,')));t+=d
F=ImageFont.truetype('Poppins-ExtraBold.ttf',84);os.makedirs(sys.argv[2],exist_ok=True)
for p in sorted(glob.glob(sys.argv[1]+'/*.jpg')):
    f=int(os.path.basename(p)[:5]);t=f/24;im=Image.open(p).resize((1080,1920),Image.LANCZOS);d=ImageDraw.Draw(im)
    for a,b,x in C:
        if a-.02<=t<b:d.text((540,1370),x,font=F,fill='white',anchor='mm',stroke_width=9,stroke_fill=(12,12,14))
    if t>39.6:im=Image.blend(im,Image.new('RGB',im.size),min(1,(t-39.6)/.4)*.9)
    im.save(f'{sys.argv[2]}/{f:05d}.jpg',quality=95)
