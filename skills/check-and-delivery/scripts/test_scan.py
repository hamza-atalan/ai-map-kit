"""Fault injection: a sound small scene must give nothing, each fault put in must be found by its own search, near its place."""
import numpy as np,scan,scene_io,sys
rg=np.random.RandomState(0)
def part(name,V,F,mat='stone',uv=None,own=True):
    p=scene_io.Part();p.o=None;p.name=name;p.path='R/'+name;p.V=np.array(V,float);p.F=np.array(F,'i8');p.N=None;p.UV=np.zeros((len(V),2),'f4') if uv is None else np.array(uv,'f4');p.C=None;p.mat=np.array([None if mat is None else mat]*len(F),object);p.own=own;p.lod=-1;p.flip=False;p.mesh=name;p.kind='draw';return p
BF=np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]])
def box(name,lo,hi,mat='stone',n=1,uvk=.4):          # own vertices per face; uv in metres * uvk
    V=[];F=[];U=[]
    lo,hi=np.array(lo,float),np.array(hi,float)
    for ax in range(3):
        for sg in(0,1):
            a,b=[(1,2),(2,0),(0,1)][ax];g=np.linspace(0,1,n+1);o=len(V)
            for s in g:
                for t in g:
                    q=np.zeros(3);q[ax]=hi[ax] if sg else lo[ax];q[a]=lo[a]+(hi[a]-lo[a])*s;q[b]=lo[b]+(hi[b]-lo[b])*t;V.append(q);U.append((q[a]*uvk,q[b]*uvk))
            for i in range(n):
                for j in range(n):
                    k=o+i*(n+1)+j;f=[[k,k+n+1,k+n+2],[k,k+n+2,k+1]];F+=f if sg else [x[::-1] for x in f]
    return part(name,V,F,mat,U)
def ground(holes=()):
    g=np.arange(-20,21.);X,Z=np.meshgrid(g,g);V=np.stack([X,X*0,Z],-1).reshape(-1,3);F=[]
    for j in range(40):
        for i in range(40):
            if (i,j) in holes:continue
            k=j*41+i;F+=[[k,k+41,k+42],[k,k+42,k+1]]
    p=part('TERRAIN',V,F,None,own=False);p.name=p.path='TERRAIN';return p
INFO=dict(cull=lambda k:'Off' if k=='iron' else 'Back',mat=lambda k:k,shader=lambda k:{'soil':'Soil','iron':'Iron','wood':'Wood','brick':'Uv'}.get(k,'Stone'))
uvuse=lambda w:np.array([m in('wood','brick','iron') for m in w.mname])[w.mid]
g=np.arange(-14,14.01,.25);FL=np.array([(x,0,z) for x in g for z in g])
def sound():
    P=[ground(),box('wallA',(-6,-.5,8),(6,4,9),n=6),box('wallB',(8,-.5,-6),(9,4,6),'brick',n=6),box('deck',(-6,-.5,-9),(0,.0,-5),'brick'),box('deck2',(0.0,-.5,-9),(5,.0,-5),'brick'),box('door',(-9,-.02,-2),(-8.9,2.2,-1),'wood',n=4),box('post',(-9.1,-.3,-1),(-8.8,2.4,-.7),'iron'),box('soil',(-12,-.4,8),(-9,.03,11),'soil')]
    P[3].V[:,1]+=.004;P[4].V[:,1]+=.004;return P,[p for p in P]
def drop(p,k):p.F=np.delete(p.F,k,0);p.mat=p.mat[:len(p.F)]
def near(p,n,c):                      # faces of p nearest to c
    return np.argsort(np.linalg.norm(p.V[p.F].mean(1)-c,axis=1))[:n]
def run(P,C,which=None):
    w=scan.World(P,**INFO);T=np.concatenate([p.V[p.F] for p in C]);cr=scan.Ray(T);cp=sum([[p.name]*len(p.F) for p in C],[])
    i,t=cr.hit(FL+[0,1.,0],np.repeat([[0,-1.,0]],len(FL),0));u=cr.hit(FL+[0,.3,0],np.repeat([[0,1.,0]],len(FL),0))[1];m=(t<1.4)&(t>.6)&(u>50);f=FL[m]-[0,1,0]*(t[m]-1)[:,None]
    m=np.ones(len(f),bool)
    for a in np.arange(8)*np.pi/4:m&=cr.hit(f+[0,1.,0],np.repeat([[np.cos(a),0,np.sin(a)]],len(f),0))[1]>.36
    f=f[m];V=scan.views(w,scan.eyes(w,f),500);r={}
    r['back face']=scan.backs(w,V);r['outside world']=scan.under(w,scan.views(w,scan.eyes(w,f,cam=False),500),(-19,19,-19,19));r['overlapping faces']=scan.flicker(w,V,uvuse);r['floating'],_=scan.hangs(w);r['inside stone']=scan.buried(w,('wood','iron'),('stone','brick'))
    for q in scan.picture(w,V,uvuse,('Soil','TERRAIN')):r.setdefault(q['kind'],[]).append(q)
    r['invisible barrier'],r['walk through'],r['floor offset']=scan.barrier(w,cr,cp,f);r['floor slot']=scan.slots(w,f);return {k:v for k,v in r.items() if v}
def case(fn):
    P,C=sound();a=fn(P,C);return a or (P,C)
def c_tear(P,C):q=P[1];drop(q,near(q,3,(0,1.5,8)))
def c_turn(P,C):q=P[1];q.F=q.F[:,::-1].copy()
def c_hole(P,C):P[0]=ground({(24,24)});C[0]=P[0]
def c_flick(P,C):P.append(box('plate',(-2,-.2,7.999),(1,2,8.5),'brick',n=2))
def c_hang(P,C):P.append(box('stone',(2,.3,2),(2.4,.6,2.4)))
def c_joint(P,C):P.append(box('chainpart',(2,1.3,7.2),(2.4,1.6,7.92)))
def c_bury(P,C):P.append(box('leaf',(3,-.1,8.2),(4.2,2.3,8.35),'wood',n=3))
def c_stretch(P,C):q=P[2];q.UV=q.UV*np.array([1,.12],'f4')
def c_scale(P,C):q=box('panel',(8-.05,.5,-1),(8.01,2.5,1),'brick',n=2,uvk=2.4);P.append(q)
def c_soil(P,C):q=P[7];q.V[:,1]=np.where(q.V[:,1]>0,2.6,q.V[:,1])
def c_inv(P,C):C.append(box('fence',(-3,0,1),(3,2,1.2)))
def c_thr(P,C):P.append(box('crate',(4,-.1,2),(5.2,1.2,3.2)))
def c_floor(P,C):q=box('slab',(-4,-.2,-3),(-1,.2,-1));P.append(q)
def c_slot(P,C):P[0]=ground({(i,j) for i in range(14,25) for j in range(11,15)});C[0]=P[0];P[4].V[:,0]+=.05;C.append(box('under',(-6,-.4,-9),(5.05,.0,-5)));P.append(box('low',(-6.5,-1.2,-9.5),(6,-1.,-4.5)))
CASES=[('tear (missing wall triangles)','back face',c_tear,(0,1.5,8)),('turned surface (wall inside out)','back face',c_turn,(0,1.5,8.5)),('floor hole, void below','outside world',c_hole,(4.5,0,4.5)),('flickering overlapping faces','overlapping faces',c_flick,(-.5,1,8)),
 ('floating stone, 30 cm','floating',c_hang,(2.2,.45,2.2)),('part 8 cm off the wall','floating',c_joint,(2.2,1.45,7.5)),('door sunk into the wall','inside stone',c_bury,(3.6,1.2,8.3)),('stretched picture case','stretched picture',c_stretch,(8,1.5,0)),('mismatched picture scale','picture scale',c_scale,(8,1.5,0)),
 ('soil stretched on a steep face','steep soil picture',c_soil,(-10,1.5,9)),('invisible barrier','invisible barrier',c_inv,(0,1,1)),('walk-through box','walk through',c_thr,(4.6,.7,2.6)),('floor shifted 20 cm','floor offset',c_floor,(-2.5,0,-2)),('open joint, 5 cm slot','floor slot',c_slot,(0,0,-7))]
if __name__=='__main__':
    ok=True;r=run(*sound());g=not r;ok&=g;print('ok  ' if g else 'BAD ','sound scene is quiet',{k:[(q['at'],q['n'],q['parts'][:1]) for q in v[:3]] for k,v in r.items()})
    def c_two(P,C):q=box('sheet',(-3,-.1,3),(0,2,3.3));k=np.flatnonzero(q.V[q.F].mean(1)[:,2]<3.001);q.F=np.concatenate([q.F[k],q.F[k][:,[0,2,1]]]);q.mat=q.mat[:len(q.F)];P.append(q);C.append(q)
    r=run(*case(c_two));g='back face' not in r and 'overlapping faces' not in r;ok&=g;print('ok  ' if g else 'BAD ','two-sided thin surface is quiet',list(r))
    def c_one(P,C):c_two(P,C);q=P[-1];q.F=q.F[:len(q.F)//2];q.mat=q.mat[:len(q.F)]
    r=run(*case(c_one));g='back face' in r;ok&=g;print('ok  ' if g else 'BAD ','same surface one-sided is caught',list(r))
    for name,kind,fn,at in CASES:
        r=run(*case(fn));h=[q for q in r.get(kind,[]) if np.linalg.norm((np.array(q['at'])-at)/[1+q['box'][0]/2,1+q['box'][1]/2,1+q['box'][2]/2])<2.2];ok&=bool(h);print('ok  ' if h else 'BAD ','%-34s -> %s'%(name,{k:(v[0]['at'],v[0]['n'],v[0].get('val')) for k,v in r.items()}))
    print('SELF TEST','PASSED' if ok else 'FAILED')
