"""Publish one image to @sillybajen via the Instagram Graph API (Facebook Login flavour).
usage: python3 tools/ig_publish.py <public_jpeg_url> <caption_file>
       python3 tools/ig_publish.py --carousel <caption_file> <url1> <url2> ... (2-10 items; .mp4/.mov urls become video slides)
       python3 tools/ig_publish.py --story <public_url>   (1080x1920 story: .mp4 video or .jpg image, no caption)
ASPECT GUARD (owner 2026-12-15): before anything is uploaded, every image URL is downloaded and checked
(tools/aspect.py verify_post): feed/carousel images must be 1080x1350, story images 1080x1920, and all must carry the
ASPECT-OK stamp that only the guarded render tools write. Any failure stops the publish. Video URLs are not checked.
--skip-aspect-guard (first argument) turns it off: ONLY on the owner's explicit request, never in an autopilot run.
Auth: NO token in code. The cloud environment's Network secret adds
"Authorization: Bearer <system-user token>" to every request to graph.facebook.com.
"""
import sys,os,time,json,urllib.request,urllib.parse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import aspect
GUARD='--skip-aspect-guard' not in sys.argv
if not GUARD: sys.argv.remove('--skip-aspect-guard')
def guard(urls,kind):
    for u in urls:
        if not GUARD or u.lower().endswith(('.mp4','.mov')): continue
        with urllib.request.urlopen(u,timeout=60) as r: data=r.read()
        try: aspect.verify_post(data,kind)
        except aspect.AspectError as e: sys.exit(f'{e}\n  url: {u}')
V='v26.0'; IG='17841457871898044'; G=f'https://graph.facebook.com/{V}'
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
def wait(c):
    for _ in range(60):
        st=call('GET',f'/{c}',{'fields':'status_code'}).get('status_code')
        if st=='FINISHED': return
        if st in('ERROR','EXPIRED'): sys.exit(f'container {c} status {st}')
        time.sleep(5)
if sys.argv[1]=='--story':
    u=sys.argv[2]; guard([u],'story'); k='video_url' if u.lower().endswith(('.mp4','.mov')) else 'image_url'
    c=call('POST',f'/{IG}/media',{k:u,'media_type':'STORIES'})['id']
elif sys.argv[1]=='--carousel':
    caption=open(sys.argv[2],encoding='utf-8').read().strip(); urls=sys.argv[3:]
    if not 2<=len(urls)<=10: sys.exit('carousel needs 2-10 images')
    guard(urls,'feed')  # all slides checked before the first upload
    kids=[]
    for u in urls:
        v=u.lower().endswith(('.mp4','.mov'))
        k=call('POST',f'/{IG}/media',({'video_url':u,'media_type':'VIDEO'} if v else {'image_url':u})|{'is_carousel_item':'true'})['id']; wait(k); kids.append(k)
    c=call('POST',f'/{IG}/media',{'media_type':'CAROUSEL','children':','.join(kids),'caption':caption})['id']
else:
    url=sys.argv[1]; guard([url],'feed'); caption=open(sys.argv[2],encoding='utf-8').read().strip()
    c=call('POST',f'/{IG}/media',{'image_url':url,'caption':caption})['id']
wait(c)
m=call('POST',f'/{IG}/media_publish',{'creation_id':c})['id']
p=call('GET',f'/{m}',{'fields':'permalink'})
print(json.dumps({'media_id':m,'permalink':p.get('permalink')}))
