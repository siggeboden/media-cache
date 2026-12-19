"""Quote card (CITAT): photo on top, quote on soft green fade below. Text never over the face.
usage: python3 tools/make_quote.py spec.json  -> posts/<slug>.jpg
spec: {"slug","photo","quote","who","role","photo_h":760, "focus_x":0.5, "focus_y":0.5}
"""
import sys,os,json,subprocess,tempfile
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import aspect
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s=json.load(open(sys.argv[1])); W,H=1080,1350; PH=s.get('photo_h',760); G=(31,58,44); CH=(243,241,235)
p=aspect.cover(Image.open(s['photo']).convert('RGB'),W,PH,s.get('focus_x',0.5),s.get('focus_y',0.5),what=s['photo'])  # never stretched (old code stretched narrow photos)
can=Image.new('RGB',(W,H),G); can.paste(p,(0,0))
t=tempfile.mkdtemp(); a=os.path.join(t,'a.jpg'); b=os.path.join(t,'b.jpg'); can.save(a,quality=95)
subprocess.run(['python3',os.path.join(R,'tools/fx.py'),a,b],check=True)
im=np.asarray(Image.open(b).convert('RGB')).astype(np.float32)
y=np.arange(H)[:,None,None]; f0=PH-300
m=np.clip((y-f0)/(PH-f0),0,1)**1.4
im=im*(1-m)+np.array(G,np.float32)*m
im+=np.random.default_rng(5).normal(0,5,(H,W,1))*m
img=Image.fromarray(np.clip(im,0,255).astype('uint8')); d=ImageDraw.Draw(img)
tag=ImageFont.truetype(os.path.join(R,'assets/ArchivoExpanded-ExtraBold.ttf'),30)
tx='CITAT'; tw=d.textlength(tx,font=tag); d.rectangle([60,60,60+tw+40,116],fill=CH); d.text((80,70),tx,font=tag,fill=G)
q=ImageFont.truetype(os.path.join(R,'assets/YoungSerif-Regular.ttf'),s.get('size',58))
words=('”'+s['quote']+'”').split(); lines=[]; cur=''
for w in words:
    if d.textlength(cur+' '+w,font=q)>W-200 and cur: lines.append(cur); cur=w
    else: cur=(cur+' '+w).strip()
lines.append(cur)
lh=int(q.size*1.22); ytxt=H-150-lh*len(lines)-90
for i,l in enumerate(lines): d.text((60,ytxt+i*lh),l,font=q,fill=CH)
yl=ytxt+lh*len(lines)+30; d.line([(60,yl),(W-200,yl)],fill=CH,width=3)
n=ImageFont.truetype(os.path.join(R,'assets/Archivo-Bold.ttf'),34); r=ImageFont.truetype(os.path.join(R,'assets/Archivo-Medium.ttf'),28)
d.text((60,yl+28),s['who'],font=n,fill=CH); d.text((60,yl+72),s.get('role',''),font=r,fill=(200,206,200))
fl=Image.open(os.path.join(R,'assets/flag.png')).convert('RGBA'); fl.thumbnail((100,135))
img.paste(fl,(W-60-fl.width,H-60-fl.height),fl)
out=os.path.join(R,'posts',s['slug']+'.jpg'); aspect.save_jpeg(img,out); print(out)
