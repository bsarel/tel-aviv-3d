# cemeteries: row direction and spacing by Fourier transform of the aerial, and a 2 m mask of where graves stand
from lib import *
import base64
O=osm(); out=[]; dbg=[]
for e in O:
    g=e['g']
    if not((g.get('landuse')=='cemetery' or g.get('amenity')=='grave_yard') and e['r'] and len(e['r'][0])>3): continue
    r=e['r'][0]; r=r[:-1] if math.dist(r[0],r[-1])<.1 else r
    x0,y0=math.floor(min(p[0] for p in r)),math.floor(min(p[1] for p in r)); x1,y1=math.ceil(max(p[0] for p in r)),math.ceil(max(p[1] for p in r)); x1+=(x1-x0)%2; y1+=(y1-y0)%2
    im=np.asarray(crop(x0,y0,x1,y1)).astype(float); seen=((im.sum(2)<760)&(im.sum(2)>6))
    pm=Image.new('L',(im.shape[1],im.shape[0])); ImageDraw.Draw(pm).polygon([((p[0]-x0)*2,(y1-p[1])*2) for p in r],fill=1); pm=np.asarray(pm)>0
    L=im.mean(2); share=(seen&pm).sum()/max(1,pm.sum()); peaks=[]
    if share>.3:
        N=128; acc=np.zeros((N,N)); w=np.outer(np.hanning(N),np.hanning(N)); k=0
        for a in range(0,L.shape[0]-N+1,48):
            for b in range(0,L.shape[1]-N+1,48):
                if (pm&seen)[a:a+N,b:b+N].mean()>.85: q=L[a:a+N,b:b+N]; acc+=np.abs(np.fft.fftshift(np.fft.fft2((q-q.mean())*w)))**2; k+=1
        if k:
            fy,fx=np.mgrid[-N//2:N//2,-N//2:N//2]/N*2; f=np.hypot(fx,fy); acc[(f<.25)|(f>.95)|(fy<0)]=0; acc*=f
            for _ in range(3):
                i=np.unravel_index(acc.argmax(),acc.shape); peaks.append((round(1/f[i],2),round(math.degrees(math.atan2(-fy[i],fx[i]))%180,1),float(acc[i]))); acc[max(0,i[0]-3):i[0]+4,max(0,i[1]-3):i[1]+4]=0
    mx,mn=im.max(2),im.min(2); sat=(mx-mn)/np.maximum(1,mx); h,w_=L.shape
    c=lambda a:a[:h//4*4,:w_//4*4].reshape(h//4,4,w_//4,4)
    std=c(L).std((1,3)); mean=c(L).mean((1,3)); inside=c(pm.astype(float)).mean((1,3))>.8; se=c(seen.astype(float)).mean((1,3))>.9
    # smooth the texture measure over 3 x 3 cells
    pad=np.pad(std,1,mode='edge'); sm=sum(pad[i:i+std.shape[0],j:j+std.shape[1]] for i in range(3) for j in range(3))/9
    pad=np.pad(mean,1,mode='edge'); mm=sum(pad[i:i+std.shape[0],j:j+std.shape[1]] for i in range(3) for j in range(3))/9
    m=inside&(((sm>11)&(mm>62))|~se)
    c0=cen(r); out.append(dict(name=g.get('name',''),c=[round(c0[0]),round(c0[1])],r=r,x0=x0,y1=y1,m=m,peaks=peaks,area=area(r),share=share))
    print(round(c0[0]),round(c0[1]),round(area(r)),'share',round(float(share),2),'mask',round(float(m.sum()/max(1,inside.sum())),2),[(p[0],p[1],f'{p[2]:.1e}') for p in peaks])
    a=Image.fromarray(im.astype('uint8')).convert('RGB'); a=np.asarray(a).copy(); M=np.kron(m,np.ones((4,4)))>0; a[:M.shape[0],:M.shape[1]][M]=a[:M.shape[0],:M.shape[1]][M]*.6+np.array([110,0,0]); t=Image.fromarray(a); t.thumbnail((440,440)); dbg.append(t)
o=Image.new('RGB',(4*440,-(-len(dbg)//4)*440)); [o.paste(t,(i%4*440,i//4*440)) for i,t in enumerate(dbg)]; o.save(G+'cemm.jpg',quality=85)
import pickle; pickle.dump(out,open(G+'cem.pkl','wb'))
