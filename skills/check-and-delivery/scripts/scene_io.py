"""Reads one export folder (format 1). Unity space: x, y up, z; triangles clockwise seen from the front."""
import json,os,numpy as np,glob
_k=os.path.join(os.path.dirname(os.path.abspath(__file__)),'folders.json')          # optional: {"new":{"D3":folder,..},"old":{..}}
_q=json.load(open(_k)) if os.path.exists(_k) else {};DIRS=_q.get('new',{});OLD=_q.get('old',{})
OFF_SHADERS=tuple(x for x in os.environ.get('SCENE_CULL_OFF','').split(',') if x)   # shader names drawn two-sided (Cull Off written in the file)
def jl(p):return [json.loads(l) for l in open(p,encoding='utf8')]
class Part:                                        # one drawn or collider mesh in the world
    __slots__=('o','name','path','V','F','N','UV','C','mat','own','lod','flip','mesh','kind')
class Scene:
    def __init__(s,d,lod0=True):
        s.d=d;s.man=json.load(open(d+'manifest.json'));s.meshes={m['key']:m for m in jl(d+'meshes.jsonl')};s.mats={m['key']:m for m in jl(d+'materials.jsonl')}
        s.tex={t['key']:t for t in jl(d+'textures.jsonl')};s.obj=jl(d+'objects.jsonl');s.groups=jl(d+'lodgroups.jsonl');s.T=json.load(open(d+'terrain.json'));s.trees=jl(d+'trees.jsonl');s.marks=jl(d+'markers.jsonl')
        s.raw={os.path.basename(f):np.memmap(f,'u1','r') for f in glob.glob(d+'geo_*.bin')};s.lodof={}
        for g in s.groups:
            for l,q in enumerate(g['levels']):
                for i in q['objects']:s.lodof[i]=min(l,s.lodof.get(i,9))
        s.cache={}
    def geo(s,k):
        if k in s.cache:return s.cache[k]
        m=s.meshes[k];r=s.raw[m['chunk']];L=m['layout'];n=m['vertices']
        def g(p,t,w,c):
            o=L[p];return None if o is None else np.frombuffer(r[o:o+c*w*np.dtype(t).itemsize].tobytes(),t).reshape(-1,w)
        idx=g('index','<u4',3,m['triangles']);sub=np.zeros(len(idx),'i4')
        for i,q in enumerate(m['submeshes']):sub[q['start']//3:(q['start']+q['count'])//3]=i
        s.cache[k]=(g('position','<f4',3,n),g('normal','<f4',3,n),g('uv0','<f4',2,n),g('color','u1',4,n),idx.astype('i8'),sub);return s.cache[k]
    def cull(s,mk):
        if mk is None:return 'Back'
        m=s.mats[mk];c=m['cull']
        if c!='unknown':return c
        a=m['shaderAsset'] or '';return 'Off' if any(x in a for x in OFF_SHADERS) else 'Back'
    def place(s,o,k,mats,kind,M=None):
        P,N,UV,C,F,sub=s.geo(k);M=np.array(M if M is not None else o['matrix'],float).reshape(3,4);p=Part();p.o=o;p.name=o['name'];p.path=o['path'];p.V=P@M[:,:3].T+M[:,3];p.flip=np.linalg.det(M[:,:3])<0
        p.F=F[:,[0,2,1]] if p.flip else F
        if N is not None:
            q=N@np.linalg.inv(M[:,:3]);p.N=q/np.maximum(np.linalg.norm(q,axis=1,keepdims=True),1e-9)
        else:p.N=None
        p.UV=UV;p.C=C;p.mat=np.array([(mats[min(i,len(mats)-1)] if mats else None) for i in range(max(1,sub.max()+1 if len(sub) else 1))],object)[sub] if len(sub) else np.array([],object)
        p.own=o['role']=='own';p.lod=s.lodof.get(o['id'],-1);p.mesh=s.meshes[k]['name'];p.kind=kind;return p
    def drawn(s,lods=(0,-1)):
        for o in s.obj:
            r=o.get('renderer')
            if o['active'] and r and r['enabled'] and s.lodof.get(o['id'],-1) in lods and s.meshes[r['mesh']]['triangles']:yield s.place(o,r['mesh'],r['materials'],'draw')
    def colliders(s):
        for o in s.obj:
            if not o['active']:continue
            for c in o['colliders']:
                if not c['enabled'] or c['trigger']:continue
                if c['type']=='mesh' and c['mesh'] and s.meshes[c['mesh']]['triangles']:yield s.place(o,c['mesh'],[None],'col')
                elif c['type'] in('box','sphere','capsule'):yield s.prim(o,c)
    def prim(s,o,c):
        q=np.array([[x,y,z] for x in(-.5,.5) for y in(-.5,.5) for z in(-.5,.5)]);F=np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]])
        if c['type']=='box':V=q*np.array(c['size'])+c['center']
        else:
            from numpy import sin,cos,pi
            r=c['radius'];h=max(0,c.get('height',0)/2-r) if c['type']=='capsule' else 0;a=np.linspace(0,2*pi,13)[:-1];b=np.linspace(-pi/2,pi/2,8);b=np.r_[b[:4],b[4:]];ro=[]
            for i,t in enumerate(b):
                for u in a:ro.append((r*cos(t)*cos(u),r*sin(t)+(-h if i<4 else h),r*cos(t)*sin(u)))
            V=np.array(ro);d=c.get('direction',1)
            if d==0:V=V[:,[1,0,2]]
            if d==2:V=V[:,[0,2,1]]
            V=V+c['center'];F=[]
            for i in range(7):
                for j in range(12):
                    x,y=i*12+j,i*12+(j+1)%12;F+=[(x,x+12,y),(y,x+12,y+12)]
            F=np.array(F)
            e=V[F];n=np.cross(e[:,1]-e[:,0],e[:,2]-e[:,0]);bad=(n*(e.mean(1)-V.mean(0))).sum(1)<0;F[bad]=F[bad][:,[0,2,1]]
        M=np.array(o['matrix'],float).reshape(3,4);p=Part();p.o=o;p.name=o['name'];p.path=o['path'];p.V=V@M[:,:3].T+M[:,3];p.flip=np.linalg.det(M[:,:3])<0;p.F=F[:,[0,2,1]] if p.flip else F
        p.N=p.UV=p.C=None;p.mat=np.array([None]*len(F),object);p.own=o['role']=='own';p.lod=-1;p.mesh=c['type'];p.kind='col';return p
    def terrain(s,box=None):
        T=s.T;n=T['heightRes'];h=np.fromfile(s.d+'terrain_heights.f32','<f4').reshape(n,n);H=np.fromfile(s.d+'terrain_holes.u8','u1').reshape(T['holesRes'],-1);st=T['size'][0]/(n-1);P=T['position']
        i0,i1,j0,j1=0,n-1,0,n-1
        if box:i0,i1,j0,j1=[int(np.clip(v,0,n-1)) for v in((box[0]-P[0])//st,(box[1]-P[0])//st+1,(box[2]-P[2])//st,(box[3]-P[2])//st+1)]
        X,Z=np.meshgrid(np.arange(i0,i1+1),np.arange(j0,j1+1));V=np.stack([X*st+P[0],h[j0:j1+1,i0:i1+1]+P[1],Z*st+P[2]],-1).reshape(-1,3).astype(float);w=i1-i0+1
        a=(np.arange(j1-j0)[:,None]*w+np.arange(i1-i0)[None]);ok=H[j0:j1,i0:i1]>0;a=a[ok];F=np.concatenate([np.stack([a,a+w,a+w+1],-1),np.stack([a,a+w+1,a+1],-1)])
        p=Part();p.o=None;p.name='TERRAIN';p.path='TERRAIN';p.V=V;p.F=F;p.N=p.UV=p.C=None;p.mat=np.array([None]*len(F),object);p.own=False;p.lod=-1;p.flip=False;p.mesh='TERRAIN';p.kind='draw';return p
