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
         ('https://bollsvenskan.se/','html'),('https://fotbolltransfers.com/','html'),('https://www.fotbollskanalen.se/allsvenskan/','html'),('https://www.transferfeed.com/clubs/hammarby/1329','html')]
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25) as r: return r.read().decode('utf-8','replace')
    except Exception as e:
        print(f'warn: {u}: {e}',file=sys.stderr); return ''
def items(u,kind,t):
    out=[]
    if kind=='rss':
        for m in re.finditer(r'<item>.*?<title>(.*?)</title>.*?<link>(.*?)</link>(?:.*?<pubDate>(.*?)</pubDate>)?',t,re.S):
            out.append((html.unescape(re.sub(r'<!\[CDATA\[|\]\]>','',m.group(1))).strip(),m.group(2).strip(),(m.group(3) or '').strip()))
    else:
        for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',t,re.S):
            txt=html.unescape(re.sub(r'<[^>]+>',' ',m.group(2)))
            txt=re.sub(r'\s+',' ',txt).strip()
            if len(txt)>25 and (KEY.search(txt) or KEY.search(m.group(1))):
                href=m.group(1); href=href if href.startswith('http') else u.rstrip('/')+'/'+href.lstrip('/')
                out.append((txt[:200],href,''))
    return out
seen=json.load(open(SEEN)) if os.path.exists(SEEN) else {}
first_time=not seen
new=[]; newlog=[]
for u,k in SOURCES:
    for title,link,pub in items(u,k,get(u)):
        h=hashlib.sha1(link.split('?')[0].encode()).hexdigest()[:16]
        if h in seen: continue
        seen[h]=datetime.date.today().isoformat()
        if not first_time:
            new.append({'title':title,'link':link,'source':u})
            newlog.append({'first_seen':datetime.datetime.now(ZoneInfo('Europe/Stockholm')).isoformat(timespec='minutes'),'pub':pub,'source':u.split('/')[2],'title':title[:90]})
# keep the file small: drop entries older than 21 days
cut=(datetime.date.today()-datetime.timedelta(days=21)).isoformat()
seen={k:v for k,v in seen.items() if v>=cut}
json.dump(seen,open(SEEN,'w'),indent=0)
# news-timing log (owner 2026-12-20: learn when big news appears, to tune the schedule); small, kept 60 days
NT=os.path.join(R,'state','news_times.json')
try: nt=json.load(open(NT))
except Exception: nt=[]
nt=[e for e in nt+newlog if e['first_seen'][:10]>=(datetime.date.today()-datetime.timedelta(days=60)).isoformat()]
json.dump(nt,open(NT,'w'),ensure_ascii=False,indent=0)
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
# token budget (owner 2026-12-20): the first run of the day only counts as work when there is a dated history entry
# for today or squad.json is stale; no more forced full runs every morning.
if now.hour<9:
    md=now.strftime('%m-%d')
    try: cal=[e for e in json.load(open(os.path.join(R,'history','calendar.json'))) if e.get('md')==md and (e.get('sure') or e.get('always')) and not e.get('queued')]
    except Exception: cal=[]
    if cal: reasons.append('first run of the day: Just denna dag / birthday entry for today: '+'; '.join(e.get('title','') for e in cal))
    try: sq=json.load(open(os.path.join(R,'state','squad.json'))).get('updated','')
    except Exception: sq=''
    if sq<(now.date()-datetime.timedelta(days=7)).isoformat(): reasons.append('squad.json older than 7 days: rebuild it')
# approved comments need Claude in Chrome; the prompt checks Chrome FIRST and stops cheaply if it is missing
if 13<=now.hour<14: reasons.append('13:27 run: post approved (queued) comments from the comment page (CHROME_ONLY)')
if now.weekday()==6 and 18<=now.hour<20: reasons.append('Sunday 18:57: Viskningar från Söder carousel')
# "mode" tells the run how much to read: comments_only -> only AUTOPILOT.md §6; chrome_only -> only the queued-comment step
kinds={('comments' if 'unanswered comment' in r else 'chrome' if 'CHROME_ONLY' in r else 'full') for r in reasons}
mode='none' if not reasons else 'full' if 'full' in kinds else 'comments_only' if kinds=={'comments'} else 'chrome_only' if kinds=={'chrome'} else 'comments_and_chrome'
print(json.dumps({'work':bool(reasons),'mode':mode,'reasons':reasons,'new_headlines':new},ensure_ascii=False,indent=1))
