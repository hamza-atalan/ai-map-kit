"""Preview pictures (optional): draws the break model without Unity. The break and check scripts do not need it. Needs 'numba'.
  python3 preview.py MODEL.npz TEXTURE.png OUT      -> OUT_front.jpg (eye height) and OUT_side.jpg (close, from the side)
The light is the same in every picture. Purple = the back of a face is seen, which is a fault. Normal maps are not used."""
import numpy as np,cv2,json,sys,math
from numba import njit,prange
def bvh(T):
    n=len(T);lo=T.min(1);hi=T.max(1);c=(lo+hi)/2;ix=np.arange(n);N=[]
    st=[(0,n,-1,0)];B=[]
    while st:
        a,b,par,side=st.pop();k=len(B);s=ix[a:b];l=lo[s].min(0);h=hi[s].max(0)
        if par>=0 and side:B[par][7]=k
        if b-a<=4:B.append([*l,*h,a,-(b-a)]);continue
        d=int((c[s].max(0)-c[s].min(0)).argmax());o=np.argsort(c[s,d],kind='stable');ix[a:b]=s[o];m=(a+b)//2;B.append([*l,*h,0,0]);st.append((m,b,k,1));st.append((a,m,k,0))
    return np.array(B,float),ix
@njit(fastmath=True)
def isin(B,T,o,d,tmax,any_):
    inv=1/np.where(np.abs(d)<1e-12,1e-12,d);st=np.empty(64,np.int64);sp=0;st[0]=0;sp=1;best=tmax;hit=-1;bu=0.;bv=0.
    while sp>0:
        sp-=1;k=st[sp];q=B[k];t0=0.;t1=best
        for i in range(3):
            a=(q[i]-o[i])*inv[i];b=(q[i+3]-o[i])*inv[i]
            if a>b:a,b=b,a
            if a>t0:t0=a
            if b<t1:t1=b
        if t0>t1:continue
        if q[7]<0:
            for j in range(int(q[6]),int(q[6]-q[7])):
                v0=T[j,0];e1x=T[j,1,0]-v0[0];e1y=T[j,1,1]-v0[1];e1z=T[j,1,2]-v0[2];e2x=T[j,2,0]-v0[0];e2y=T[j,2,1]-v0[1];e2z=T[j,2,2]-v0[2]
                px=d[1]*e2z-d[2]*e2y;py=d[2]*e2x-d[0]*e2z;pz=d[0]*e2y-d[1]*e2x;det=e1x*px+e1y*py+e1z*pz
                if abs(det)<1e-14:continue
                f=1/det;sx=o[0]-v0[0];sy=o[1]-v0[1];sz=o[2]-v0[2];u=f*(sx*px+sy*py+sz*pz)
                if u<0 or u>1:continue
                qx=sy*e1z-sz*e1y;qy=sz*e1x-sx*e1z;qz=sx*e1y-sy*e1x;v=f*(d[0]*qx+d[1]*qy+d[2]*qz)
                if v<0 or u+v>1:continue
                t=f*(e2x*qx+e2y*qy+e2z*qz)
                if t>1e-4 and t<best:
                    best=t;hit=j;bu=u;bv=v
                    if any_:return hit,best,bu,bv
        else:st[sp]=int(q[7]);st[sp+1]=k+1;sp+=2
    return hit,best,bu,bv
@njit(fastmath=True)
def tex(X,u,v):
    H,W=X.shape[0],X.shape[1];x=(u%1.)*W-.5;y=((1-v)%1.)*H-.5;x0=math.floor(x);y0=math.floor(y);fx=x-x0;fy=y-y0;o=np.zeros(3)
    for a in range(2):
        for b in range(2):o+=X[(y0+a)%H,(x0+b)%W]*((fy if a else 1-fy)*(fx if b else 1-fx))
    return o
@njit(parallel=True,fastmath=True)
def pull(B,T,UV,NN,NS,MK,X2,X,eye,fw,rt,up,W,H,tan,sun,scol,sky,spp,nao,place):
    img=np.zeros((H,W,3))
    for y in prange(H):
        np.random.seed(y*7+1)
        for x in range(W):
            c=np.zeros(3)
            for s in range(spp):
                px=(2*(x+np.random.random())/W-1)*tan;py=(1-2*(y+np.random.random())/H)*tan*H/W;d=fw+rt*px+up*py;d/=np.sqrt((d*d).sum());h,t,u,v=isin(B,T,eye,d,1e9,False);tz=(place-eye[2])/d[2] if d[2]<-1e-6 else 1e9
                if h<0 and tz>1e8:c+=sky*1.15;continue
                if h>=0 and t<tz:
                    p=eye+d*t;n=NN[h].copy();ns=NS[h,0]*(1-u-v)+NS[h,1]*u+NS[h,2]*v;ns/=np.sqrt((ns*ns).sum())+1e-12;uv=UV[h,0]*(1-u-v)+UV[h,1]*u+UV[h,2]*v;area_of=tex(X2,uv[0],uv[1]) if MK[h]==1 else tex(X,uv[0],uv[1])
                    if (n*d).sum()>0:n=-n;ns=n;area_of=np.array([1.,0.,1.])         # back of a face is seen: purple (fault)
                else:p=eye+d*tz;n=np.array([0.,0.,1.]);ns=n;area_of=np.array([.16,.15,.14])
                q=p+n*1e-3;L=np.zeros(3);k=(ns*sun).sum()
                if k>0 and (n*sun).sum()>0:
                    sd=sun+(np.random.random(3)-.5)*.03;sd/=np.sqrt((sd*sd).sum())
                    if isin(B,T,q,sd,1e9,True)[0]<0:L+=scol*k
                ao=0.
                for a in range(nao):
                    r1=2*math.pi*np.random.random();r2=np.random.random();z=math.sqrt(1-r2);r=math.sqrt(r2);a1=np.array([1.,0.,0.]) if abs(n[0])<.8 else np.array([0.,1.,0.]);t1=np.cross(n,a1);t1/=np.sqrt((t1*t1).sum());t2=np.cross(n,t1);g=t1*r*math.cos(r1)+t2*r*math.sin(r1)+n*z
                    if g[2]>-.02 or q[2]<place+.002:
                        if isin(B,T,q,g,1e9,True)[0]<0:ao+=1.
                    else:ao+=.22
                L+=sky*ao/nao;c+=area_of*(L+.03)
            img[y,x]=c/spp
    return img
class Sahne:
    def __init__(s,V,F,uv,nr,image,place=0.,mat=None,inner=None):
        T=V[F].astype(float);s.B,ix=bvh(T);s.T=T[ix];s.UV=uv[F][ix].astype(float);s.NS=nr[ix].astype(float);n=np.cross(s.T[:,1]-s.T[:,0],s.T[:,2]-s.T[:,0]);s.N=n/(np.linalg.norm(n,axis=1)[:,None]+1e-15);a=cv2.imread(image)[...,:3].astype(float)/255;s.X=a**2.2;s.M=np.zeros(len(F),int)[ix] if mat is None else mat[ix].astype(int);s.X2=s.X[:2,:2].copy() if inner is None else (cv2.imread(inner)[...,:3].astype(float)/255)**2.2;s.place=place
        s.layer_=.20/np.median(s.X.mean(2))                     # every texture at the same mean brightness
    def pull(s,goz,target_,fov,W=1600,H=900,spp=12,nao=3,sunlight=(-.55,-.62,.62),strength=3.1,gok=1.35,layer_=None):
        eye=np.array(goz,float);f=np.array(target_,float)-eye;f/=np.linalg.norm(f);r=np.cross(f,[0,0,1.]);r/=np.linalg.norm(r);u=np.cross(r,f);g=np.array(sunlight,float);g/=np.linalg.norm(g)
        i=pull(s.B,s.T,s.UV,s.N,s.NS,s.M,s.X2,s.X,eye,f,r,u,W,H,math.tan(math.radians(fov/2)),g,np.array([.86,.95,1.])*strength,np.array([1.08,1.,.92])*gok,spp,nao,s.place);i=i*.40
        i=i*(2.51*i+.03)/(i*(2.43*i+.59)+.14);return (np.clip(i,0,1)**(1/2.2)*255).astype('u1')
def load_(y):
    d=np.load(y);return d['V'].astype(float),d['F'],d['uv'].astype(float),d['nr'],json.loads(str(d['info']))

def square_(b,g):
    """fixed views: f = front at 1.65 m eye height, s = side, c = close from 1 m"""
    x,z=b['place'];w=max(b['break_width_m'],1.2);width=b['width']
    if g=='k':return dict(goz=(width/2,-width*.86,1.65),target_=(width/2,0,b['height']*.47),fov=63)
    if g=='d':return dict(goz=(x-.62,-.78,z+.12),target_=(x+.02,.08,z-.03),fov=58)
    return dict(goz=(x-w*1.15,-w*.92,1.62),target_=(x+w*.04,.05*w,z-.02),fov=52)
def render_views(y,image):
    import os
    d=np.load(y);V,F,uv,nr,b=load_(y);return Sahne(V,F,uv,nr,image,mat=d['mat'] if 'mat' in d else None,inner=y[:-4]+'_inner.png' if os.path.exists(y[:-4]+'_inner.png') else None),b
if __name__=='__main__':
    s,b=render_views(sys.argv[1],sys.argv[2])
    for g,a in(('k','front'),('y','side'),('d','1m')):cv2.imwrite(sys.argv[3]+'_%s.jpg'%a,s.pull(spp=20,nao=4,**square_(b,g)),[1,92])
