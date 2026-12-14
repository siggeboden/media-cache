"""Make a 9:16 teaser Story VIDEO for a new feed post. It reveals only the post type, never who/what.
usage: python3 tools/make_story.py <TYPE> <out.mp4> [post_image.jpg]
With a post image: it becomes a heavily blurred, green-toned background (mood only, nobody recognisable).
TYPE e.g. RYKTE, KLART, "JUST DENNA DAG", "VECKANS RYKTEN".
Output: 1080x1920 H.264 MP4, 6 s, with the animated "EXTRA, EXTRA!" megaphone (assets/extra-vit.gif).
"""
import sys,os,subprocess,tempfile
import numpy as np
from PIL import Image,ImageDraw,ImageFont
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
typ=sys.argv[1].upper(); out=sys.argv[2]; photo=sys.argv[3] if len(sys.argv)>3 else None
W,H=1080,1920; CH=(243,241,235)
yy,xx=np.mgrid[0:H,0:W]
d=np.sqrt(((xx-W/2)/W)**2+((yy-H*0.42)/H)**2)
base=np.array([31,58,44],np.float32)*(1.12-0.45*np.clip(d-0.12,0,1))[...,None]
base+=np.random.default_rng(3).normal(0,6,(H,W,1))
im=Image.fromarray(np.clip(base,0,255).astype('uint8'))
if photo:
    from PIL import ImageFilter
    ph=Image.open(photo).convert('L'); ph=ph.crop((0,int(ph.height*0.11),ph.width,int(ph.height*0.58)))  # skip tag and name text
    r=max(W/ph.width,H/ph.height)
    ph=ph.resize((int(ph.width*r)+1,int(ph.height*r)+1)); x=(ph.width-W)//2; ph=ph.crop((x,0,x+W,H)).filter(ImageFilter.GaussianBlur(18))
    l=np.asarray(ph).astype(np.float32)[...,None]/255
    tint=np.clip(np.array([31,58,44],np.float32)*0.6+l*np.array([150,170,155],np.float32),0,255)
    im=Image.fromarray(np.clip(np.asarray(im).astype(np.float32)*0.25+tint*0.75,0,255).astype('uint8'))
dr=ImageDraw.Draw(im)
size=200 if len(typ)<=6 else 150 if len(typ)<=9 else 116
f=ImageFont.truetype(os.path.join(R,'assets/YoungSerif-Regular.ttf'),size)
words=typ.split(' ') if len(typ)>9 else [typ]
y=1180
for w in words:
    tw=dr.textlength(w,font=f); dr.text(((W-tw)/2,y),w,font=f,fill=CH); y+=int(size*1.1)
s=ImageFont.truetype(os.path.join(R,'assets/ArchivoExpanded-ExtraBold.ttf'),40)
t='NYTT I FLÖDET'; tw=dr.textlength(t,font=s)
y+=40; dr.line([(W/2-200,y),(W/2+200,y)],fill=CH,width=3)
dr.text(((W-tw)/2,y+40),t,font=s,fill=CH)
fl=Image.open(os.path.join(R,'assets/flag.png')).convert('RGBA'); fl.thumbnail((120,150))
im.paste(fl,(W-100-fl.width,H-300-fl.height),fl)
tmp=tempfile.mkdtemp(); bg=os.path.join(tmp,'bg.png'); im.save(bg)
subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-t','6','-i',bg,
 '-ignore_loop','0','-i',os.path.join(R,'assets/extra-vit.gif'),
 '-f','lavfi','-t','6','-i','anullsrc=r=44100:cl=stereo',
 '-filter_complex','[1:v]scale=960:-1,format=rgba[ov];[0:v][ov]overlay=60:300:shortest=1,fps=30,format=yuv420p[v]',
 '-map','[v]','-map','2:a','-t','6','-c:v','libx264','-profile:v','high','-crf','20','-movflags','+faststart',
 '-c:a','aac','-b:a','128k',out],check=True)
print(out)
