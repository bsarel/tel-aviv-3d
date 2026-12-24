# Which houses have shops on the street, and of what trade: municipal register of businesses by use (layer 925, no holder names),
# licence register (shops.json) and OpenStreetMap. Writes fronts.json: b = [[building, trade letters]], n = names from OpenStreetMap only.
import os
from lib import *
import re
B=load(); G=Grid(); DS={a for a,_ in json.load(open(D+'dups.json'))}; WT=os.path.expanduser('~/Documents/GitHub/tel-aviv-3d/.audit/work/wt/entrances/')
for b in B:
    if b['i'] not in DS and b['h']>2.2 and b['style'] not in(8,9,10,11): G.add(b['lo'],b['hi'],b['i'])
def host(x,y,r=12):
    near=G.near(x,y,r); hit=[k for k in near if inside(B[k]['p'],x,y)]
    if hit: return max(hit,key=lambda k:B[k]['h']),0
    d=sorted((segd(B[k]['p'],x,y)[0].min(),k) for k in near)
    if not d or d[0][0]>r: return None,99
    if len(d)>1 and d[1][0]-d[0][0]<.6 and d[0][0]>4: return None,98 # between two houses: no way to tell
    return d[0][1],d[0][0]
USE={'בתי קפה ומסעדות':'Q','מסחר קמעוני כללי':'X','מסחר בביגוד וטקסטיל':'W','מספרה':'H','מכוני יופי':'H','מסחר במזון':'G','מסחר בתכשיטים':'J','חנות מכולת':'G','קיוסקים':'G','מזנונים':'R','מסחר בצרכי בניין וציוד טכני':'K','כל בו לבית':'K','סופר מרקט':'G','מסחר במוצרי וצרכי חשמל':'K','חנויות דגים ואיטליזים':'M','מסחר בפירות וירקות':'M','מסחר במחשבים וטלפונים':'J','משרד תיווך':'B','מסחר ברהיטים':'F','מסחר בכלי תחבורה':'K','מסחר בדברי אומנות':'L','מסחר בנעליים':'W','מסחר במוצרי קוסמטיקה':'P','מסחר באופטיקה':'P','מסחר בדברי מאפה':'C','מסחר בצעצועים ומתנות':'L','מסחר במשקאות':'G','מכבסה':'B','בית מרקחת':'P','מסחר בצורכי משרד':'L','סניף בנק':'B','מסחר בפרחים':'L','סוכנויות נסיעות':'B','מסחר בצרכי פנאי וספורט':'K','שעונים וצורפים':'J','מסחר וציוד לבעלי חיים':'K','"שרותי מט"ח"':'B','מסחר בספרים':'L','גלידריה':'C','דוכני מפעל הפיס':'B','מסחר בתיקים ומזוודות':'W','מסחר בצורכי עישון':'G','הכנה וממכר מיצים':'C','מסחר בשטיחים':'F','מסחר בציוד לילדים':'W','חנות סגורה':'S','דוכנים למכירת טובין':'W','תיקון אופניים':'K','צילום ופיתוח תמונות':'B','מסחר סיטונאי וקימעונאי':'X'}
OS={'supermarket':'G','convenience':'G','kiosk':'G','clothes':'W','shoes':'W','bag':'W','fashion_accessories':'W','fabric':'W','baby_goods':'W','boutique':'W','bakery':'C','pastry':'C','confectionery':'C','chocolate':'C','coffee':'C','tea':'C','hairdresser':'H','beauty':'H','tattoo':'H','massage':'H','cosmetics':'P','chemist':'P','optician':'P','perfumery':'P','greengrocer':'M','butcher':'M','seafood':'M','cheese':'G','deli':'G','wine':'G','alcohol':'G','beverages':'G','spices':'G','nuts':'G','health_food':'G','jewelry':'J','watches':'J','mobile_phone':'J','computer':'J','electronics':'J','books':'L','gift':'L','toys':'L','florist':'L','stationery':'L','art':'L','music':'L','variety_store':'K','furniture':'F','interior_decoration':'F','bed':'F','laundry':'B','dry_cleaning':'B','estate_agent':'B','travel_agency':'B','copyshop':'B','lottery':'B'}
AM={'cafe':'C','restaurant':'R','fast_food':'R','bar':'R','pub':'R','pharmacy':'P','bank':'B','ice_cream':'C','post_office':'B'}
SK={'R':'food','C':'food','G':'market','M':'market','H':'hair'}
S=json.load(open(WT+'shops.json')); REG=collections.defaultdict(list)
for s in S: REG[s[4]].append(s)
KD=json.load(open(WT+'kinds.json')); KN={i:KD['kinds'][k] for i,k,_ in KD['b']}
NOK={'school','kinder','univ','hosp','syn','church','comm','sport','parking','util','tank','public','civic','event','hall','garage','work','old','dorm'}
T=collections.defaultdict(list); C=collections.Counter(); far=[]
for a in json.load(open(D+'925.json')):
    u=USE.get(a['attributes']['shimush']); g=a['geometry']
    if not u or not g or not isinstance(g['x'],(int,float)): continue
    x,y=XY(g); k,d=host(x,y); C['925']+=1
    if k is None: C['925 no house']+=1; continue
    if KN.get(k) in NOK: C['925 in a building of another kind']+=1; continue
    T[k].append(u)
norm=lambda s:re.sub(r'[\W_]','',s).lower().replace('י','').replace('ו','')
OSM=json.load(open('r2/osmshops.json'))['elements']; names=[]; osmhost=collections.defaultdict(list); inm=collections.Counter()
for e in OSM:
    t=e['tags']; u=OS.get(t.get('shop'),'X') if 'shop' in t else AM.get(t.get('amenity'))
    if not u or t.get('shop') in('mall','vacant','car_repair','car','tyres','ticket','outpost','garden_centre','department_store','psychic','erotic','weapons','rental','car_parts','motorcycle_parts','motorcycle','motorcycle_repair') : continue
    if t.get('level') not in(None,'0','0;1') or t.get('indoor')=='yes' and False: continue
    c=e.get('center',e); x,y=XY({'x':c['lon'],'y':c['lat']}); k,d=host(x,y); C['osm']+=1
    if k is None: C['osm no house']+=1; far.append((d,t.get('name'))); continue
    if KN.get(k) in NOK and KN.get(k) not in('hall','garage','work'): C['osm in other kind']+=1; continue
    osmhost[k].append(u); nm=t.get('name:he') or t.get('name') or t.get('brand')
    if not nm: continue
    n=norm(nm)
    if any(norm(s[2]) and (norm(s[2]) in n or n in norm(s[2])) for s in REG[k]) or any(abs(s[0]-x)<45 and abs(s[1]-y)<45 and norm(s[2]) and (norm(s[2]) in n or n in norm(s[2])) for i in G.near(x,y,45) for s in REG[i]): C['osm name in register']+=1; continue
    names.append([round(x,1),round(y,1),nm,SK.get(u,'shop'),k,u])
print(C); print('houses: 925',len(T),'osm',len(osmhost),'register',len([k for k in REG if REG[k]]))
old={k for k in REG if REG[k]}; new=(set(T)|set(osmhost))-old; print('new hosts',len(new),'of them only by one record',sum(len(T[k])+len(osmhost[k])==1 for k in new))
SM=set().union(*map(set,json.load(open('../survey_centre/shopmiss.json')).values())); print('survey list',len(SM),'also in 925',len(SM&set(T)),'in my osm',len(SM&set(osmhost)),'neither',len(SM-set(T)-set(osmhost)))
json.dump(names,open('r2/names_raw.json','w'),ensure_ascii=False); 
pick=lambda s:s
out=[]
for k in sorted(set(T)|set(osmhost)): # the longer of the two lists wins letter by letter: they describe the same shops
    a,b=collections.Counter(T[k]),collections.Counter(osmhost[k]); m=a.copy()
    for u,n in b.items():
        if u in 'RC': 
            q=max(0,sum(b[v] for v in 'RC')-a['Q']); 
            if q and m[u]<n: m[u]+=min(n,q)
        else: m[u]=max(m[u],n)
    out.append([k,''.join(u*min(n,20) for u,n in m.items()),1 if k in osmhost else 0])
json.dump(out,open('r2/hosts.json','w')); print('hosts',len(out),sum(len(o[1]) for o in out)); print(collections.Counter(B[k]['style'] for k in new),'pillars flag',sum(B[k]['flags']&1 for k in new))
print(len(names)); print(' | '.join(n[2] for n in names))

# ---- the file for the site
PRIV='''Anna Moriya|Daniel Ashuri|Eli Kodesh|Keren Daniel|Kobi Avraham|Ron Ginossar|Shahhar Avnet|Snir Meir Barbershop|Nati Shalom Hair Design|Daniel Salama Barbershop|Udi Aviv|Vered Orpali|Yaffa & Kobi|Jack Kuba|Michal|Michaela|Yulia|Efi Marcino|Moshe & Leelush|David Sassoon|Slava|Jason|Mark|אלינור רבי|אסלי עמוס|בדי אברהם ונוריאל|דודי בן ישי|דורון שהרבני|זיו ענתי|זיוה, יצחק ורונן טישלר|חני|חלי|חזי חממה|יוסף גבות|ישראל בודי|כהן ראובן|לידור שירי Lidor Shiri|המספרה של אורן אגו|הקצב שלי אטליז אבי לחם|אטליז אהרון אקוניס|מנחם כהן אופניים|מספרת רביד ירמיה|מיה ואלס|נחמיאס יפה ואייל|ניר יחיא|ניסים דניאל|עודד קאשי|עיצוב שיער שרון שושה|צדקי מעוז|שי גדון|גדעון|מרים|עמנואל|מור|מיניכל אמיר|כל בו נסתאני אהרן|חן ומיכאלה|רפאל|חסון|Gabay|hazan grill|avilaphit|אליעזר|לואי|Emma|לינדה|אגו|פוגל'''.split('|')
seen=set(); N=[]
for x,y,n,k,b,u in names:
    n=n.split(';')[0].strip().replace('\u200e','')
    if n in PRIV or len(n)>26 or (norm(n),b) in seen or re.search(r'ד"ר|עו"ד|רו"ח|Dr\.',n): continue
    seen.add((norm(n),b)); N.append([x,y,n,k,b])
mk=[]
for r in roads():
    if r['name']!='הכרמל' or r['cls']!='pedestrian': continue
    p=r['p']; 
    for i in range(len(p)-1):
        for s in np.arange(0,1,4/max(4,math.hypot(*(p[i+1]-p[i])))): mk.append(p[i]+(p[i+1]-p[i])*s)
H={o[0]:o for o in out}; add=0; full=set()
for q in mk:
    for k in G.near(*q,9):
        if B[k]['h']>2.2 and segd(B[k]['p'],*q)[0].min()<6.5: full.add(k)
for k in full:
    if KN.get(k) in NOK-{'hall','work'}: continue
    if k not in H: H[k]=[k,'MWG' if k%2 else 'WMR',1]; add+=1
    H[k][2]=2
print('HaCarmel houses',len(full),'without any record, filled as typical',add, 'market street points',len(mk))
b=[]; 
for k in sorted(H):
    s=''.join(sorted(H[k][1]))[:24]; b.append([k,s] if H[k][2]<2 else [k,s,2])
json.dump({'about':'Shop houses by trade: municipal register of businesses by use (layer 925), OpenStreetMap (ODbL). b: building, trades (R food, C cafe, Q either, G grocery, M market food, W clothes, H hair, P pharmacy cosmetics optics, J jewellery electronics, B bank or office, K hardware houseware, F furniture, L books gifts art flowers, X general, S closed), 2 = market street. n: x, y, name, kind, building: names from OpenStreetMap that the licence register lacks.','b':b,'n':N},open(WT+'fronts.json','w'),ensure_ascii=False,separators=(',',':'))
print('written',len(b),len(N),os.path.getsize(WT+'fronts.json'))
rest=SM-set(T)-set(osmhost); print('survey houses without either',len(rest),collections.Counter(KN.get(k,'home') for k in rest))
