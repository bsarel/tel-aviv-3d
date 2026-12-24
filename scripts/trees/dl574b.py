# canopies page by page through the project's gate; stops at once when the gate is shut or a request fails (run again later, pages are kept)
import json,urllib.request as u,urllib.parse as q,os,subprocess,time
B='https://gisn.tel-aviv.gov.il/arcgis/rest/services/IView2/MapServer/574/query?'; A=range(1,159864,1000)
for a in A:
    if os.path.exists(f'p574/{a}.json'): continue
    if subprocess.run(['bash','../../gisgate.sh','trees']).returncode: raise SystemExit('gate shut')
    try: d=json.load(u.urlopen(u.Request(B+q.urlencode(dict(where=f'OBJECTID>={a} and OBJECTID<{a+1000}',outFields='OBJECTID,Shape_Area',returnGeometry='true',outSR=4326,geometryPrecision=6,maxAllowableOffset=0.000005,f='json')),headers={'User-Agent':'tlv-3d-map/1.0'}),timeout=90)); d['features']
    except Exception as e: raise SystemExit(f'{a} failed {str(e)[:80]}')
    json.dump(d['features'],open(f'p574/{a}.json','w')); print(time.strftime('%H:%M:%S'),a,len(d['features']),flush=True)
json.dump([f for a in A for f in json.load(open(f'p574/{a}.json'))],open('574.json','w')); print('all done')
