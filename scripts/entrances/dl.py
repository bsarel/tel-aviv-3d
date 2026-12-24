import json,urllib.request as u,urllib.parse as q,concurrent.futures as cf,sys,time
B='https://gisn.tel-aviv.gov.il/arcgis/rest/services/IView2/MapServer/'
def get(L,a):
    for k in range(5):
        try:
            d=json.load(u.urlopen(u.Request(B+f'{L}/query?'+q.urlencode(a),headers={'User-Agent':'tlv-3d-map/1.0'}),timeout=60))
            if 'error' in d: raise Exception(d['error'])
            return d
        except Exception as e: err=e; time.sleep(1.5*(k+1))
    print(L,a.get('resultOffset'),err); return {}
def layer(L,f,oid,P=2000,geom=True,**kw):
    n=get(L,{'where':'1=1','returnCountOnly':'true','f':'json'})['count']
    pg=lambda o:get(L,dict({'where':'1=1','outFields':f,'returnGeometry':str(geom).lower(),'outSR':4326,'geometryPrecision':7,'resultOffset':o,'resultRecordCount':P,'orderByFields':oid,'f':'json'},**kw)).get('features',[])
    with cf.ThreadPoolExecutor(4) as ex: r=[x for p in ex.map(pg,range(0,n,P)) for x in p]
    json.dump(r,open(f'data/{L}.json','w'),ensure_ascii=False); print(L,n,len(r),str(r[0])[:400],flush=True)
if __name__=='__main__':
    for a in sys.argv[1:]:
        if a=='527': layer(527,'oid_ktovet,k_rechov,t_rechov,ms_bayit,knisa,t_bayit_veknisa,ms_zavit,t_rechov_eng','oid_ktovet')
        if a=='682': layer(682,'oid,shem_mivne,t_hatraa,ktovot,hagbalot','oid',500)
        if a=='391': layer(391,'OBJECTID','OBJECTID',500)
        if a=='925': layer(925,'OBJECTID,shimush,shem_rechov,ms_bayit','OBJECTID')   # use only: holder names and ids are never fetched
