"""Cheap pre-check for the scheduled autopilot run. Run it FIRST, before reading AUTOPILOT.md.
usage: python3 tools/quick_check.py
Prints JSON {"work": true|false, "reasons": [...], "new_headlines": [...]}.
work=false -> nothing to do: stop the run right away (no other reading, no commit).
work=true  -> do the full run per AUTOPILOT.md; start from "new_headlines" instead of a wide news search.
It records headlines in state/seen_headlines.json (commit that file with the run's other state).
"""
import json,os,re,sys,html,hashlib,subprocess,urllib.request,datetime
from zoneinfo import ZoneInfo
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEN=os.path.join(R,'state','seen_headlines.json')
UA={'User-Agent':'Mozilla/5.0'}
KEY=re.compile(r'hammarby|bajen|htff|hjelmberg|rydström',re.I)
SOURCES=[('https://www.hammarbyfotboll.se/feed/nyeterrss.xml','rss'),('https://www.hammarbyfotboll.se/feed/herrarrss.xml','rss'),
         ('https://bollsvenskan.se/','html'),('https://fotbolltransfers.com/','html'),('https://www.fotbollskanalen.se/allsvenskan/','html')]
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25) as r: return r.read().decode('utf-8','replace')
    except Exception as e:
        print(f'warn: {u}: {e}',file=sys.stderr); return ''
def items(u,kind,t):
    out=[]
    if kind=='rss':
        for m in re.finditer(r'<item>.*?<title>(.*?)</title>.*?<link>(.*?)</link>',t,re.S):
            out.append((html.unescape(re.sub(r'<!\[CDATA\[|\]\]>','',m.group(1))).strip(),m.group(2).strip()))
    else:
        for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',t,re.S):
            txt=html.unescape(re.sub(r'<[^>]+>',' ',m.group(2)))
            txt=re.sub(r'\s+',' ',txt).strip()
            if len(txt)>25 and (KEY.search(txt) or KEY.search(m.group(1))):
                href=m.group(1); href=href if href.startswith('http') else u.rstrip('/')+'/'+href.lstrip('/')
                out.append((txt[:200],href))
    return out
seen=json.load(open(SEEN)) if os.path.exists(SEEN) else {}
first_time=not seen
new=[]
for u,k in SOURCES:
    for title,link in items(u,k,get(u)):
        h=hashlib.sha1(link.split('?')[0].encode()).hexdigest()[:16]
        if h in seen: continue
        seen[h]=datetime.date.today().isoformat()
        if not first_time: new.append({'title':title,'link':link,'source':u})
# keep the file small: drop entries older than 21 days
cut=(datetime.date.today()-datetime.timedelta(days=21)).isoformat()
seen={k:v for k,v in seen.items() if v>=cut}
json.dump(seen,open(SEEN,'w'),indent=0)
reasons=[]
if first_time: reasons.append('seen_headlines.json was empty: first run builds it, do a normal full run')
if new: reasons.append(f'{len(new)} new Hammarby headline(s)')
# queued posts not yet published
posted={p['slug'] for p in json.load(open(os.path.join(R,'state','posted.json')))['posted']}
for f in sorted(os.listdir(os.path.join(R,'posts'))):
    if f.endswith('.txt'):
        s=f[:-4]
        if s not in posted and (os.path.exists(os.path.join(R,'posts',s+'.jpg')) or os.path.exists(os.path.join(R,'posts',s+'.carousel.json'))):
            reasons.append(f'queued post {s}')
# unanswered comments on our own posts
try:
    c=subprocess.run(['python3',os.path.join(R,'tools','ig_comments.py'),'list'],capture_output=True,text=True,timeout=120)
    n=len(json.loads(c.stdout)) if c.returncode==0 else 0
    if c.returncode: print('warn: comment check failed: '+c.stdout[-300:]+c.stderr[-300:],file=sys.stderr)
    if n: reasons.append(f'{n} unanswered comment(s)')
except Exception as e: print(f'warn: comment check: {e}',file=sys.stderr)
now=datetime.datetime.now(ZoneInfo('Europe/Stockholm'))
if now.hour<9: reasons.append('first run of the day: Den här dagen / birthdays / squad check')
if 13<=now.hour<14: reasons.append('13:27 run: post approved (queued) comments from the comment page')
if now.weekday()==6 and 18<=now.hour<20: reasons.append('Sunday 18:57: Viskningar från Söder carousel')
print(json.dumps({'work':bool(reasons),'reasons':reasons,'new_headlines':new},ensure_ascii=False,indent=1))
