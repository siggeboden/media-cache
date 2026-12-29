"""Build a 1080x1350 JPEG post.
usage: python3 tools/make_post.py spec.json
spec: {"slug":"2026-12-03-ojs-rykte","tag":"Rykte"|"Klart","name":"Oscar Johansson<br>Schellhas",
       "position":"Mittfältare","age":31,"third_label":"FRÅN"|"TILL"|"" ,"third":"Tromsø IL"|"",
       "photo":"path/to/source.jpg","position_source":"URL/note, only needed for a specific position"}
Position: only the general words Målvakt/Försvarare/Mittfältare/Anfallare may be written without proof. A specific position
(Vänsterback, Mittback, Ytter, ...) needs "position_source": a source that explicitly names that exact position (never
shown in the post). Never infer it from foot, shirt number or a source that says only "försvarare".
Rules: name sits at the bottom over the soft green gradient, never over the face.
Rykte AND Klart: always "deal" + the club. deal = "In" (coming to Bajen) or "Ut" (leaving Bajen, also a contract
broken off early); shown in the tag ("RYKTE · IN"). third_label "FRÅN" + the other club for In, "TILL" + the other
club for Ut (for a broken contract with no new club yet: "TILL" + "Klubblös"). Klart may use third "Fri transfer".
"""
import json,sys,os,subprocess,html
from PIL import Image
import aspect
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s=json.load(open(sys.argv[1]))
slug=s['slug'];
if s['tag'].lower() in ('rykte','klart') and not (s.get('deal','').lower() in ('in','ut') and s.get('third')):
    sys.exit('Rykte/Klart needs "deal" ("In"/"Ut") and the club (third_label + third), owner rule 2026-12-06');
GENERIC_POS={'målvakt','försvarare','mittfältare','anfallare','forward','back'}
pos=s.get('position','').strip()
if s.get('label1','POSITION').upper()=='POSITION' and pos.lower() not in GENERIC_POS and not str(s.get('position_source','')).strip():
    sys.exit('POSITION GUARD: "%s" is a specific position and needs "position_source" (a note or URL of a source that explicitly '
             'names exactly that position; never shown in the post). No such source: use Målvakt/Försvarare/Mittfältare/Anfallare.'%pos)
if not s.get('photo') and '--allow-text-only' not in sys.argv:
    sys.exit('No photo: owner rule 2026-12-12 says never publish without a real photo. Hold the post and ask for one.')
work=os.path.join(R,'build',slug); os.makedirs(work,exist_ok=True)
bg=os.path.join(work,'bg.jpg')
if s.get('photo'):
    subprocess.run(['python3',os.path.join(R,'tools/fx.py'),s['photo'],bg]+[str(v) for v in s.get('focus',[])],check=True)  # focus: [x,y] fractions
else:
    # No photo available: plain bottle-green card with grain and a soft vignette (text-only Rykte/Klart).
    import numpy as np
    H,W=1350,1080; yy,xx=np.mgrid[0:H,0:W]
    d=np.sqrt(((xx-W/2)/W)**2+((yy-H*0.4)/H)**2)
    base=np.array([31,58,44],np.float32)*(1.08-0.35*np.clip(d-0.2,0,1))[...,None]
    g=np.random.default_rng(7).normal(0,7,(H,W,1))
    Image.fromarray(np.clip(base+g,0,255).astype('uint8')).save(bg,quality=94)
third=''
if s.get('third'):
    third=f"<small>{html.escape(s.get('third_label',''))}</small>{html.escape(s['third'])}"
longest=max(len(x) for x in s['name'].split('<br>'))
size=124 if longest<=12 else 112 if longest<=15 else 96
t=open(os.path.join(R,'templates/post.html')).read()
for k,v in {'BG':'bg.jpg','TAG':html.escape(s['tag']+(' · '+s['deal'] if s.get('deal') else '')),'NAME':s['name'],'NAME_SIZE':str(size),'POSITION':s['position'],'AGE':str(s['age']),'THIRD':third,'L1':html.escape(s.get('label1','POSITION')),'L2':html.escape(s.get('label2','ÅLDER')),'AGE_SUFFIX':s.get('age_suffix',' år')}.items():
    t=t.replace('{{'+k+'}}',v)
t=t.replace('../assets/',os.path.join(R,'assets')+'/')
h=os.path.join(work,'post.html'); open(h,'w').write(t)
png=os.path.join(work,'post.png')
if s.get('photo'): aspect.check(Image.open(bg).size,(1080,1350),'background bg.jpg')
subprocess.run(['node',os.path.join(R,'tools/render.js'),h,png],check=True)  # render.js also refuses stretched <img>
out=os.path.join(R,'posts',slug+'.jpg')
aspect.save_jpeg(Image.open(png),out)  # stamped: ig_publish.py refuses unstamped images
print(out)
