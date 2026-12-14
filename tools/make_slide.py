"""Build a 1080x1350 carousel slide (no name card): a photo plus one short line of text.
usage: python3 tools/make_slide.py spec.json
spec: {"out":"posts/x-2.jpg","photo":"history/photos/a.jpg","line":"Kort rad","kicker":"GLOBEN, JANUARI"}
- Portrait photo (about 4:5): full bleed through tools/fx.py, text at the bottom over the soft green fade.
- Landscape photo: placed full width in the upper part on bottle green (same film grade), text below it.
Text never goes over the photo's faces: on full-bleed slides keep the line short (it sits in the bottom ~20 %).
"""
import json,sys,os,subprocess,html
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s=json.load(open(sys.argv[1]))
if not s.get('photo'): sys.exit('No photo: owner rule 2026-12-12.')
out=os.path.join(R,s['out']); slug=os.path.splitext(os.path.basename(out))[0]
work=os.path.join(R,'build',slug); os.makedirs(work,exist_ok=True)
src=Image.open(os.path.join(R,s['photo'])).convert('RGB'); w,h=src.size
portrait=w/h<0.9
if portrait:
    # crop to exactly 4:5 before fx.py (it resizes without keeping the aspect)
    tw=min(w,int(h*0.8)); th=int(tw/0.8); l=(w-tw)//2; u=(h-th)//2
    src.crop((l,u,l+tw,u+th)).save(os.path.join(work,'src.jpg'),quality=95)
    subprocess.run(['python3',os.path.join(R,'tools/fx.py'),os.path.join(work,'src.jpg'),os.path.join(work,'bg.jpg')],check=True)
    body='<img class="bg" src="bg.jpg"><div class="fade"></div>'
    ph=0
else:
    import numpy as np
    W=1080; H=int(round(h*W/w))
    a=np.asarray(src.resize((W,H),Image.LANCZOS)).astype(np.float32)/255
    lum=a@np.array([.299,.587,.114]); a=a*0.6+lum[...,None]*0.4; a=0.05+a*0.9
    a=np.clip(a+np.random.default_rng(7).normal(0,0.03,(H,W,1)),0,1)
    Image.fromarray((a*255).astype('uint8')).save(os.path.join(work,'ph.jpg'),quality=94)
    body=f'<img class="ph" src="ph.jpg" style="height:{H}px">'
    ph=H
kick=html.escape(s.get('kicker','')); line=s.get('line','')
t=f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:"Archivo Expanded";font-weight:800;src:url({R}/assets/ArchivoExpanded-ExtraBold.ttf)}}
@font-face{{font-family:"Young Serif";src:url({R}/assets/YoungSerif-Regular.ttf)}}
@font-face{{font-family:"Archivo";font-weight:700;src:url({R}/assets/Archivo-Bold.ttf)}}
*{{margin:0;padding:0;box-sizing:border-box}}
.post{{width:1080px;height:1350px;position:relative;overflow:hidden;background:#1F3A2C;color:#F3F1EB}}
.bg{{position:absolute;inset:0;width:1080px;height:1350px}}
.fade{{position:absolute;left:0;right:0;bottom:0;height:520px;background:linear-gradient(to bottom,rgba(31,58,44,0),rgba(31,58,44,.6) 40%,rgba(31,58,44,.92) 75%,#1F3A2C)}}
.ph{{position:absolute;left:0;top:{s.get('top',150) if ph else 0}px;width:1080px}}
.txt{{position:absolute;left:60px;right:200px;bottom:70px}}
.k{{font:700 18px "Archivo";letter-spacing:.2em;opacity:.85;margin-bottom:18px;border-top:3px solid #F3F1EB;padding-top:18px}}
.l{{font:400 {s.get('size',64)}px/1.02 "Young Serif",serif}}
.flag{{position:absolute;right:60px;bottom:60px;width:104px}}
</style></head><body><section class="post">{body}
<div class="txt"><div class="k">{kick}</div><div class="l">{line}</div></div>
<img class="flag" src="{R}/assets/flag.png"></section></body></html>'''
hp=os.path.join(work,'slide.html'); open(hp,'w').write(t)
png=os.path.join(work,'slide.png')
subprocess.run(['node',os.path.join(R,'tools/render.js'),hp,png],check=True)
os.makedirs(os.path.dirname(out),exist_ok=True)
Image.open(png).convert('RGB').save(out,quality=92,subsampling=0); print(out)
