"""Fault search on one section. World = all drawn LOD0 parts + terrain. Every search returns rows: kind, place, size, parts, text."""
import os,numpy as np,ctypes,collections,scene_io,json
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
D=ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),'libcontact.so'))
P=lambda a,t:a.ctypes.data_as(ctypes.POINTER(t))
class Ray:
    def __init__(s,T):
        s.s=rs.EmbreeScene();T=np.ascontiguousarray(T,'f4');s.m=TriangleMesh(s.s,T.reshape(-1,3),np.arange(len(T)*3,dtype='i4').reshape(-1,3))
    def hit(s,o,d,far=1e4):
        o=np.ascontiguousarray(o,'f4');d=np.ascontiguousarray(d,'f4');id_=np.empty(len(o),'i8');t=np.empty(len(o),'f4')
        for i in range(0,len(o),2000000):
            r=s.s.run(o[i:i+2000000],d[i:i+2000000],np.full(len(o[i:i+2000000]),far,'f4'),output=1);id_[i:i+2000000]=r['primID'];t[i:i+2000000]=r['tfar']
        t[id_<0]=np.inf;return id_,t
class World:
    def __init__(s,parts,mat,cull,shader):
        """mat(key)->name, cull(key)->Off/Back, shader(key)->file name"""
        s.parts=parts;T=[];pid=[];mk=[];N=[];C=[];UV=[]
        for i,p in enumerate(parts):
            T.append(p.V[p.F]);pid.append(np.full(len(p.F),i));mk+=list(p.mat)
            C.append(p.C[p.F] if p.C is not None else np.full((len(p.F),3,4),255,'u1'));UV.append(p.UV[p.F] if p.UV is not None else np.zeros((len(p.F),3,2),'f4'))
        s.T=np.concatenate(T);s.pid=np.concatenate(pid);s.C=np.concatenate(C);s.UV=np.concatenate(UV);keys=[None]+sorted({k for k in mk if k});ix={k:i for i,k in enumerate(keys)}
        s.mid=np.array([ix[k] for k in mk]);s.keys=keys;s.mname=['TERRAIN']+[mat(k) for k in keys[1:]];s.sh=['TERRAIN']+[shader(k) for k in keys[1:]];s.off=np.array([False]+[cull(k)=='Off' for k in keys[1:]])[s.mid]
        n=np.cross(s.T[:,1]-s.T[:,0],s.T[:,2]-s.T[:,0]);l=np.linalg.norm(n,axis=1);s.area=l/2;s.n=n/np.maximum(l,1e-12)[:,None];s.ray=Ray(s.T);s.own=np.array([p.own for p in parts])
        s.keep=l>1e-9;s.off=s.off|s.twins()
    def twins(s):
        """a triangle with its exact copy turned round (a doubled back side) is seen from both sides, so it is never an open back"""
        q=np.round(s.T*2000).astype('i8');h=q[...,0]*73856093^q[...,1]*19349663^q[...,2]*83492791;h=(h*h+h*2654435761).sum(1);o=np.argsort(h,kind='stable');g=h[o];r=np.zeros(len(o),bool)
        for k in(1,2,3):
            a,b=o[:-k],o[k:];m=(g[:-k]==g[k:])&((s.n[a]*s.n[b]).sum(1)<-.99);r[a[m]]=1;r[b[m]]=1
        return r
    def pick(s,names):return np.array([any(x in m for x in names) for m in s.mname])[s.mid]
    def shells(s):
        """bodies: vertices of one part welded at 1 mm"""
        if hasattr(s,'shell'):return s.shell,s.nsh
        s.shell=np.empty(len(s.T),'i4');b=0
        for i,p in enumerate(s.parts):
            m=np.flatnonzero(s.pid==i) if 0 else None
            _,inv=np.unique(np.round(p.V*1000).astype('i8'),axis=0,return_inverse=True);f=np.ascontiguousarray(inv.ravel()[p.F],'i4');o=np.empty(len(f),'i4');c=D.shells(P(f,ctypes.c_int),len(f),int(inv.max())+1,P(o,ctypes.c_int));s.shell[s.start(i):s.start(i)+len(f)]=o+b;b+=c
        s.nsh=b;return s.shell,b
    def start(s,i):
        if not hasattr(s,'st'):s.st=np.r_[0,np.cumsum([len(p.F) for p in s.parts])]
        return s.st[i]
def sphere(n):
    i=np.arange(n)+.5;y=1-2*i/n;a=np.pi*(1+5**.5)*i;r=np.sqrt(1-y*y);return np.stack([r*np.cos(a),y,r*np.sin(a)],-1)
def turn(d,rg):
    q=rg.normal(size=4);q/=np.linalg.norm(q);w,x,y,z=q;return d@np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def cluster(p,r):
    from scipy.spatial import cKDTree;from scipy.sparse.csgraph import connected_components;from scipy.sparse import coo_matrix
    if len(p)==0:return np.zeros(0,int)
    g=np.unique(np.floor(p/(r/2)).astype('i8'),axis=0,return_inverse=True);c=g[0]*(r/2);q=cKDTree(c).query_pairs(r,output_type='ndarray');k=connected_components(coo_matrix((np.ones(len(q)),(q[:,0],q[:,1])),(len(c),len(c))),False)[1] if len(q) else np.arange(len(c));return k[g[1].ravel()]
def eyes(w,floor,step=2.,cam=True,seed=1):
    """floor: walked points (x,y,z). one eye per step x step and level at 1.6 m, plus the camera 4.5 m behind and above where it is free"""
    k=np.unique(np.floor(floor/np.array([step,2.5,step])).astype('i8'),axis=0,return_index=True)[1];e=floor[k]+[0,1.6,0];out=[e]
    if cam:
        a=np.random.RandomState(seed).uniform(0,6.283,len(e));d=np.stack([np.cos(a)*.95,np.full(len(a),.31),np.sin(a)*.95],-1);t=w.ray.hit(e,d)[1];m=t>4.8;out.append((e+d*4.5)[m])
    return np.concatenate(out)
def views(w,E,n=600,seed=2):
    """rays from every eye; keeps what is needed by several searches"""
    rg=np.random.RandomState(seed);b=sphere(n);O=[];R=[]
    for e in E:O.append(np.repeat(e[None],n,0));R.append(turn(b,rg))
    O=np.concatenate(O).astype('f4');R=np.concatenate(R).astype('f4');i,t=w.ray.hit(O,R);return O,R,i,t
def onward(w,O,R,t,eps=2e-4):return w.ray.hit(O+R*(t+eps)[:,None],R)
def rows(w,kind,p,tri,r,least,extra=None,text=''):
    out=[]
    if len(p)==0:return out
    k=cluster(p,r)
    for c in range(k.max()+1):
        m=np.flatnonzero(k==c)
        if len(m)<least:continue
        own=w.own[w.pid[tri[m]]]
        if own.mean()<.5 and not own.sum()>=least:continue
        q=collections.Counter(w.parts[x].path.split('/')[-1]+'|'+w.mname[y] for x,y in zip(w.pid[tri[m]],w.mid[tri[m]]));out.append(dict(kind=kind,at=np.median(p[m],0).round(2).tolist(),box=(p[m].max(0)-p[m].min(0)).round(2).tolist(),n=int(len(m)),parts=q.most_common(4),val=None if extra is None else float(np.median(extra[m])),top=None if extra is None else float(extra[m].max()),text=text))
    return sorted(out,key=lambda x:-x['n'])
# --------------------------------------------------------------- 1 holes and turned faces, 1b rays that leave the world downwards
def backs(w,V,least=6,far=.05):
    O,R,i,t=V;h=i>=0;f=np.zeros(len(i),bool);f[h]=(w.n[i[h]]*R[h]).sum(1)>.02;f[h]&=~w.off[i[h]]&w.keep[i[h]];m=np.flatnonzero(f)
    j,u=onward(w,O[m],R[m],t[m]);u=np.minimum(u,99);k=u>far;m=m[k];p=O[m]+R[m]*t[m][:,None];r=rows(w,'back face',p,i[m],1.,least,u[k],'back side seen first; value = free depth behind it (m)')
    for q in r:
        s=[x for x in q['parts']];q['free']=q['val']
    return r
def under(w,V,area,least=3):
    """area x0,x1,z0,z1: the ray must pass foot level inside it"""
    O,R,i,t=V;m=np.flatnonzero((i<0)&(R[:,1]<-.05));q=O[m]+R[m]*(1.6/-R[m][:,1])[:,None];m=m[(q[:,0]>area[0])&(q[:,0]<area[1])&(q[:,2]>area[2])&(q[:,2]<area[3])];q=O[m]+R[m]*(1.6/-R[m][:,1])[:,None];k=cluster(q,1.5) if len(m) else [];return [dict(kind='outside world',at=q[k==c].mean(0).round(1).tolist(),n=int((k==c).sum()),parts=[],box=(q[k==c].max(0)-q[k==c].min(0)).round(1).tolist(),eye=O[m][k==c][0].round(1).tolist(),text='rays from 1.6 m through this floor spot hit nothing at all') for c in range(max(k)+1 if len(m) else 0) if (k==c).sum()>=least]
# --------------------------------------------------------------- 2 flicker: two faces in one plane
def flicker(w,V,uvuse,least=5,tol=.003):
    O,R,i,t=V;h=np.flatnonzero((i>=0)&(t<40));c=-(w.n[i[h]]*R[h]).sum(1);h=h[(c>.3)|((c<-.3)&w.off[i[h]])];j,u=onward(w,O[h],R[h],t[h],1e-4);g=j>=0;h,j,u=h[g],j[g],u[g];a=i[h]
    co=np.abs((w.n[a]*R[h]).sum(1));same=(w.n[a]*w.n[j]).sum(1)>.9995;d=(u+1e-4)*co;sh=w.shells()[0];m=(d<tol)&same&(sh[a]!=sh[j])
    U=uvuse(w);m&=(w.mid[a]!=w.mid[j])|U[a]|U[j]
    ow=w.own[w.pid];a=np.where(ow[a],a,j);return rows(w,'overlapping faces',O[h][m]+R[h][m]*t[h][m][:,None],a[m],1.,least,d[m]*1000,'two faces in one plane, different picture; value = mm apart')
# --------------------------------------------------------------- 3 nothing hangs
def hangs(w,tol=.02,gap=.04,reach=1.5,skip=('Ember','Coal','Ivy')):
    b,n=w.shells();T=np.ascontiguousarray(w.T,'f4').reshape(-1,9);b=np.ascontiguousarray(b,'i4');uf=np.empty(n,'i4');r=D.touch(P(T,ctypes.c_float),P(b,ctypes.c_int),len(T),n,ctypes.c_float(tol),ctypes.c_float(.5),P(uf,ctypes.c_int),None,None,ctypes.c_float(0));assert r==0
    ar=np.zeros(n);np.add.at(ar,b,w.area);g=np.zeros(n);np.add.at(g,uf,ar);ter=[uf[b[w.start(i)]] for i,p in enumerate(w.parts) if p.name=='TERRAIN' and len(p.F)];base=set(ter)|{int(g.argmax())};lo=~np.isin(uf,list(base));ask=lo.astype('u1');dist=np.empty(n,'f4')
    r=D.touch(P(T,ctypes.c_float),P(b,ctypes.c_int),len(T),n,ctypes.c_float(tol),ctypes.c_float(.5),P(uf,ctypes.c_int),P(ask,ctypes.c_ubyte),P(dist,ctypes.c_float),ctypes.c_float(reach));out=[]
    f=np.flatnonzero(ask[b]);u=uf[b[f]];o=np.argsort(u,kind='stable');f,u=f[o],u[o];cut=np.flatnonzero(np.diff(u))+1
    for q in np.split(f,cut) if len(f) else []:
        d=float(dist[np.unique(b[q])].min())
        if d<=gap or not w.own[w.pid[q]].any():continue
        v=w.T[q].reshape(-1,3);nm=collections.Counter(w.parts[x].path.split('/')[-1]+'|'+w.mname[y] for x,y in zip(w.pid[q],w.mid[q]))
        if all(any(s in k for s in skip) for k in nm):continue
        out.append(dict(kind='floating',at=((v.max(0)+v.min(0))/2).round(2).tolist(),box=(v.max(0)-v.min(0)).round(2).tolist(),n=int(len(q)),parts=nm.most_common(3),val=round(d,3),text='nearest other surface (m), %g = that far or more'%reach))
    return sorted(out,key=lambda x:-max(x['box'])),len(np.unique(uf))
# --------------------------------------------------------------- 4 things inside stone
def buried(w,things,stone,deep=.05,per=400,share=0.):
    b,_=w.shells();th=w.pick(things);st=w.pick(stone);sr=Ray(w.T[st]);sn=w.n[st];d=np.array([[1,.03,.02],[-1,.02,.03],[.02,1,.03],[.03,-1,.02],[.03,.02,1],[.02,.03,-1]],float);d/=np.linalg.norm(d,axis=1)[:,None];out=[];rg=np.random.RandomState(4)
    for i,p in enumerate(w.parts):
        a=w.start(i);q=np.arange(a,a+len(p.F));q=q[th[q]]
        if not p.own or len(q)==0:continue
        k=rg.choice(q,per,p=w.area[q]/w.area[q].sum());r=np.sort(rg.rand(per,2),1);v=w.T[k];x=v[:,0]*r[:,:1]+v[:,1]*(r[:,1:]-r[:,:1])+v[:,2]*(1-r[:,1:]);cnt=np.zeros(per);near=np.full(per,9.)
        for e in d:
            h,t=sr.hit(x,np.repeat(e[None],per,0),30);ok=h>=0;bk=np.zeros(per,bool);bk[ok]=(sn[h[ok]]@e)>0;cnt+=bk;near=np.minimum(near,np.where(bk,t,9))
        m=(cnt>=6)&(near>deep)
        if m.mean()>max(share,.01):out.append(dict(kind='inside stone',at=x[m].mean(0).round(2).tolist(),box=(x[m].max(0)-x[m].min(0)).round(2).tolist(),n=int(m.sum()),parts=[(p.path.split('/')[-1],len(q))],val=float(near[m].max()),share=float(m.mean()),text='share of its surface inside stone; value = depth (m)'))
    return sorted(out,key=lambda x:-x['share'])
# --------------------------------------------------------------- 5 pictures stretched or out of scale
def picture(w,V,uvuse,top,least=6,an=3.5,scale=3.,flat=2.6):
    """uvuse(w)-> bool per triangle: drawn by its uv; top: shaders projected from above"""
    O,R,i,t=V;f=i>=0;f[f]=(w.n[i[f]]*R[f]).sum(1)<0;v=np.flatnonzero(f&(t<30));tri=i[v];U=uvuse(w);T,u=w.T,w.UV
    e1,e2=T[:,1]-T[:,0],T[:,2]-T[:,0];l1=np.maximum(np.linalg.norm(e1,axis=1),1e-9);x=e1/l1[:,None];y=np.cross(w.n,x);a=l1;b=(e2*x).sum(1);c=(e2*y).sum(1);c=np.where(abs(c)<1e-9,1e-9,c);d1,d2=u[:,1]-u[:,0],u[:,2]-u[:,0]
    J00,J10=d1[:,0]/a,d1[:,1]/a;J01=(d2[:,0]-J00*b)/c;J11=(d2[:,1]-J10*b)/c;E=(J00**2+J01**2+J10**2+J11**2)/2;F=np.sqrt(np.maximum(E**2-(J00*J11-J01*J10)**2,0));s1=np.sqrt(E+F);s2=np.sqrt(np.maximum(E-F,0));ani=s1/np.maximum(s2,1e-6);den=np.sqrt(s1*s2)
    out=[];m=U[tri]&(w.area[tri]>2e-4);g=m&(ani[tri]>an);p=O[v]+R[v]*t[v][:,None];out+=rows(w,'stretched picture',p[g],tri[g],.8,least,np.minimum(ani[tri[g]],99),'picture longer one way than the other, times')
    for k in np.unique(w.mid[tri[m]]):
        q=m&(w.mid[tri]==k)&(ani[tri]<=an);
        if q.sum()<50:continue
        md=np.median(den[tri[q]]);r=np.maximum(den[tri]/md,md/np.maximum(den[tri],1e-6));g=q&(r>scale);out+=rows(w,'picture scale',p[g],tri[g],.8,least,np.minimum(den[tri[g]]/md,99),'picture density against the usual of '+w.mname[k])
    tp=np.array([any(x in s for x in top) for s in w.sh])[w.mid];q=1/np.maximum(abs(w.n[:,1]),.01);g=tp[tri]&(q[tri]>flat);out+=rows(w,'steep soil picture',p[g],tri[g],1.5,least*2,np.minimum(q[tri[g]],99),'ground picture laid from above on a steep face, stretch')
    return out
# --------------------------------------------------------------- 6 invisible barrier / walk through / floor offset
def barrier(w,cr,cpart,floor,least=6,step=1.):
    k=np.unique(np.floor(floor/np.array([step,2.5,step])).astype('i8'),axis=0,return_index=True)[1];f=floor[k];O=[];R=[]
    for h in(.45,1.,1.6):
        for a in np.arange(16)*np.pi/8+.05:O.append(f+[0,h,0]);R.append(np.repeat([[np.cos(a),0,np.sin(a)]],len(f),0))
    O,R=np.concatenate(O),np.concatenate(R);ci,ct=cr.hit(O,R);vi,vt=w.ray.hit(O,R);b=sphere(26)
    def empty(ray,p,r):
        e=np.ones(len(p),bool)
        for d in b:e&=ray.hit(p,np.repeat(d[None],len(p),0),r)[0]<0
        return e
    m=np.flatnonzero((ct<4)&(ct+.35<vt));p=O[m]+R[m]*ct[m][:,None];e=empty(w.ray,p-R[m]*.02,.4);m,p=m[e],p[e];inv=[]
    kk=cluster(p,.8)
    for c in range(kk.max()+1 if len(kk) else 0):
        q=kk==c
        if q.sum()>=least:inv.append(dict(kind='invisible barrier',at=p[q].mean(0).round(2).tolist(),box=(p[q].max(0)-p[q].min(0)).round(2).tolist(),n=int(q.sum()),parts=collections.Counter(cpart[x] for x in ci[m[q]]).most_common(3),own=True,text='collider without a drawn surface within 40 cm'))
    m=np.flatnonzero((vt<3)&(vt+.5<ct));p=O[m]+R[m]*vt[m][:,None];e=empty(cr,p+R[m]*.02,.4);m,p=m[e],p[e];thr=rows(w,'walk through',p,vi[m],1.,least,None,'drawn surface without a collider within 40 cm')
    q=np.unique(np.floor(floor/np.array([.5,2.5,.5])).astype('i8'),axis=0,return_index=True)[1];f=floor[q];dn=np.repeat([[0,-1.,0]],len(f),0);ci,ct=cr.hit(f+[0,.9,0],dn);vi,vt=w.ray.hit(f+[0,.9,0],dn);d=ct-vt;g=(abs(d)>.10)&(ct<1.6);fl=rows(w,'floor offset',(f-[0,0,0])[g],np.maximum(vi[g],0),.9,3,d[g],'drawn floor above (+) or below (-) the floor one walks on (m)')
    return inv,thr,fl
# --------------------------------------------------------------- 7 slots in floors, shifted joints
def slots(w,floor,cell=.25,least=12,drop=.3,wide=.11):
    s=.025;n=int(cell/s);out=[]
    up=np.array([0,.7,0])
    for ax in(0,2):
        a=np.zeros(3);a[ax]=1;off=(np.arange(-5,n+5)*s);P0=(floor[:,None]+up+off[None,:,None]*a).reshape(-1,3);i,t=w.ray.hit(P0,np.repeat([[0,-1.,0]],len(P0),0),8);h=np.where(np.isfinite(t),.7-t,-7.).reshape(len(floor),-1);i=i.reshape(h.shape);k=5
        for c in range(k,h.shape[1]-k):
            l=h[:,c-k:c].max(1);r=h[:,c+1:c+k+1].max(1);m=np.flatnonzero((np.minimum(l,r)-h[:,c]>drop)&(abs(l-r)<.06)&(abs(l)<.3))
            if len(m):out.append((floor[m]+a*off[c]+np.array([0,1,0])*l[m][:,None],i[m,c-k],np.minimum(l,r)[m]-h[m,c]))
    if not out:return []
    p=np.concatenate([o[0] for o in out]);i=np.concatenate([o[1] for o in out]);d=np.concatenate([o[2] for o in out]);r=rows(w,'floor slot',p,np.maximum(i,0),.3,least,d,'narrow slot in a floor, value = depth (m)');return [q for q in r if max(q['box'][0],q['box'][2])>.4]
