import sys
import numpy as np
from PIL import Image, ImageFilter
W,H=1080,1350
im=Image.open(sys.argv[1]).convert('RGB')
# Cover-crop to 4:5 BEFORE resizing, so the photo is never stretched or squeezed (owner 2026-12-15: "skev").
# Optional argv[3], argv[4]: focus point as fractions of the source (x, y), e.g. the player's face; default centre.
fx=float(sys.argv[3]) if len(sys.argv)>3 else 0.5; fy=float(sys.argv[4]) if len(sys.argv)>4 else 0.5
sw,sh0=im.size
if sw/sh0>W/H: cw,ch=round(sh0*W/H),sh0
else: cw,ch=sw,round(sw*H/W)
l=min(max(round(fx*sw-cw/2),0),sw-cw); u=min(max(round(fy*sh0-ch/2),0),sh0-ch)
im=im.crop((l,u,l+cw,u+ch)).resize((W,H),Image.LANCZOS)
a=np.asarray(im).astype(np.float32)/255
# film grade: desaturate partly, lift blacks, green shadows, warm highlights
lum=a@np.array([.299,.587,.114])
a=a*0.55+lum[...,None]*0.45
a=0.06+a*0.9
sh=(1-lum)[...,None]**2; hi=lum[...,None]**2
a+=sh*np.array([-0.02,0.02,0.0])+hi*np.array([0.03,0.015,-0.02])
a=np.clip(a,0,1)
img=Image.fromarray((a*255).astype(np.uint8))
# zoom blur toward edges: blend scaled copies, mask by radial distance
cx,cy=W*0.48,H*0.38
acc=np.zeros((H,W,3),np.float32);n=0
for s in np.linspace(1.0,1.06,9):
    w2,h2=int(W*s),int(H*s); t=img.resize((w2,h2),Image.BILINEAR)
    l=int(cx*s-cx); u=int(cy*s-cy); acc+=np.asarray(t.crop((l,u,l+W,u+H))).astype(np.float32); n+=1
zb=acc/n
yy,xx=np.mgrid[0:H,0:W]; d=np.sqrt(((xx-cx)/W)**2+((yy-cy)/H)**2)
m=np.clip((d-0.22)/0.35,0,1)[...,None]
base=np.asarray(img).astype(np.float32)
out=base*(1-m)+zb*m
# chroma split ~1% radial: R scaled out, B scaled in, also only toward edges
def sc(ch,s):
    c=Image.fromarray(ch.astype(np.uint8)); w2,h2=int(W*s),int(H*s); c=c.resize((w2,h2),Image.BILINEAR)
    l=int(cx*s-cx);u=int(cy*s-cy); return np.asarray(c.crop((l,u,l+W,u+H))).astype(np.float32)
r=sc(out[...,0],1.008); b=sc(out[...,2],1.003)  # both >=1: never sample outside the frame (that caused a gold edge)
mm=np.clip(d/0.4,0,1)
out[...,0]=out[...,0]*(1-mm)+r*mm; out[...,2]=out[...,2]*(1-mm)+b*mm
# vignette + darken top for name legibility
v=1-0.45*np.clip((d-0.3)/0.5,0,1)
top=1-0.35*np.clip((520-yy)/520,0,1)
bot=1-0.35*np.clip((yy-1100)/250,0,1)
lift=1+0.14*np.clip(1-d/0.38,0,1)  # lighten the centre so the subject stands out
out*=(v*top*bot*lift)[...,None]
# grain
rng=np.random.default_rng(7); g=rng.normal(0,9,(H,W,1))
out=np.clip(out+g,0,255)
Image.fromarray(out.astype(np.uint8)).save(sys.argv[2],quality=94)
