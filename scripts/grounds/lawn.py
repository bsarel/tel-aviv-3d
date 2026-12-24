# is there a crown at each tree in the aerial? features per tree, saved for every tree of both files
import sys; sys.path.insert(0,'ref/grounds')
from lib import *; import struct,base64; from PIL import ImageFilter
QU=1/json.load(open('wt/grounds/meta.json'))['q']; DT=[('x','<i2'),('y','<i2'),('s','u1'),('q','u1'),('r','u1'),('h','u1')]
def load():
    a=base64.b64decode(open('wt/grounds/trees.b64.txt').read()); b=open('base_grounds_s/groundtrees.bin','rb').read()
    f=lambda z:np.frombuffer(z,dtype=DT,count=struct.unpack('<I',z[:4])[0],offset=4); return f(a),f(b)
def blur(a,r): return np.asarray(Image.fromarray(np.clip(a,0,255).astype('uint8')).filter(ImageFilter.BoxBlur(r))).astype('f4')
def feats():
    A,B=load(); D=np.concatenate([A,B]); X,Y=D['x']*QU,D['y']*QU; F=np.zeros((len(D),7),'f4'); F[:]=np.nan
    for i in range(-4,4):
        for j in range(-5,4):
            s=sheet(i,j); x0,y1=i*T,(j+1)*T; m=np.nonzero((X>=x0)&(X<x0+T)&(Y>y1-T)&(Y<=y1))[0]
            if s is None or not len(m): continue
            im=np.asarray(s).astype('f4'); L=im.mean(2); gi=(2*im[...,1]-im[...,0]-im[...,2])/(im.sum(2)+1); L2=blur(L,2); L16=blur(L,14); sd=blur(np.abs(L-L2)*8,3)/8; g=blur(gi*400+40,3)/400-.1; dk=blur((L2<L16-6)*255.,3)/255; tx=blur((np.abs(L-L2)>3.4)*255.,4)/255
            u=np.clip(((X[m]-x0)*2).astype(int),0,3071); v=np.clip(((y1-Y[m])*2).astype(int),0,3071); F[m]=np.c_[L2[v,u],L16[v,u],sd[v,u],g[v,u],dk[v,u],(im.sum(2)[v,u]>750),tx[v,u]]
    np.save(G+'treef.npy',F); return A,B,D,X,Y,F
if __name__=='__main__':
    A,B,D,X,Y,F=feats()
    for n,x,y,w in(('Clore N',-3010,-2450,45),('Clore',-3150,-2830,45),('Etzel',-3310,-3190,45),('Ajami1',-4440,-5380,25),('Ajami2',-4440,-5445,25),('play park',-4430,-5080,40),('WOOD',560,2740,60),('WOOD grove',310,-3490,40),('WOOD creek',1050,4650,60),('jungle',1720,1510,50),('STREET',-1270,-1250,60),('park Yarkon',2100,1500,80)):
        m=np.hypot(X-x,Y-y)<w; print(n,m.sum(),collections.Counter(zip(D['q'][m].tolist(),D['s'][m].tolist())).most_common(3),'r',round(float(D['r'][m].mean())/10,1)); print('   L',np.nanpercentile(F[m,0],[10,50,90]).round(),'L-ring',np.nanpercentile(F[m,0]-F[m,1],[10,50,90]).round(1),'sd',np.nanpercentile(F[m,2],[10,50,90]).round(1),'g',np.nanpercentile(F[m,3],[10,50,90]).round(3),'tex',np.nanpercentile(F[m,6],[10,25,50,90]).round(2),'dark',np.nanpercentile(F[m,4],[10,50,90]).round(2))
