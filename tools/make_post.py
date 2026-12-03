"""Build a 1080x1350 JPEG post.
usage: python3 tools/make_post.py spec.json
spec: {"slug":"2026-12-03-ojs-rykte","tag":"Rykte"|"Klart","name":"Oscar Johansson<br>Schellhas",
       "position":"Mittfältare","age":31,"third_label":"FRÅN"|"TILL"|"" ,"third":"Tromsø IL"|"",
       "photo":"path/to/source.jpg"}
Rules: name sits at the bottom over the soft green gradient, never over the face.
Rykte = tag, name, position, age only (leave third empty). Klart = also club (TILL/FRÅN) or "Fri transfer".
"""
import json,sys,os,subprocess,html
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s=json.load(open(sys.argv[1]))
slug=s['slug']; work=os.path.join(R,'build',slug); os.makedirs(work,exist_ok=True)
bg=os.path.join(work,'bg.jpg')
subprocess.run(['python3',os.path.join(R,'tools/fx.py'),s['photo'],bg],check=True)
third=''
if s.get('third'):
    third=f"<small>{html.escape(s.get('third_label',''))}</small>{html.escape(s['third'])}"
longest=max(len(x) for x in s['name'].split('<br>'))
size=124 if longest<=12 else 112 if longest<=15 else 96
t=open(os.path.join(R,'templates/post.html')).read()
for k,v in {'BG':'bg.jpg','TAG':s['tag'],'NAME':s['name'],'NAME_SIZE':str(size),'POSITION':s['position'],'AGE':str(s['age']),'THIRD':third}.items():
    t=t.replace('{{'+k+'}}',v)
t=t.replace('../assets/',os.path.join(R,'assets')+'/')
h=os.path.join(work,'post.html'); open(h,'w').write(t)
png=os.path.join(work,'post.png')
subprocess.run(['node',os.path.join(R,'tools/render.js'),h,png],check=True)
out=os.path.join(R,'posts',slug+'.jpg')
Image.open(png).convert('RGB').save(out,quality=92,subsampling=0)
print(out)
