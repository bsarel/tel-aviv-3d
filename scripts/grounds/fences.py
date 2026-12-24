# fences of building sites: one fence round the mapped site instead of one round the outline of every house that was pulled down
import sys,json; sys.path.insert(0,'ref/grounds')
from lib import *
S='base_grounds_m30/' if len(sys.argv)<2 else sys.argv[1]; A=json.load(open('wt/grounds/areas.json')); P=json.load(open(S+'places.json')); ring=lambda f:list(zip(f[::2],f[1::2]))
C=[(i,ring(a['r'][0])) for i,a in enumerate(A) if a['k']=='construction']; C=[(i,c,area(c)) for i,c in C if area(c)<20000]; out=[]; done=set(); seen=set(); gone=dup=0
for k,f in P['fence']:
    q=ring(f); key=(k,tuple(round(v) for v in f))
    if key in seen: dup+=1; continue
    seen.add(key); hit=[(ar,i,c) for i,c,ar in C if k=='h' and inr(c,*cen(q)) and area(q)<.6*ar]
    if not hit: out.append([k,f]); continue
    ar,i,c=min(hit); gone+=1
    if i in(5182,5012): continue # 5182: the school pitch of 2022 is drawn there; 5012: grounds.js fences and dresses it
    if i not in done: done.add(i); out.append(['h',[round(v,1) for p in c+c[:1] for v in p]])
print('fences',len(P['fence']),'->',len(out),'doubles',dup,'house outlines',gone,'replaced by sites',len(done)); P['fence']=out
json.dump(P,open('wt/grounds/places.json','w'),ensure_ascii=False,separators=(',',':'))
