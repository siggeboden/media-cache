"""Read and answer comments under @sillybajen's OWN posts (Graph API, needs instagram_manage_comments).
usage:
  python3 tools/ig_comments.py list            -> JSON of unanswered comments on the 15 latest posts
  python3 tools/ig_comments.py reply <comment_id> <text_file>
Auth comes from the environment's Network secret (never put a token here).
Answered ids are tracked in state/replied.json.
"""
import sys,json,os,urllib.request,urllib.parse
V='v26.0'; IG='17841457871898044'; G=f'https://graph.facebook.com/{V}'
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST=os.path.join(R,'state','replied.json')
def call(method,path,params=None):
    data=urllib.parse.urlencode(params or {}).encode() if method=='POST' else None
    url=G+path+('' if method=='POST' or not params else '?'+urllib.parse.urlencode(params))
    try:
        with urllib.request.urlopen(urllib.request.Request(url,data=data,method=method),timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e: sys.exit(f'Graph API error {e.code}: {e.read().decode()[:600]}')
done=set(json.load(open(ST))) if os.path.exists(ST) else set()
me=call('GET',f'/{IG}',{'fields':'username'})['username']
if sys.argv[1]=='list':
    out=[]
    for m in call('GET',f'/{IG}/media',{'fields':'id,permalink,caption','limit':15}).get('data',[]):
        cs=call('GET',f"/{m['id']}/comments",{'fields':'id,text,username,timestamp,replies{username}','limit':50}).get('data',[])
        for c in cs:
            if c['id'] in done or c.get('username')==me: continue
            if any(r.get('username')==me for r in c.get('replies',{}).get('data',[])): continue
            out.append({'comment_id':c['id'],'user':c.get('username'),'text':c.get('text'),'post':m.get('permalink'),'post_caption':(m.get('caption') or '')[:200]})
    print(json.dumps(out,ensure_ascii=False,indent=1))
elif sys.argv[1]=='reply':
    cid=sys.argv[2]; msg=open(sys.argv[3],encoding='utf-8').read().strip()
    r=call('POST',f'/{cid}/replies',{'message':msg})
    done.add(cid); json.dump(sorted(done),open(ST,'w'),indent=1); print(json.dumps(r))
