"""Read and answer comments under @sillybajen's OWN posts (Graph API, needs instagram_manage_comments).
usage:
  python3 tools/ig_comments.py list            -> JSON of unanswered comments on the 15 latest posts
  python3 tools/ig_comments.py reply <comment_id> <text_file>
  python3 tools/ig_comments.py skip <comment_id> [...]   -> mark comments we deliberately leave unanswered (trolls,
                                                          spam, sensitive) so they don't wake the next run again
Auth comes from the environment's Network secret (never put a token here).
Answered ids are tracked in state/replied.json.

Guards (owner's rules 2026-12-20, after the Ludwigson thread got 31 near-identical replies):
- list skips emoji-only / one-word comments ("Nej", "❤️"): they get no reply.
- list shows, per comment, what we already said under that post (our_replies_on_post) so replies can vary,
  and `stances`: the state/stances.json entries the post or comment touches (our line to keep).
- reply REFUSES (exit 3) when the text repeats a 4-word phrase from the caption or from one of our earlier
  replies under the same post, or when we already replied MAX_PER_POST times under that post in the last 6 hours.
  Rewrite the reply in new words, or skip the comment. --force overrides (only for a reply the owner wrote).
"""
import sys,json,os,re,urllib.request,urllib.parse
from datetime import datetime,timedelta,timezone
V='v26.0'; IG='17841457871898044'; G=f'https://graph.facebook.com/{V}'
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST=os.path.join(R,'state','replied.json'); SP=os.path.join(R,'state','stances.json')
def call(method,path,params=None):
    data=urllib.parse.urlencode(params or {}).encode() if method=='POST' else None
    url=G+path+('' if method=='POST' or not params else '?'+urllib.parse.urlencode(params))
    try:
        with urllib.request.urlopen(urllib.request.Request(url,data=data,method=method),timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e: sys.exit(f'Graph API error {e.code}: {e.read().decode()[:600]}')
done=set(json.load(open(ST))) if os.path.exists(ST) else set()
me=call('GET',f'/{IG}',{'fields':'username'})['username']
MAX_PER_POST=6
def stances_for(text):
    """state/stances.json entries whose name (or surname/alias) appears in the text: our line to keep."""
    if not os.path.exists(SP): return {}
    d=json.load(open(SP,encoding='utf-8')); t=(text or '').lower(); hit={}
    for grp in ('players','topics'):
        for k,v in (d.get(grp) or {}).items():
            if not isinstance(v,dict): continue
            names=[k]+v.get('aliases',[])+[k.split()[-1]]
            if any(n.lower() in t for n in names if len(n)>3): hit[k]=v
    return hit
def words(t): return re.findall(r"[a-zåäöéü0-9]+",(t or '').lower())
def grams(t,n=4):
    w=words(t); return {' '.join(w[i:i+n]) for i in range(len(w)-n+1)}
def trivial(t): return len(words(t))<=1
def ours(media_id):
    """Our replies under a post: [(timestamp,text)]."""
    cs=call('GET',f"/{media_id}/comments",{'fields':'replies.limit(50){username,text,timestamp}','limit':100}).get('data',[])
    return [(r.get('timestamp',''),r.get('text','')) for c in cs for r in c.get('replies',{}).get('data',[]) if r.get('username')==me]
if sys.argv[1]=='list':
    out=[]
    for m in call('GET',f'/{IG}/media',{'fields':'id,permalink,caption','limit':15}).get('data',[]):
        cs=call('GET',f"/{m['id']}/comments",{'fields':'id,text,username,timestamp,replies{username}','limit':50}).get('data',[])
        for c in cs:
            if c['id'] in done or c.get('username')==me: continue
            if any(r.get('username')==me for r in c.get('replies',{}).get('data',[])): continue
            if trivial(c.get('text')): continue
            out.append({'comment_id':c['id'],'user':c.get('username'),'text':c.get('text'),'post':m.get('permalink'),'post_caption':(m.get('caption') or '')[:200],'media_id':m['id'],
                        'stances':stances_for((m.get('caption') or '')+' '+(c.get('text') or ''))})
    cache={}
    for o in out:
        mid=o.pop('media_id')
        if mid not in cache: cache[mid]=[t for _,t in ours(mid)]
        o['our_replies_on_post']=cache[mid]
    print(json.dumps(out,ensure_ascii=False,indent=1))
elif sys.argv[1]=='skip':
    done.update(sys.argv[2:]); json.dump(sorted(done),open(ST,'w'),indent=1); print(f'skipped {len(sys.argv)-2}')
elif sys.argv[1]=='reply':
    cid=sys.argv[2]; msg=open(sys.argv[3],encoding='utf-8').read().strip()
    if '--force' not in sys.argv:
        media=call('GET',f'/{cid}',{'fields':'media{id,caption}'}).get('media',{})
        if media.get('id'):
            prev=ours(media['id'])
            since=(datetime.now(timezone.utc)-timedelta(hours=6)).strftime('%Y-%m-%dT%H:%M:%S')
            recent=[t for ts,t in prev if ts[:19]>=since]
            if len(recent)>=MAX_PER_POST:
                print(f'REFUSED: already {len(recent)} replies under this post in the last 6 h (max {MAX_PER_POST}). Skip it.'); sys.exit(3)
            rep=grams(msg)&set().union(grams(media.get('caption')),*[grams(t) for _,t in prev])
            if rep:
                print('REFUSED: repeats phrase(s) we already used under this post: '+'; '.join(sorted(rep))+'. Say it in new words.'); sys.exit(3)
    r=call('POST',f'/{cid}/replies',{'message':msg})
    done.add(cid); json.dump(sorted(done),open(ST,'w'),indent=1); print(json.dumps(r))
