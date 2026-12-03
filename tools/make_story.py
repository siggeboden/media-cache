"""Make a 1080x1920 Story version of a feed post image.
usage: python3 tools/make_story.py posts/<slug>.jpg [label]   -> posts/<slug>-story.jpg
label defaults to "NYTT INLÄGG". Chalk on bottle green, soft gradient, grain.
"""
import sys,os
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src=sys.argv[1]; label=sys.argv[2] if len(sys.argv)>2 else 'NYTT INLÄGG'
out=src[:-4]+'-story.jpg'
W,H=1080,1920; CH=(243,241,235)
yy,xx=np.mgrid[0:H,0:W]
d=np.sqrt(((xx-W/2)/W)**2+((yy-H*0.45)/H)**2)
base=np.array([31,58,44],np.float32)*(1.1-0.4*np.clip(d-0.15,0,1))[...,None]
base+=np.random.default_rng(3).normal(0,6,(H,W,1))
im=Image.fromarray(np.clip(base,0,255).astype('uint8'))
post=Image.open(src).convert('RGB').resize((880,1100),Image.LANCZOS)
sh=Image.new('L',(W,H),0); ImageDraw.Draw(sh).rectangle([100,330,980,1430],fill=150)
sh=sh.filter(ImageFilter.GaussianBlur(28))
im=Image.composite(Image.new('RGB',(W,H),(8,18,12)),im,sh)
im.paste(post,(100,310))
dr=ImageDraw.Draw(im)
f=ImageFont.truetype(os.path.join(R,'assets/ArchivoExpanded-ExtraBold.ttf'),40)
tw=dr.textlength(label,font=f); x=100
dr.rectangle([x,170,x+tw+48,240],fill=CH); dr.text((x+24,182),label,font=f,fill=(31,58,44))
g=ImageFont.truetype(os.path.join(R,'assets/YoungSerif-Regular.ttf'),64)
dr.text((100,1500),'Läs mer i flödet',font=g,fill=CH)
s=ImageFont.truetype(os.path.join(R,'assets/Archivo-Medium.ttf'),34)
dr.text((100,1595),'Tryck på profilen och kolla senaste inlägget.',font=s,fill=(200,206,200))
im.save(out,quality=92,subsampling=0); print(out)
