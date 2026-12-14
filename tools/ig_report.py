"""Compact analysis of the insights snapshots (cheap for the analyst run to read).
usage: python3 tools/ig_report.py [days=14]
Reads state/insights/*.json (newest = today) + state/posted.json. Prints:
 - account: followers now vs previous snapshot and vs 7 days ago
 - per post (last N days): age, format, reach, reach/followers, share/save/comment/follow counts, 24 h reach growth
 - medians per format and per posting hour (Stockholm), MATURE posts only (>= 48 h old)
Format comes from state/posted.json (matched on permalink shortcode), else guessed from the caption.
"""
import json,glob,sys,statistics as st,datetime as dt
from zoneinfo import ZoneInfo
STO=ZoneInfo('Europe/Stockholm')
days=int(sys.argv[1]) if len(sys.argv)>1 else 14
files=sorted(glob.glob('state/insights/*.json'))
if not files: sys.exit('no snapshots; run tools/ig_insights.py first')
cur=json.load(open(files[-1])); prev=json.load(open(files[-2])) if len(files)>1 else None
week=next((json.load(open(f)) for f in files[:-1] if f>=f"state/insights/{(dt.date.fromisoformat(cur['date'])-dt.timedelta(days=7)).isoformat()}"),None)
code=lambda u:(u or '').rstrip('/').split('/')[-1]
posted={code(p.get('permalink')):p for p in json.load(open('state/posted.json')).get('posted',[])}
def fmt(p):
    k=posted.get(code(p['permalink']))
    if k: return k.get('type','?')
    c=p['caption'].lower()
    if p['type']=='CAROUSEL_ALBUM': return 'viskningar' if 'viskningar' in c else 'carousel'
    if '?' in c.split('\n')[0]: return 'Rykte'
    if 'klart' in c or 'klar för' in c: return 'Klart'
    return 'övrigt'
F=cur['account']['followers_count']
print(f"FÖLJARE {F}  (förra snapshot {prev['account']['followers_count'] if prev else '-'}, för 7 d sedan {week['account']['followers_count'] if week else '-'})")
print('7d konto:',cur['account_insights'].get('last_7d'))
pv={p['id']:p for p in (prev or {}).get('posts',[])}
now=dt.datetime.now(dt.timezone.utc); rows=[]
for p in cur['posts']:
    t=dt.datetime.strptime(p['ts'],'%Y-%m-%dT%H:%M:%S%z'); age=(now-t).total_seconds()/3600
    if age>days*24: continue
    sto=t.astimezone(STO)
    r=p.get('reach',0) or 0
    rows.append(dict(p=p,age=age,f=fmt(p),h=sto.hour,wd=sto.strftime('%a'),reach=r,
        d24=r-(pv.get(p['id'],{}).get('reach') or 0) if p['id'] in pv else None))
print('\nålder  format      kl   reach  +24h  r/följ  lik kom spa del  följ | början')
for x in rows:
    p=x['p']
    print(f"{x['age']:5.0f}h {x['f'][:10]:10} {x['wd']} {x['h']:02d} {x['reach']:6} {x['d24'] if x['d24'] is not None else '-':>5} {x['reach']/F:6.1f} {p['likes'] or 0:4} {p['comments'] or 0:3} {p.get('saved',0):3} {p.get('shares',0):3} {p.get('follows',0) or 0:5} | {p['caption'].split(chr(10))[0][:50]}")
mature=[x for x in rows if x['age']>=48]
def agg(key):
    g={}
    for x in mature: g.setdefault(key(x),[]).append(x)
    for k,v in sorted(g.items(),key=lambda kv:-st.median([y['reach'] for y in kv[1]])):
        print(f"  {str(k):12} n={len(v):2} median reach {st.median([y['reach'] for y in v]):6.0f}  delningar {sum(y['p'].get('shares',0) for y in v):3}  följ {sum(y['p'].get('follows',0) or 0 for y in v):3}")
print(f'\nMOGNA inlägg (>=48 h), n={len(mature)}. Per format:'); agg(lambda x:x['f'])
print('Per timme (Stockholm):'); agg(lambda x:f"{x['h']:02d}-{x['h']+1:02d}")
for s in cur.get('stories',[]): print('STORY',s['ts'][:16],{k:s.get(k) for k in ('reach','views','follows','navigation','replies')})
print('\nOBS små urval: n<5 per grupp är en hypotes, inte en slutsats.')
