#!/usr/bin/env python3
"""Duplicate guard (owner 2026-12-20): no new post about the same player/news unless the status changed
(e.g. Rykte -> Klart). Usage: python3 tools/dup_check.py "Player Name" Rykte|Klart|other
Exit 0 = OK to post, exit 1 = duplicate (do not post)."""
import json,sys,unicodedata,re
def norm(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z ]','',s).split()
player,typ=sys.argv[1],sys.argv[2].strip().lower()
rank={'rykte':1,'klart':2}
want=norm(player); last=want[-1] if want else ''
hits=[]
for p in json.load(open('state/posted.json'))['posted']:
    names=norm(p.get('player',''))+norm(p.get('slug','').replace('-',' '))
    if want and all(w in names for w in want) or (last and len(last)>3 and last in names and want[0] in names):
        hits.append(p)
dups=[]
for p in hits:
    t=str(p.get('type','')).lower()
    if t==typ: dups.append(p)
    elif typ in rank and t in rank and rank[t]>=rank[typ]: dups.append(p)  # Rykte after Klart
if dups:
    print('DUPLICATE: already posted, status unchanged:')
    for p in dups: print(' ',p.get('date'),p.get('type'),p.get('slug'),p.get('permalink',''))
    sys.exit(1)
print('OK'+(' (status change from: '+', '.join(str(p.get('type')) for p in hits)+')' if hits else ''))
