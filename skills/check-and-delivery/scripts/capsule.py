import os,ctypes,numpy as np,math,collections
L=ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),'libcapsule.so'));fp=ctypes.POINTER(ctypes.c_float);L.build.argtypes=[fp,ctypes.c_int];L.go.argtypes=[fp]+[ctypes.c_float]*6;L.overlap.argtypes=[fp]
def build(tri):
    t=np.ascontiguousarray(tri,'f4');L.build(t.ctypes.data_as(fp),len(t))
def go(p,a,t=.12,st=.3,jh=0.,sl=45.):
    b=(ctypes.c_float*3)(*p);ok=L.go(b,math.cos(a),math.sin(a),t,st,jh,sl);return (b[0],b[1],b[2]),bool(ok)
def drop(p):return go(p,0,0.)
def out(p,known,jump=0.,limit=160,low=-59,step=.3):
    """push a body about from p until it stands on ground that known(x,y,z) accepts. True, number of places tried, places"""
    q,_=drop(p);Q=collections.deque([q]);seen={(round(q[0]*5),round(q[1]*4),round(q[2]*5))};n=0
    while Q and n<limit:
        q=Q.popleft();n+=1
        if known(*q) :return True,n,seen
        for k in range(8):
            for (t,j) in((.12,0.),(.3,0.))+(((.35,jump),) if jump else ()):
                r,ok=go(q,k*math.pi/4,t,step,j)
                if r[1]<low:continue
                c=(round(r[0]*5),round(r[1]*4),round(r[2]*5))
                if c not in seen:seen.add(c);Q.append(r)
    return n>=limit,n,seen
if __name__=='__main__':
    def quad(a,b,c,d):return [[a,b,c],[a,c,d]]
    def boxt(x0,y0,z0,x1,y1,z1):
        v=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)];return [[v[i] for i in f] for f in((0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3))]
    F=quad((-10,0,-10),(10,0,-10),(10,0,10),(-10,0,10))
    def pit(h):return F+boxt(-1.2,0,-1.2,-.8,h,1.2)+boxt(.8,0,-1.2,1.2,h,1.2)+boxt(-1.2,0,-1.2,1.2,h,-.8)+boxt(-1.2,0,.8,1.2,h,1.2)
    far=lambda x,y,z:max(abs(x),abs(z))>1.8 and y<.1
    for h,j,want in((.2,0,True),(.28,0,True),(.5,0,False),(.5,.9,True),(.8,.9,True),(1.3,.9,False)):
        build(pit(h));r=out((0,.5,0),far,j);print('ok ' if r[0]==want else 'BAD','pit %.2f jump %.1f -> out %s (%d places)'%(h,j,r[0],r[1]))
    for deg,want in((30,True),(42,True),(50,False)):
        t=math.tan(math.radians(deg));w=3;R=quad((0,0,-w),(6,6*t,-w),(6,6*t,w),(0,0,w))+quad((-3,0,-w),(0,0,-w),(0,0,w),(-3,0,w));build(R);p=(-1,.2,0)
        for _ in range(9):p,_k=go(p,0.,.12)
        print('ok ' if (p[1]>1.5)==want else 'BAD','slope %d climbs %s y %.2f'%(deg,p[1]>1.5,p[1]))
    build(F);p,ok=go((0,0.01,0),0.,1.);print('ok ' if ok and abs(p[0]-5)<.2 and abs(p[1])<.02 else 'BAD','flat run',p)
