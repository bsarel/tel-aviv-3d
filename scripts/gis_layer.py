import json, sys, urllib.request, urllib.parse, time, os
layer, outdir, step = sys.argv[1], sys.argv[2], int(sys.argv[3])
os.makedirs(outdir, exist_ok=True)
base = 'https://gisn.tel-aviv.gov.il/GisOpenData/service.asmx/GetLayer'
def get(where):
    q = {'layerCode':layer,'layerWhere':where,'xmin':'','ymin':'','xmax':'','ymax':'','projection':'wgs84'}
    for attempt in range(8):
        try: return json.loads(urllib.request.urlopen(base+'?'+urllib.parse.urlencode(q), timeout=180).read())
        except Exception as e: print('retry', where, type(e).__name__, file=sys.stderr); time.sleep(2+attempt*2)
    raise SystemExit('failed '+where)
meta = get('1=2'); oid = next(f['name'] for f in meta['fields'] if f['type']=='esriFieldTypeOID')
lo=0; empty=0; total=0
while empty < int(os.environ.get("EMPTY","8")):
    fn=f'{outdir}/{lo:08d}.json'
    if os.path.exists(fn): n=len(json.load(open(fn))['features'])
    else:
        d=get(f'{oid}>={lo} AND {oid}<{lo+step}'); n=len(d.get('features',[]))
        assert n < 2000, 'page full'
        json.dump(d, open(fn,'w'), separators=(',',':'))
    total+=n; empty = empty+1 if n==0 else 0; lo+=step
print('layer', layer, 'oid', oid, 'total', total, 'end', lo)
