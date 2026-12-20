"""Pull Instagram insights for @sillybajen and save a daily snapshot.
usage: python3 tools/ig_insights.py            -> writes state/insights/<YYYY-MM-DD>.json and prints a table
Auth: none in code; the environment's Network secret adds the token for graph.facebook.com.
Per post: reach, views, likes, comments, saved, shares, total_interactions, profile_visits, follows.
Stories (only visible while live, <24 h): reach, views, replies, navigation, shares, follows.
Account: followers, last 1 + 7 days reach/views/accounts_engaged/profile_views/follows.
"""
import sys,json,time,datetime,urllib.request,urllib.parse,os
V='v26.0'; IG='17841457871898044'; G=f'https://graph.facebook.com/{V}'
def get(path,params=None):
    url=G+path+('?'+urllib.parse.urlencode(params) if params else '')
    try:
        with urllib.request.urlopen(urllib.request.Request(url),timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        return {'error':e.read().decode()[:300]}
def metrics(mid,names):
    out={}
    for n in names:  # one by one: a metric unsupported for a media type would fail the whole call
        d=get(f'/{mid}/insights',{'metric':n})
        if 'data' in d and d['data']: out[n]=d['data'][0]['values'][0]['value'] if 'values' in d['data'][0] else d['data'][0].get('total_value',{}).get('value')
    return out
POST_M=['reach','views','saved','shares','total_interactions','profile_visits','follows']
STORY_M=['reach','views','replies','shares','follows','navigation']
now=int(time.time())
acct=get(f'/{IG}',{'fields':'username,followers_count,follows_count,media_count'})
def acc_total(since,until):
    d=get(f'/{IG}/insights',{'metric':'reach,views,accounts_engaged,total_interactions,profile_views,follows_and_unfollows','period':'day','metric_type':'total_value','since':since,'until':until})
    return {x['name']:x.get('total_value',{}).get('value') for x in d.get('data',[])} or d
acc={'last_1d':acc_total(now-86400,now),'last_7d':acc_total(now-7*86400,now)}
fc=get(f'/{IG}/insights',{'metric':'follower_count','period':'day','since':now-29*86400,'until':now})
acc['follower_count_daily']=[(v['end_time'][:10],v['value']) for x in fc.get('data',[]) for v in x.get('values',[])]
media=get(f'/{IG}/media',{'fields':'id,caption,timestamp,media_type,like_count,comments_count,permalink','limit':60}).get('data',[])
posts=[]
for m in media:
    r=dict(id=m['id'],ts=m['timestamp'],type=m['media_type'],likes=m.get('like_count'),comments=m.get('comments_count'),
           permalink=m['permalink'],caption=(m.get('caption') or '')[:220])
    r.update(metrics(m['id'],POST_M)); posts.append(r)
stories=[]
for s in get(f'/{IG}/stories',{'fields':'id,timestamp,media_type,permalink'}).get('data',[]):
    r=dict(id=s['id'],ts=s['timestamp'],type=s.get('media_type')); r.update(metrics(s['id'],STORY_M)); stories.append(r)
from zoneinfo import ZoneInfo
today=datetime.datetime.now(ZoneInfo('Europe/Stockholm')).date().isoformat()
snap=dict(date=today,account=acct,account_insights=acc,posts=posts,stories=stories)
os.makedirs('state/insights',exist_ok=True)
json.dump(snap,open(f'state/insights/{today}.json','w'),ensure_ascii=False,indent=1)
if '--quiet' in sys.argv: sys.exit()
print(json.dumps({'account':acct,'insights':{k:v for k,v in acc.items() if k!='follower_count_daily'},'followers_daily':acc['follower_count_daily'][-10:]},ensure_ascii=False))
print('ts                 type  reach  views likes com sav shr pv fol | caption')
for p in posts:
    print(f"{p['ts'][:16]} {p['type'][:5]:5} {p.get('reach',0):6} {p.get('views',0):6} {p['likes'] or 0:5} {p['comments'] or 0:3} {p.get('saved',0):3} {p.get('shares',0):3} {p.get('profile_visits','-'):>2} {p.get('follows','-'):>3} | {p['caption'][:55]!r}")
for s in stories: print('STORY',s)
