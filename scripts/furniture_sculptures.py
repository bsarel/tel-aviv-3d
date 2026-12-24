"""Builds furniture.json: python furniture_sculptures.py <src dir> <site dir> <neighbours.json> <places dir>

Arabic street names, sculptures (city register plus OpenStreetMap), kiosks and huts, bench rows, terraces, bus stops
without a shelter, stops with or without a bin. <src dir> is what furniture_download.py wrote, <places dir> holds
huts.pkl and seats.json from furniture_places.py, neighbours.json comes from furniture_neighbours.mjs.
"""
import os, sys
SRC, SITE, NEIGH, PLACES = sys.argv[1:5]
import json,re,math
KX,KY=94314.51572617308,110950.0
XY=lambda lo,la:((lo-34.7935)*KX,(la-32.0875)*KY)
N={}
for e in json.load(open(os.path.join(SRC, 'osmst.json')))['elements']:
    t=e['tags']
    if t.get('name:ar') and t['name'] not in N: N[t['name']]=t['name:ar']
# known forms by register number: form, turn (deg), height, or (form, turn, height, x, y) where the aerial or OSM is better than the record
K={158:('mosaic',0,2.9,-2281.5,-2711),205:('arches',90,4.2),152:('arlosoroff',0,4),106:('holocaust',0,9,-1208.5,-811.2),164:('uprise',-14.5,15,-1334.7,-1696.3),93:('karavan',0,13,1152,-3113),151:('horse',5,3,-2128,-2721),84:('founders',0,3.4,-2098,-2713),154:('duck',150,2.8,-1391,-985),40:('whale',20,2,-3916.3,-3849.6),17:('worker',35,8,-1698,1210.5),194:('camelPalm',120,4.3,-1891,-1619),41:('vase',0,3.7,-502,-1065.5),107:('train',75,5.4,-3132,-3086),11:('tilted',40,5),12:('ra',20,5),147:('jachin',30,8.2),102:('capital',20,8.8,-682.4,-2527),71:('muses',0,5.2),46:('dogs',0,2.2),163:('anchor',30,2.2),176:('icarus',0,9.8),23:('pod',0,6.1),47:('hadany',10,5.6),72:('ducks',0,6.8),2:('fertility',0,3.3),6:('harp',15,3.4),162:('bigHead',0,3),165:('negTrees',0,5.6),98:('parchments',20,4.3),4:('menorah',0,5),66:('faith',30,4.4),78:('sukkah',0,5),170:('shadows',0,1.8),96:('rubin',90,4.3),39:('wind',90,3.6),155:('slate',0,2.4),58:('lion',90,2.2),185:('ring',20,3.9),108:('aqueduct',30,2.7),116:('orchard',0,2.6),14:('sonsOfLight',0,5,-392,-577.4),77:('peaceGate',-15,3,-2106.5,443),75:('wings',0,6.6,1038,1562),184:('dreyfus',0,3.5),16:('pillar',0,7),29:('yellowCar',20,1.5),68:('floating',-20,4.8),202:('megaphone',0,3.6),212:('couple',0,1.4),195:('walker',0,3),31:('family',0,2.6),149:('plates',20,3.8),178:('plates',0,3.8),179:('plates',0,3.8),180:('plates',40,3.8),156:('bust',0,2.4),190:('bust',90,2.4),89:('bust',0,2.4),52:('statue',0,2.8),104:('statue',0,2.8),42:('bigFigure',0,3.2),13:('statue',0,2.8),199:('mass',0,1.8)}
K.update({174:('basaltBoat', 20, 2.4),178:('isaac', 0, 5.2),183:('cellos', 0, 3.6),180:('prometheus', 30, 4.1),146:('pendulum', 0, 5.3),179:('suspense', 0, 4),54:('ravens', 0, 4.6),53:('apropo', 150, 2.5),181:('mosquitoS', 0, 3.7),87:('jaffaWall',-35,4.2,-2697.6,-2333.6),1:('compass',0,6),9:('rolling',20,3.2),85:('piano',30,1.9),89:('seated',180,3.3),90:('mandatory',0,7),95:('womanBall',200,3.3),97:('horns',40,6.4),99:('redTube',0,3.3),100:('columbarium',0,8.4),101:('ram',60,7.2),104:('mosesPosts',90,4.6),109:('shekFigure',90,2.7),114:('shemi',0,4.2),115:('shemi2',60,4.3),117:('shekBird',90,2.4),118:('shekBird2',0,3.6),120:('totems',10,5.4),121:('sunDial',0,.6),122:('blueTotem',0,4.4),123:('himeji',30,4.9),124:('redBlock',0,2.1),125:('ding',60,3.5),126:('arbeit',0,1.4),128:('futurePlate',30,3.1),129:('paxWall',0,3.1),130:('altar',90,2.5),131:('lockedStone',0,2.7),132:('samurai',0,4.2),134:('jerusalem',40,3.5),135:('kafka',0,2.9),136:('witches',20,3.5),13:('sacrifice',0,2.2),18:('magician',0,5),19:('flight',0,5.3),145:('arcPod',0,5.9),153:('mosquito',0,2.1),157:('alterman',20,2.1),161:('vanGogh',0,4.3),21:('composition',0,3.8),25:('heavenEarth',0,6),27:('sails',0,6),34:('yellowTubes',0,6.6),36:('drum',0,4.6),38:('blocksGreen',30,3.7),44:('knot',0,3.6),45:('reliefTower',20,5.6),48:('redFrames',0,6.4),51:('meshMother',90,4.6),52:('wallenberg',0,3.9),57:('glassHedge',0,3.8),61:('recline',0,2.8),63:('chalfi',0,2.9),69:('trapezeFrame',0,4.3),110:('silhouettes',0,2.1),171:('bigStep',0,5.4),172:('sealedWell',0,1.9),173:('halves',0,2.8),175:('recliningMoore',0,2),182:('reflecting',0,2.2),187:('shell',0,3),190:('einstein',90,3),206:('bikurim',0,5.1),143:('dawnCorner',0,3.8),204:('litPair',0,3.5),197:('meshDome',0,2.1),198:('sprout',40,2.1),200:('tipping',0,2.6),201:('timeKey',0,4),203:('shellWall',0,4.4),205:('arches',90,3.8),207:('redHead',0,2.1),208:('awnings',0,6.3),209:('wolf',0,2.8,-1332,-1548),210:('sleepers',180,2.1),191:('trumpets',0,3),196:('boxesOnLegs',90,2.3),195:('walker',-10,4.1),202:('megaphone',60,2.4),212:('couple',0,1.8),68:('floating',-20,4.8,-3835,-3820)})
SKIP={3:'the Agam fountain is already in the model',65:'the register says it was removed for repair',92:'earth, optical fibre and plexiglass: taken to be indoors',86:'fountain',159:'black and white floor tiles, flat',166:'tiles on a wall',83:'flat brass in the pavement',8:'in the ground',7:'sunken in the plaza',112:'window frame and chair',30:'ceramic cars on a wall',193:'shallow pool'}
def mat(t):
    t=t or ''
    for r,m in (('קורטן','corten'),('אל.?חלד|נירוסטה','stainless'),('ברונזה|פליז','bronze'),('אלומ|אלןמ','alu'),('בזלת','basalt'),('גרניט','granite'),('שיש','marble'),('פלדה צבועה|ברזל צבוע|מתכת צבועה|צבועים','red'),('פלדה|ברזל|פח|מתכת','steel'),('אבן|גיר|כורכר','stone'),('בטון','concrete'),('זכוכית|פלקסי','glass'),('עץ','wood'),('קרמיקה|פסיפס','ceramic'),('GRC|פיברגלס','white')):
        if re.search(r,t): return m
    return 'steel'
FIG=re.compile(r'אשה|איש|דמות|דיוקן|ראש |הכדורגלן|אנקה|משה$|האם |ציירים|נעורים|פולצ|פיליפו|לגויה')
S=[]; seen=[]; skipped=[]
for f in json.load(open(os.path.join(SRC, '606.json'))):
    t=f['attributes']; g=f.get('geometry') or {}; i=t['ms_pesel']
    if i in SKIP: skipped.append((i,t['shem_pesel'],SKIP[i])); 
    try: x,y=XY(float(g['x']),float(g['y']))
    except Exception:
        if i not in SKIP: skipped.append((i,t['shem_pesel'],'no position in the register'))
        continue
    if x!=x: skipped.append((i,t['shem_pesel'],'no position')); continue
    seen.append((x,y))
    if i in SKIP: continue
    ti=f"{t['shem_pesel']} | {t['shem_oman']}"
    if 'לוטוס' in (t['shem_pesel'] or ''): K[i]=('lotusEaters',0,2.9)
    if i in K:
        k=K[i]; 
        if len(k)>3: x,y=k[3:]; seen.append((x,y))
        S.append([k[0],round(x,1),round(y,1),k[1],k[2],mat(t['technika']),ti]); continue
    m=mat(t['technika']); h=[1.9,2.2,2.6,3][i%4]; n=t['shem_pesel'] or ''
    if m=='red': w=(t['technika'] or '')+n; m='blue' if 'כחול' in w else 'yellow' if 'צהוב' in w else 'steel'  # painted, colour not recorded: grey
    form='statue' if FIG.search(n) and m in('bronze','stone') else 'column' if re.search('עמוד|אובליסק|טוטם|מגדלור|עמודים',n) else 'mass' if m=='bronze' else 'block' if m in('stone','concrete','basalt','granite','marble','ceramic','wood','white') else 'slab'
    if form=='column': h=4.2
    S.append([form,round(x,1),round(y,1),(i*37)%180,h,m,ti])
ZOD=('Aries','Taurus','Gemini','Cancer','Leo','Virgo','Libra','Scorpio','Sagittarius','Capricorn','Aquarius','Pisces')
APART=('יצחק רבין','Gramophone')   # works of their own that stand close to another one
own={'לזכר יצחק רבין':('rabin',86,.5),'Angel':('weldedAngel',0,3.9),'I Have Wings':('goldWings',0,3.6),'Historical site':('soldier',180,1.95),'gay':('triangle',0,.5),'Ofra':('haza',60,2.8),'Red Heart':('heart',-35,2.6),'VIV':('telaviv',50,1.8),'Ben Gurion on his head':('headstand',0,2),'Yitzhak Rabin Memorial':('rabin',0,.4)}
O=json.load(open(os.path.join(SRC, 'osm.json')))['elements']
for e in O:
    t=e['tags']; a=t.get('tourism')=='artwork'; mm=t.get('historic') in('memorial','monument')
    if not(a or mm) or 'lat' not in e: continue
    x,y=XY(e['lon'],e['lat']); n=t.get('name') or t.get('name:en') or ''; ty=t.get('artwork_type') or t.get('memorial') or ''; alln=n+' '+(t.get('name:en') or '')
    if ty in('graffiti','mural','mosaic','relief','architecture'): continue
    # inside the municipal border only: neighbours have no records to check against
    near=min([math.hypot(x-p,y-q) for p,q in seen] or [99])
    if t.get('name:en') in ZOD or n in ZOD: continue   # small bronzes on the rail of the Bridge of Wishes, which is not modelled
    if near<26 and not (near>6 and any(k in alln for k in APART)): continue   # the same work as one of the register, a little off
    k=next((v for s,v in own.items() if (s in alln if s!='Angel' else 'Angel' in (n,t.get('name:en')))),None)
    if e['id'] and 'LGBT' in alln: k=own['gay']
    if not k and not (-4700<x<1700 and -5900<y<4900 and not(x>700 and y<-300)): continue
    seen.append((x,y))
    if k: S.append([k[0],round(x,1),round(y,1),k[1],k[2],'steel',n]); continue
    if ty in('plaque',) or (mm and ty not in('statue','war_memorial','stele','stone')): S.append(['plaque',round(x,1),round(y,1),0,1,'stone',n]); continue
    if ty=='statue': S.append(['statue',round(x,1),round(y,1),0,2.6,'bronze',n]); continue
    if mm and -1260<x<-980 and 990<y<1200: S.append(['warPillar',round(x,1),round(y,1),(e['id']%4)*90,3.4,'granite',n]); continue   # the war memorial garden
    if mm: S.append(['block',round(x,1),round(y,1),0,2,'granite',n]); continue
    if ty in('sculpture','stone','installation'): m={'steel':'steel','metal':'steel','bronze':'bronze','stone':'stone','concrete':'concrete','wood':'wood'}.get(t.get('material'),'steel'); S.append(['mass' if m=='bronze' else 'block' if m in('stone','concrete') else 'slab',round(x,1),round(y,1),e['id']%180,2,m,n])
S.append(['namesRing',-1280.5,1148.2,0,1.35,'granite','גן חללי הטרור'])
S.append(['baselRamp',-1268.7,275.8,-3,1,'stone','חניון כיכר בזל'])
import pickle
out,why=pickle.load(open(os.path.join(PLACES, 'huts.pkl'), 'rb')); LOOK={36106:'tamara',33312:'octagon',43434:'white',21938:'white',36111:'white',34920:'white',21355:'white',27061:'white',22740:'wood',36742:'wood',36065:'wood',8911:'wood'}
HU={k:[([i,LOOK[i]] if i in LOOK else i) for i in sorted(out) if out[i]==k] for k in('kiosk','sub','guard','toilet','lean')}
BZ=[(-1340+a*.1774,345-b*.1774) for a,b in [(390,262),(408,262),(390,280),(408,280),(392,296),(435,258),(452,258),(469,262),(435,276),(452,276),(469,280),(440,293),(460,294),(228,350),(228,372),(445,372),(440,415)]]
TER=[{'x':-1268,'y':295,'col':[.42,.03,.05],'at':[[round(a,1),round(b,1),round(.35*(i%3),2)] for i,(a,b) in enumerate(BZ)]}]
# bus stops: shelter=no is drawn as a pole; bin=yes / bin=no decides the bin beside the shelter
stops = {int(s[3]): s for s in json.load(open(os.path.join(SITE, 'meta.json')))['stops']}
poles, bins = set(), {'yes': set(), 'no': set()}
for e in json.load(open(os.path.join(SRC, 'osm2.json')))['elements']:
    t = e['tags']; ref = ''.join(c for c in t.get('ref', '') if c.isdigit())
    if t.get('highway') != 'bus_stop' or not ref: continue
    ref = int(ref)
    if t.get('bin') in bins: bins[t['bin']].add(ref)
    if t.get('shelter') == 'no' and ref in stops:
        x, y = XY(e['lon'], e['lat'])
        if math.hypot(stops[ref][0] - x, stops[ref][1] - y) < 60: poles.add(ref)
json.dump({'huts':HU,'seats':json.load(open(os.path.join(PLACES, 'seats.json'))),'terraces':TER,'ar':N,'sc':S,'theirs':json.load(open(NEIGH)),'poles':sorted(poles),'stopBins':{k: sorted(v) for k, v in bins.items()},'hide':[[1156.9,-3110.0],[-2099.2,-2712.8],[-2697.6,-2333.6]]},open(os.path.join(SITE, 'furniture.json'), 'w'),ensure_ascii=False,separators=(',',':'))
from collections import Counter
print(len(S),Counter(s[0] for s in S).most_common()); print(len(skipped),skipped)
