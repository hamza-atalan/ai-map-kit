"""Plain brown earth picture for banks, tileable 1024: clods and pebbles, no bands, no lines, no red. python earth_bank.py [folder]   -> Bank_C.png and Bank_H.png (default: current folder)."""
import pathlib,sys
import numpy as np,cv2
if sys.argv[1:] and sys.argv[1].startswith('-'):sys.exit(__doc__)
out=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '.');out.mkdir(parents=True,exist_ok=True)
r=np.random.RandomState(4);n=1024
def tn(cx,cy,o=4,g=.55):
    s=np.zeros((n,n),'f');a=1.;t=0
    for i in range(o):
        k=r.rand(cy*2**i,cx*2**i).astype('f');k=np.pad(k,2,mode='wrap');ky,kx=k.shape;M=np.float32([[ (kx-4)/n,0,1.5],[0,(ky-4)/n,1.5]]);s+=a*cv2.warpAffine(k,M,(n,n),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP);t+=a;a*=g
    return s/t
Y=np.arange(n)[:,None]/n;w=(tn(3,3)-.5)*.16+(tn(5,5)-.5)*.05+(tn(10,8)-.5)*.022;b=(Y+w)%1
N=34;e=np.sort(r.rand(N));v=r.rand(N);k=np.searchsorted(e,b)%N;val=v[k];d=np.minimum(np.abs(b-e[k]),np.abs(b-e[k-1]));d=np.minimum(d,1-d);ed=np.clip(1-d/.006,0,1)
cl=tn(5,5,5);c=np.array([.100,.074,.050])*(1-cl[...,None])*1.0+np.array([.128,.098,.069])*cl[...,None]
f=tn(48,48,4);g=tn(6,40,3);qq=tn(14,14,5);h=.5+.75*(qq-.5)+.45*(f-.5)
c=cv2.GaussianBlur(c.astype('f'),(0,0),1.5,sigmaY=3.5);c=c*(.62+.35*tn(4,4)[...,None])*(.95+.75*(h-.25))[...,None]
for _ in range(260):                       # pebbles in the gravel beds, of all sizes
    x,y=r.randint(0,n,2)
    if qq[y,x]<.5:continue
    a=int(2+r.exponential(5));q=(int(x),int(y));col=np.array([.17,.15,.125])*r.uniform(.6,1.25);
    for ox in(-n,0,n):
        for oy in(-n,0,n):
            if -40<x+ox<n+40 and -40<y+oy<n+40:cv2.ellipse(c,(q[0]+ox,q[1]+oy),(a+1,max(1,int(a*.65))),r.uniform(0,40)-20,0,360,(col*.45).tolist(),-1,cv2.LINE_AA);cv2.ellipse(c,(q[0]+ox,q[1]+oy-1),(a,max(1,int(a*.6))),0,0,360,col.tolist(),-1,cv2.LINE_AA)
s=np.where(c<.0031,c*12.92,1.055*np.clip(c,1e-6,1)**(1/2.4)-.055);cv2.imwrite(str(out/'Bank_C.png'),(np.clip(s,0,1)*255)[...,::-1].astype('u1'));cv2.imwrite(str(out/'Bank_H.png'),(np.clip(h,0,1)*255).astype('u1'))
