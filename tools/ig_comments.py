"""Read and answer comments under @sillybajen's OWN posts (Graph API, needs instagram_manage_comments).
usage:
  python3 tools/ig_comments.py list            -> JSON of unanswered comments on the 15 latest posts.
     Each item also carries `our_earlier_replies` (what we already said under that post) and `stances`
     (entries from state/stances.json whose name appears in the post or comment). Stay consistent with both.
  python3 tools/ig_comments.py reply <comment_id> <text_file>
Auth comes from the environment's Network secret (never put a token here).
Answered ids are tracked in state/replied.json.
"""
import sys,json,os,urllib.request,urllib.parse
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
def stances_for(text):
    if not os.path.exists(SP): return {}
    d=json.load(open(SP,encoding='utf-8')); t=(text or '').lower(); hit={}
    for grp in ('players','topics'):
        for k,v in (d.get(grp) or {}).items():
            names=[k]+v.get('aliases',[])+[k.split()[-1]]
            if any(n.lower() in t for n in names if len(n)>3): hit[k]=v
    return hit
if sys.argv[1]=='list':
    out=[]
    for m in call('GET',f'/{IG}/media',{'fields':'id,permalink,caption','limit':15}).get('data',[]):
        cs=call('GET',f"/{m['id']}/comments",{'fields':'id,text,username,timestamp,replies{username,text,timestamp}','limit':50}).get('data',[])
        ours=[{'to':c.get('username'),'their_text':c.get('text'),'our_reply':r.get('text'),'at':r.get('timestamp')}
              for c in cs for r in c.get('replies',{}).get('data',[]) if r.get('username')==me]
        for c in cs:
            if c['id'] in done or c.get('username')==me: continue
            if any(r.get('username')==me for r in c.get('replies',{}).get('data',[])): continue
            out.append({'comment_id':c['id'],'user':c.get('username'),'text':c.get('text'),'post':m.get('permalink'),'post_caption':(m.get('caption') or '')[:200],
                        'our_earlier_replies':ours,'stances':stances_for((m.get('caption') or '')+' '+(c.get('text') or ''))})
    print(json.dumps(out,ensure_ascii=False,indent=1))
elif sys.argv[1]=='reply':
    cid=sys.argv[2]; msg=open(sys.argv[3],encoding='utf-8').read().strip()
    r=call('POST',f'/{cid}/replies',{'message':msg})
    done.add(cid); json.dump(sorted(done),open(ST,'w'),indent=1); print(json.dumps(r))
