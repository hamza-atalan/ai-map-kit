"""Rotten board picture, drawn from nothing: decay follows the grain, no mark ever stands across it.
python wood.py <folder>   -> WoodRot_C.png and WoodRot_H.png (2048 x 1024, 8 boards, u along the grain)"""
import pathlib, sys
import cv2, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
def tex(seed,tone,cr,light):
    """boards: u = along the grain (4 m), v = 8 boards; lines always run along the length"""
    r=np.random.RandomState(seed);W,H=2048,1024;n=8;bh=H//n;I=np.zeros((H,W,3),'f');Hh=np.zeros((H,W),'f');ip=lambda a,w,h:cv2.resize(a.astype('f'),(w,h),interpolation=cv2.INTER_CUBIC)
    for b in range(n):
        X,Y=np.meshgrid(np.arange(W,dtype='f'),np.arange(bh,dtype='f'));warp=ip(r.rand(4,14),W,bh)*26+ip(r.rand(3,5),W,bh)*30
        for _ in range(r.randint(1,4)):      # knots bend the lines around them
            kx,ky=r.uniform(100,W-100),r.uniform(20,bh-20);d=np.exp(-(((X-kx)/95)**2+((Y-ky)/20)**2));warp+=d*np.sign(Y-ky+.1)*22;kn=np.exp(-(((X-kx)/17)**2+((Y-ky)/9)**2)*1.2);Hh[b*bh:(b+1)*bh]-=kn*.35
        y=Y+warp;l=np.interp(y.ravel(),np.arange(-80,bh+120),cv2.GaussianBlur(r.rand(1,bh+200).astype('f'),(0,0),1.1).ravel()).reshape(bh,W);l2=np.interp(y.ravel()*.35,np.arange(-80,bh+120),r.rand(bh+200)).reshape(bh,W);st=ip(r.rand(bh,40),W,bh)
        g=(l-.5)*1.5+(l2-.5)*.7+(st-.5)*.25;crk=np.zeros((bh,W),'u1')
        for _ in range(cr):
            x=r.uniform(-100,W-150);yy=r.uniform(8,bh-8);pt=[]
            for t in range(int(r.uniform(5,18))):pt.append((int(x+t*34),int(yy+3*np.sin(t*.6)+r.normal(0,1.0))))
            cv2.polylines(crk,[np.array(pt)],False,255,int(r.choice([1,2,2,3])),cv2.LINE_AA)
        c=cv2.GaussianBlur(crk,(0,0),.8).astype('f')/255;h=.55+.30*g-.75*c+Hh[b*bh:(b+1)*bh];e=np.minimum(Y,bh-1-Y);h-=np.clip(1-e/5,0,1)*.4;Hh[b*bh:(b+1)*bh]=h;big=ip(r.rand(3,9),W,bh)
        k=np.clip(.62+.75*(h-.5)+.35*(big-.5),.08,1.3)[...,None]*r.uniform(.85,1.12);col=np.array(tone)*(1+.06*r.normal(size=3));w=np.clip((h-.55)*2.2+(big-.45)*1.2,0,1)[...,None];I[b*bh:(b+1)*bh]=k*(col*(1-w)+np.array(light)*w)
    return I,Hh
def fb(r,w,h,cx,cy,o=4,g=.55):
    """soft noise, cells cx along the grain, cy across; stretched along the grain"""
    s=np.zeros((h,w),'f');a=1.;t=0
    for i in range(o):n=cv2.resize(r.rand(max(2,cy*2**i),max(2,cx*2**i)).astype('f'),(w,h),interpolation=cv2.INTER_CUBIC);s+=a*n;t+=a;a*=g
    return s/t
def rot(I,H,seed,am=.36):
    r=np.random.RandomState(seed);h,w=H.shape;n=8;bh=h//n;m=np.zeros((h,w),'f')
    for b in range(n):                                        # every board rots for itself: from its ends, edges and long cracks
        k=slice(b*bh,(b+1)*bh);Y=np.arange(bh,dtype='f')[:,None];e=np.minimum(Y,bh-1-Y)/bh
        q=fb(r,w,bh,7,3,4)+.10*np.clip(1-e/.22,0,1)*fb(r,w,bh,9,1,2)*2;gr=cv2.GaussianBlur(H[k],(0,0),6,sigmaY=.8);q=q+.42*(gr.mean()-gr)        # soft lines rot first, hard lines stay: the border runs along the lines
        t=np.quantile(q,1-am*r.uniform(.5,1.35));m[k]=np.clip((q-t)/.085,0,1)
    m=m*m*(3-2*m);cr=fb(r,w,h,40,60,3);wet=fb(r,w,h,6,20,3)
    I=I*(1-m*(.40+.22*wet))[...,None];I=I+(m*np.clip((cr-.54)*4,0,1)*.42)[...,None]*np.array([.070,.039,.020])
    fi=cv2.GaussianBlur(fb(r,w,h,60,512,1),(0,0),7,sigmaY=.6);f=np.clip((fi-.60)*6,0,1)*m;return I*(1-.5*f)[...,None],np.clip(H-.16*m-.30*f,0,1)

if __name__ == "__main__":
    from checks import comb_marks
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    I, H = tex(14, (.062, .041, .026), 12, (.108, .080, .054)); I, H = rot(I, H, 14)
    s = np.where(I < .0031, I * 12.92, 1.055 * np.clip(I, 1e-6, 1) ** (1 / 2.4) - .055)
    cv2.imwrite(str(out / "WoodRot_C.png"), (np.clip(s, 0, 1) * 255)[..., ::-1].astype("u1")); cv2.imwrite(str(out / "WoodRot_H.png"), (np.clip(H, 0, 1) * 255).astype("u1"))
    print("comb marks", comb_marks(out / "WoodRot_C.png"), "(limit 0)")
