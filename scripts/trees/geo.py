# the drawn city as the page sees it: road segments with half widths, wall segments; exact distance queries
import os
import json,base64,struct,numpy as np,math,collections
BASE=os.path.expanduser('~/Documents/GitHub/tel-aviv-3d/.audit/work/base/')
M=json.load(open(BASE+'meta.json')); QU=1/M['q']; LON0,LAT0=M['origin']; KX,KY=M['k']; HALF=M['half']
def rd(f): return base64.b64decode(open(BASE+f).read())
RC=M['roadClasses']; STREET={'residential','tertiary','secondary','primary','trunk','unclassified','living_street','primary_link','secondary_link','tertiary_link'}
DRIVE=STREET|{'motorway','motorway_link','trunk_link','service','busway','bus_guideway'}
def roads():
    b=rd('roads.b64.txt'); n,m=struct.unpack('<II',b[:8]); rec=(len(b)-8-m*4)//n; C=np.frombuffer(b,'<i2',m*2,8+rec*n).reshape(-1,2)*QU; o=0; L=[]
    for i in range(n):
        c,w,la,ly,fl,nm,k=struct.unpack('<BBBbHHH',b[8+i*rec:18+i*rec]); L.append((RC[c],w/4,fl,M['streets'][nm-1] if nm else '',C[o:o+k])); o+=k
    return L
def buildings():
    b=rd('buildings.b64.txt'); n,np_=struct.unpack('<II',b[:8]); L=[]; off=0; C=np.frombuffer(b,'<i2',np_*2,8+12*n).reshape(-1,2)*QU
    for i in range(n):
        h,y,k,f,s,fl,nm=struct.unpack('<HHHBBHH',b[8+i*12:20+i*12]); L.append((h/10,s,C[off:off+k])); off+=k
    return L
