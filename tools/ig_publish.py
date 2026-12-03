"""Publish one image to @sillybajen via the Instagram Graph API (Facebook Login flavour).
usage: python3 tools/ig_publish.py <public_jpeg_url> <caption_file>
Auth: NO token in code. The cloud environment's Network secret adds
"Authorization: Bearer <system-user token>" to every request to graph.facebook.com.
"""
import sys,time,json,urllib.request,urllib.parse
V='v26.0'; IG='17841457871896044'; G=f'https://graph.facebook.com/{V}'
def call(method,path,params=None):
    data=urllib.parse.urlencode(params or {}).encode() if method=='POST' else None
    url=G+path+('' if method=='POST' or not params else '?'+urllib.parse.urlencode(params))
    req=urllib.request.Request(url,data=data,method=method)
    try:
        with urllib.request.urlopen(req,timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f'Graph API error {e.code}: {e.read().decode()[:800]}')
if sys.argv[1]=='--check':
    print(call('GET',f'/{IG}',{'fields':'username,media_count'})); sys.exit()
url=sys.argv[1]; caption=open(sys.argv[2],encoding='utf-8').read().strip()
c=call('POST',f'/{IG}/media',{'image_url':url,'caption':caption})['id']
for _ in range(30):
    st=call('GET',f'/{c}',{'fields':'status_code'}).get('status_code')
    if st=='FINISHED': break
    if st in('ERROR','EXPIRED'): sys.exit(f'container {c} status {st}')
    time.sleep(5)
m=call('POST',f'/{IG}/media_publish',{'creation_id':c})['id']
p=call('GET',f'/{m}',{'fields':'permalink'})
print(json.dumps({'media_id':m,'permalink':p.get('permalink')}))
