""""Just denna dag" history slide (own look, not the Klart/Rykte card): bottle-green page, the photo or video set
inside a thin chalk frame like an archive print, the date big in a vertical column on the right, title below.
usage: python3 tools/make_history.py spec.json
spec: {"out":"history/posts/x-1.jpg" (or .mp4 for video),
       "photo":"history/photos/a.jpg"  OR  "video":"history/photos/clip.mp4",
       "day":"8 januari","year":"2003","title":"Östlund<br>hälsar på","line":"short line (optional)",
       "facts":[["PLATS","Globen"],["MOT","AIK"]] (optional), "focus_y":0.5}
DEFAULT (owner picked "A", 2026-12-22): portrait photos run full-bleed (grain + green tone, soft green gradient behind the
title, small kicker top-left, gold date line above the title, roddflagga bottom-right); optional "part":"DEL 1 AV 3" adds a
series marker top-right (omit for none). Spec "layout":"frame" forces the old framed look. Video and landscape media keep
the framed look below.
Framed look: portrait media (taller than wide) get the 4:5 frame on the left with the vertical date column; landscape media get
a full-width frame. Text is never over the photo. Video: H.264/AAC 1080x1350, keeps the original sound.
"""
import json,sys,os,subprocess,html,tempfile
import numpy as np
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s=json.load(open(sys.argv[1])); out=os.path.join(R,s['out'])
slug=os.path.splitext(os.path.basename(out))[0]; work=os.path.join(R,'build',slug); os.makedirs(work,exist_ok=True)
vid=s.get('video'); src=os.path.join(R,s.get('video') or s['photo'])
if vid:
    fr=os.path.join(work,'probe.png')
    subprocess.run(['ffmpeg','-v','error','-y','-ss','1','-i',src,'-frames:v','1',fr],check=True); w,h=Image.open(fr).size
else:
    w,h=Image.open(src).size
portrait=h>w
full=(not vid) and portrait and s.get('layout')!='frame'
cream=s.get('look')=='cream'
if full:
    from PIL import ImageFilter
    im=Image.open(src).convert('RGB'); sc=1080/w if h/w*1080>=1350 else 1350/h
    im=im.resize((int(w*sc+.5),int(h*sc+.5)),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2,60,2))
    l=(im.width-1080)//2; u=int((im.height-1350)*s.get('focus_y',0.0)); im=im.crop((l,u,l+1080,u+1350))
    a=np.asarray(im).astype(np.float32)/255; lum=a@np.array([.299,.587,.114])
    if cream:  # light look: duotone from dark green-ink to cream
        lo=np.array([.12,.17,.14],np.float32); hi=np.array([.957,.937,.886],np.float32)
        a=lo+(hi-lo)*np.clip(lum[...,None]*1.08,0,1)
    else:
        a=a*0.35+lum[...,None]*0.65; a=0.05+a*0.92; a[...,0]*=.97; a[...,2]*=.97
    a=np.clip(a+np.random.default_rng(3).normal(0,0.035,(1350,1080,1)),0,1)
    Image.fromarray((a*255).astype('uint8')).save(os.path.join(work,'full.jpg'),quality=95)
    FG,BG,BG2,DT=('#1F3A2C','244,239,226','#F4EFE2','#8A6F3A') if cream else ('#F3F1EB','31,58,44','#1F3A2C','#A8894B')
    flag='flag-gron.png' if cream else 'flag.png'
    if cream:
        from PIL import Image as _I; _f=np.asarray(_I.open(os.path.join(R,'assets/flag.png')).convert('RGBA')).copy(); _f[...,:3]=(31,58,44); _I.fromarray(_f).save(os.path.join(R,'assets/flag-gron.png'))
    e=html.escape; title=s.get('title',''); line=s.get('line','')
    datel=e(s['day'])+(' '+e(s['year']) if s.get('year') else '')
    facts=' · '.join(f'{e(k)} {e(v)}' for k,v in s.get('facts',[]))
    part=f'<div class="k br" style="right:60px;top:60px">{e(s["part"])}</div>' if s.get('part') else ''
    t=f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:"AX";font-weight:800;src:url({R}/assets/ArchivoExpanded-ExtraBold.ttf)}}
@font-face{{font-family:"YS";src:url({R}/assets/YoungSerif-Regular.ttf)}}
@font-face{{font-family:"AR";font-weight:700;src:url({R}/assets/Archivo-Bold.ttf)}}
*{{margin:0;padding:0;box-sizing:border-box}}
.p{{width:1080px;height:1350px;position:relative;overflow:hidden;background:{BG2};color:{FG}}}
.k{{font:800 24px "AX";letter-spacing:.14em;position:absolute}} .br{{color:{DT}}}
.g1{{position:absolute;left:0;right:0;bottom:0;height:{s.get('grad',760)}px;background:linear-gradient(to top,{BG2} 8%,rgba({BG},.85) 40%,rgba({BG},0))}}
.g2{{position:absolute;left:0;right:0;top:0;height:220px;background:linear-gradient(to bottom,rgba({BG},.8),rgba({BG},0))}}
.t{{position:absolute;left:60px;right:200px;bottom:75px;font:400 {s.get('size',104)}px/1 "YS"}}
.t small{{display:block;font:700 30px/1.25 "AR";margin-top:16px;opacity:.92}}
.d{{position:absolute;left:60px;text-transform:uppercase;font:800 30px "AX";letter-spacing:.14em;color:{DT}}}
.f{{position:absolute;left:60px;font:700 24px "AR";letter-spacing:.06em;opacity:.9}}
.flag{{position:absolute;right:60px;bottom:70px;width:84px}}
</style></head><body><section class="p"><img src="full.jpg" style="position:absolute;inset:0;width:1080px;height:1350px"><div class="g1"></div><div class="g2"></div>
<div class="k" style="left:60px;top:60px">JUST DENNA DAG</div>{part}
<div class="d" id="d">{datel}</div>{f'<div class="f" id="f">{facts}</div>' if facts else ''}
<div class="t" id="t">{title}{f"<small>{e(line)}</small>" if line else ""}</div>
<img class="flag" src="{R}/assets/{flag}">
<script>const t=document.getElementById('t'),b=t.getBoundingClientRect().top;let y=b-24;
const f=document.getElementById('f');if(f){{f.style.top=(y-30)+'px';y-=44}}
document.getElementById('d').style.top=(y-34)+'px'</script></section></body></html>'''
    hp=os.path.join(work,'h.html'); open(hp,'w').write(t); png=os.path.join(work,'h.png')
    subprocess.run(['node',os.path.join(R,'tools/render.js'),hp,png],check=True)
    os.makedirs(os.path.dirname(out),exist_ok=True)
    try:
        sys.path.insert(0,os.path.join(R,'tools')); import aspect; aspect.save_jpeg(Image.open(png),out)
    except ImportError:
        Image.open(png).convert('RGB').save(out,quality=92,subsampling=0)
    print(out); sys.exit(0)
if portrait: bx,by,bw,bh=60,170,656,820
else: bx,by,bw=60,190,960; bh=int(round(bw*min(h/w,0.8)))
def grade(im):
    a=np.asarray(im).astype(np.float32)/255; lum=a@np.array([.299,.587,.114])
    a=a*0.62+lum[...,None]*0.38; a=0.04+a*0.92
    a=np.clip(a+np.random.default_rng(3).normal(0,0.025,(a.shape[0],a.shape[1],1)),0,1)
    return Image.fromarray((a*255).astype('uint8'))
if not vid:
    im=Image.open(src).convert('RGB'); sc=max(bw/w,bh/h); im=im.resize((int(w*sc+.5),int(h*sc+.5)),Image.LANCZOS)
    l=(im.width-bw)//2; u=int((im.height-bh)*s.get('focus_y',0.5)); grade(im.crop((l,u,l+bw,u+bh))).save(os.path.join(work,'ph.jpg'),quality=94)
    media=f'<img class="m" src="ph.jpg">'
else:
    media='<div class="m"></div>'
e=html.escape
facts=''.join(f'<div><small>{e(k)}</small>{e(v)}</div>' for k,v in s.get('facts',[]))
side=(f'<div class="side"><span class="d">{e(s["day"])}</span><span class="y">{e(s["year"])}</span></div>' if portrait
      else f'<div class="date"><span class="d">{e(s["day"])}</span> <span class="y">{e(s.get("year",""))}</span></div>')
title=s.get('title',''); line=s.get('line','')
t=f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:"AX";font-weight:800;src:url({R}/assets/ArchivoExpanded-ExtraBold.ttf)}}
@font-face{{font-family:"YS";src:url({R}/assets/YoungSerif-Regular.ttf)}}
@font-face{{font-family:"AR";font-weight:700;src:url({R}/assets/Archivo-Bold.ttf)}}
*{{margin:0;padding:0;box-sizing:border-box}}
.p{{width:1080px;height:1350px;position:relative;overflow:hidden;background:#1F3A2C;color:#F3F1EB}}
.kick{{position:absolute;left:60px;top:66px;font:800 26px "AX";letter-spacing:.14em}}
.kick:after{{content:"";display:inline-block;width:120px;height:2px;background:#A8894B;margin-left:22px;vertical-align:middle}}
.frame{{position:absolute;left:{bx-14}px;top:{by-14}px;width:{bw+28}px;height:{bh+28}px;border:2px solid #F3F1EB}}
.m{{position:absolute;left:{bx}px;top:{by}px;width:{bw}px;height:{bh}px;display:block;background:#000}}
.side{{position:absolute;left:{bx+bw+40}px;right:40px;top:{by-14}px;height:{bh+28}px;display:flex;flex-direction:column;align-items:center;justify-content:space-between}}
.side span{{writing-mode:vertical-rl;transform:rotate(180deg);white-space:nowrap}}
.side .d{{font:400 120px/1 "YS"}} .side .y{{font:800 84px/1 "AX";color:#A8894B}}
.date{{position:absolute;left:60px;right:60px;top:{by+bh+44}px;white-space:nowrap}} .date .d{{font:400 76px/1 "YS"}} .date .y{{font:800 56px/1 "AX";color:#A8894B;margin-left:18px}}
.t{{position:absolute;left:60px;right:200px;bottom:{'150' if facts else '70'}px;font:400 {s.get('size',72)}px/1 "YS"}}
.t small{{display:block;font:700 30px/1.25 "AR";margin-top:16px;opacity:.92}}
.f{{position:absolute;left:60px;right:200px;bottom:60px;display:flex;gap:60px;border-top:2px solid #F3F1EB;padding-top:14px}}
.f div{{font:700 30px "AR"}} .f small{{display:block;font:700 15px "AR";letter-spacing:.2em;opacity:.8;margin-bottom:6px}}
.flag{{position:absolute;right:60px;bottom:60px;width:96px}}
</style></head><body><section class="p"><div class="kick">JUST DENNA DAG</div><div class="frame"></div>{media}{side}
<div class="t">{title}{f"<small>{e(line)}</small>" if line else ""}</div>{f'<div class="f">{facts}</div>' if facts else ''}
<img class="flag" src="{R}/assets/flag.png"></section></body></html>'''
hp=os.path.join(work,'h.html'); open(hp,'w').write(t); png=os.path.join(work,'h.png')
subprocess.run(['node',os.path.join(R,'tools/render.js'),hp,png],check=True)
os.makedirs(os.path.dirname(out),exist_ok=True)
if not vid:
    try:  # aspect guard (tools/aspect.py, PR #9): ASPECT-OK stamp, which ig_publish.py requires before uploading
        sys.path.insert(0,os.path.join(R,'tools')); import aspect; aspect.save_jpeg(Image.open(png),out)
    except ImportError:  # guard not merged yet: plain save as before
        Image.open(png).convert('RGB').save(out,quality=92,subsampling=0)
else:
    fc=(f'[1:v]scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},fps=30,'
        f'eq=saturation=0.7:contrast=1.05[v];[0:v][v]overlay={bx}:{by},format=yuv420p[o]')
    subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',png,'-i',src,'-filter_complex',fc,'-map','[o]','-map','1:a?',
        '-c:v','libx264','-profile:v','high','-crf','23','-r','30','-preset','medium','-c:a','aac','-b:a','128k','-ar','44100',
        '-shortest','-movflags','+faststart',out],check=True)
print(out)
