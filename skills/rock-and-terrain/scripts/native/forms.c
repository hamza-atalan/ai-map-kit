// Rock and earth bodies as a field: > 0 is inside the body.
// Families: 0 stacked beds, 1 smooth slabs, 2 earth bank, 3 crag (tall beds with pillars).
#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API
#endif
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
typedef float F;
static inline uint32_t hs(int a,int b,int c,int s){uint32_t n=(uint32_t)a*73856093u^(uint32_t)b*19349663u^(uint32_t)c*83492791u^(uint32_t)s*2654435761u;n=(n^(n>>13))*1274126177u;n^=n>>16;n*=2246822519u;return n^(n>>13);}
static inline F h1(int a,int b,int c,int s){return (hs(a,b,c,s)&0xffffff)/16777215.f;}
static inline F sst(F a,F b,F x){F t=(x-a)/(b-a);t=t<0?0:t>1?1:t;return t*t*(3-2*t);}
static F vn(F x,F y,F z,int s){int i=floorf(x),j=floorf(y),k=floorf(z);F u=x-i,v=y-j,w=z-k;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);F r=0;for(int a=0;a<2;a++)for(int b=0;b<2;b++)for(int c=0;c<2;c++)r+=h1(i+a,j+b,k+c,s)*(a?u:1-u)*(b?v:1-v)*(c?w:1-w);return 2*r-1;}
static inline F smin(F a,F b,F k){F h=k-fabsf(a-b);h=h<0?0:h/k;return (a<b?a:b)-h*h*k*.25f;}
// nearest and second nearest cell in the plane, stretched along a direction: id hash and distance to the joint
static void cell(F x,F y,F sz,F asp,F ang,int s,F*id,F*joint,F*cx,F*cy){F c=cosf(ang),q=sinf(ang),u=(x*c+y*q)/sz/asp,v=(-x*q+y*c)/sz;int i=floorf(u),j=floorf(v);F d1=9e9,d2=9e9,bu=0,bv=0,su=0,sv=0;int bi=0,bj=0;for(int a=-1;a<2;a++)for(int b=-1;b<2;b++){F pu=i+a+.12f+.76f*h1(i+a,j+b,1,s),pv=j+b+.12f+.76f*h1(i+a,j+b,2,s);F du=(pu-u)*asp,dv=pv-v,d=du*du+dv*dv;if(d<d1){d2=d1;su=bu;sv=bv;d1=d;bu=pu;bv=pv;bi=i+a;bj=j+b;}else if(d<d2){d2=d;su=pu;sv=pv;}}F l=sqrtf((su-bu)*(su-bu)*asp*asp+(sv-bv)*(sv-bv));*joint=(d2-d1)/(2*l+1e-6f)*sz;*id=h1(bi,bj,3,s);*cx=(bu*asp*c-bv*q)*sz;*cy=(bu*asp*q+bv*c)*sz;}
// broken faces: every cell is a flat plane of its own, tilted at random; the jump between two cells is a chipped edge
static F ROUND=0;                                                      // 0 = hard cut faces, 1 = worn edges (the planes melt into each other)
API void set_round(F r){ROUND=r;}
static F fac(F x,F y,F z,F sz,int s){F u=x/sz,v=y/sz,w=z/sz;int i=floorf(u),j=floorf(v),k=floorf(w);F d1=9e9,r=0,D[27],R[27];int n=0;for(int a=-1;a<2;a++)for(int b=-1;b<2;b++)for(int c=-1;c<2;c++){F pu=u-(i+a+h1(i+a,j+b,k+c,s)),pv=v-(j+b+h1(i+a,j+b,k+c,s+1)),pw=w-(k+c+h1(i+a,j+b,k+c,s+2)),d=pu*pu+pv*pv+pw*pw;F p=h1(i+a,j+b,k+c,s+3)-.5f,q=h1(i+a,j+b,k+c,s+4)-.5f,t=h1(i+a,j+b,k+c,s+5)-.5f;F e=pu*p+pv*q+pw*t+.35f*(h1(i+a,j+b,k+c,s+6)-.5f);D[n]=d;R[n++]=e;if(d<d1){d1=d;r=e;}}
 if(ROUND<=0)return r*sz;F W=0,Q=0,kk=9.f/ROUND;for(int a=0;a<n;a++){F g=expf(-kk*(D[a]-d1));W+=g;Q+=g*R[a];}return Q/W*sz;}
// bed boundaries: irregular thickness between .55 and 1.45 of th
static int bed(F b,F th,int s,F*bot,F*top){int k=floorf(b/th);F e=(k+.42f*(h1(k,0,0,s)-.5f)*1.7f)*th,e2=(k+1+.42f*(h1(k+1,0,0,s)-.5f)*1.7f)*th;if(b<e){k--;e2=e;e=(k+.42f*(h1(k,0,0,s)-.5f)*1.7f)*th;}else if(b>=e2){k++;e=e2;e2=(k+1+.42f*(h1(k+1,0,0,s)-.5f)*1.7f)*th;}*bot=e;*top=e2;return k;}
F rock(int fam,F x,F y,F z,F G,F Gs,F S,F di,F ux,F uy,F ed,F P[],int s){ // ux = the highest ground close by; P: th, block, raise, dipx, dipy, ang
  F cs=1/sqrtf(1+S*S),wx=.62f*vn(x/3.7f,y/3.7f,z/3.7f,s+1)+.07f*vn(x/1.25f,y/1.25f,z/1.25f,s+2),wy=.62f*vn(x/3.7f,y/3.7f,z/3.7f,s+3)+.07f*vn(x/1.25f,y/1.25f,z/1.25f,s+4),fine=.02f*vn(x/.33f,y/.33f,z/.33f,s+6),fz=P[0]<1.3f?1.3f:P[0],fc=fam==2?0:.78f*fac(x+wx*.5f,y+wy*.5f,z*1.2f,1.05f*fz,s+40)+.62f*fac(x+wx*.3f,y,z*1.2f,.46f*fz,s+50);
  F gmin=(G+.10f-z)*cs,up=z-G;up=up<0?0:up;
  F de=di+(fam==2?.42f:.20f)*vn(x/1.5f,y/1.5f,z/1.2f,s+21)+(fam==2?.16f*vn(x/.55f,y/.55f,z/.5f,s+22):.7f*fc)-.38f*up+.10f;      // the side of a body leans in and is never a column
  if(de>di+.55f)de=di+.55f;
  if(fam==1){ // sheets that peel off along the slope: every sheet ends in a low step, the next one lies under it
    F q=Gs/(1.15f+.5f*vn(x/11.f,y/11.f,0,s+30))+1.25f*vn(x/6.f,y/6.f,0,s+8)+.22f*vn(x/1.9f,y/1.9f,0,s+9),k=floorf(q),f=q-k;F am=sst(-.45f,.35f,vn(x/4.5f,y/4.5f,k*3.1f,s+31));F st=(1-f)*sst(0.f,.07f,f)*(.35f+.65f*h1((int)k,3,1,s))*am;F id,jo,cx,cy;cell(x+wx*.7f,y+wy*.7f,8.f,1.7f,P[5],s+10,&id,&jo,&cx,&cy);F oj=sst(-.1f,.4f,vn(x/3.f,y/3.f,0,s+32));
    F E=(Gs>G?Gs:G)+.14f+P[2]*(.62f*st+.75f*(.5f+.5f*vn(x/9.f,y/9.f,0,s+12)))-.24f*oj*(1-sst(.0f,.18f,jo));F v=(E-z)*cs+.30f*fc+.012f*vn(x/.4f,y/.4f,z/.4f,s+33);v=smin(v,de*.85f,.9f);return v>gmin||di<.25f?v:gmin;}
  F b=z+P[3]*x+P[4]*y+.75f*vn(x/7.f,y/7.f,z/9.f,s+13)+.14f*vn(x/2.2f,y/2.2f,z/3.f,s+19)+(P[0]>5.f?.42f*P[0]*vn(x/17.f,y/17.f,z/40.f,s+71):0.f),bg=b-z,bot,top;int k=bed(b,P[0],s+14,&bot,&top);
  if(fam==2){ F lob=.80f*vn(x/2.6f,y/2.6f,0,s+15)+.30f*vn(x/.9f,y/.9f,0,s+16)+.07f*vn(x/.35f,y/.35f,z/.5f,s+23);F th=top-bot,v=(b-bot)/th,ov=.5f+.5f*vn(x/3.1f,y/3.1f,0,s+24),pr=(.16f+.42f*ov)*sst(.66f,.84f,v)-.26f*sst(.25f,.5f,v)*(1-sst(.62f,.8f,v))+(.55f-.3f*ov)*(1-sst(.0f,.42f,v))*(1-sst(.0f,.42f,v));F h=(G+bg-bot+.10f)/(S>.45f?S:.45f);F strat=.05f*vn(x/2.5f,y/2.5f,b*5.f,s+17)+.15f*vn(x/.7f,y/.7f,z/2.4f,s+18);F hi=ux+.05f,vv=(z-Gs)/(hi-Gs>.4f?hi-Gs:.4f),p2=(.20f+.40f*ov)*sst(.66f,.86f,vv)-.20f*sst(.2f,.45f,vv)*(1-sst(.62f,.8f,vv))+.45f*(1-ov)*(1-sst(0.f,.4f,vv));F w=h+pr+lob*.6f+strat,w2=.22f+p2+lob*.75f+strat-(z-G)/(S>.55f?S:.55f);w=w>w2?w:w2;if(P[1]>=11.5f){F cd=.55f*fac(x+wx*.4f,y+wy*.4f,z,.75f,s+62)+.5f*fac(x,y,z,.32f,s+66),br=sst(-.25f,.35f,vn(x/2.3f,y/2.3f,0,s+65));w=w-pr*br*.8f+1.1f*cd-.10f;}if(ed>-4&&P[1]>=10){ // earth banks, second round: 10 fluted wall under a thick turf lip, 11 soft slope with hanging turf, 12 broken bank with clods
      F q=vv<0?0:vv>1?1:vv,lip=1-q;F fl=vn(x/.95f+.3f*wx,y/.95f+.3f*wy,z/5.f,s+60)/.13f,f2=vn(x/.42f,y/.42f,z/3.f,s+61)/.13f;fl=1/(1+fl*fl);f2=1/(1+f2*f2);F clod=.55f*fac(x+wx*.4f,y+wy*.4f,z,.62f,s+62)+.5f*fac(x,y,z,.27f,s+66),edge=.38f*vn(x/1.5f,y/1.5f,0,s+63)+.16f*vn(x/.5f,y/.5f,0,s+64);
      if(P[1]<10.5f){F top_=sst(.66f,.76f,q);w=ed+.62f+edge+.34f*top_-(1-top_)*(.32f*fl+.15f*f2)+.75f*lip*lip*lip+.45f*clod*(1-top_)+.30f*vn(x/1.1f,y/1.1f,z/.9f,s+67)*(1-top_);}
      else if(P[1]<11.5f){F top_=sst(.80f,.92f,q);w=ed+.42f+edge*1.2f+.24f*top_+1.05f*powf(lip,1.35f)-.34f*fl*(1-top_)*q+.6f*clod*(1-top_)+.25f*vn(x/1.3f,y/1.3f,z/1.f,s+67)*(1-top_);}
      else {F br=sst(-.25f,.35f,vn(x/2.3f,y/2.3f,0,s+65));w=ed+.45f+edge*1.5f+.28f*sst(.76f,.88f,q)*(1-br)+br*(1.4f*powf(lip,1.2f)-.45f*q)+.35f*(1-br)*lip*lip+.95f*clod;}
      F t2=ux+(P[1]>11.5f?.35f*clod:0)-z,r2=smin(w,t2,.16f);r2=smin(r2,de+.2f,.4f);F g2=(uy-z)*cs;return r2>g2||di<.0f?r2:g2;}
    if(ed>-4){w2=ed+.10f+p2*1.15f+lob*.55f+strat;w=w2;}F t=ed>-4?1.f:top-b+.02f-.10f*vn(x/1.6f,y/1.6f,0,s+25);F lid=ux-z;t=t<lid?t:lid;F r=smin(w,t,ed>-4?.13f:.26f);r=smin(r,de,.5f);F gm=(uy-z)*cs;return r>gm||di<.0f?r:gm;}
  F id,jo,cx,cy;F bl=P[1]*(.75f+.6f*h1(k,1,1,s));cell(x+wx,y+wy,bl,1.45f,P[5]+.5f*(h1(k,2,2,s)-.5f),s+100+k*7,&id,&jo,&cx,&cy);int I=id*9999;
  F th=top-bot,ra=P[2]*id*th,tilt=.22f*((x-cx)*(id-.5f)+(y-cy)*(h1(I,1,1,s)-.5f)),SS=fam==3&&S>1.3f?1.3f:S,h=(G+bg+ra-bot)/(SS>.42f?SS:.42f)*.85f+(fam==3?.55f:0)+.50f*vn(x/4.4f,y/4.4f,z/3.6f,s+26)+.75f*fc;
  if(fam==3){F pi,pj,px,py;cell(x+wx*1.6f,y+wy*1.6f,5.2f,1.2f,P[5],s+500,&pi,&pj,&px,&py);h+=1.9f*(pi-.45f)-1.2f*(1-sst(.0f,.55f,pj));}   // pillars with gullies between
  h=h>2.6f?2.6f:h;
  F op=sst(-.60f,.10f,vn(x/3.2f,y/3.2f,z/1.5f,s+28)),oj=sst(-.15f,.4f,vn(x/2.3f,y/2.3f,z/2.6f,s+29));      // cracks open and close along their way
  F tp=top-b+tilt+.28f*fc-.12f*h1(I,2,2,s)*th,bt=b-bot+.04f+.30f*(1-op),rd=.34f*(th<1.3f?th:1.3f);
  F blk=smin(smin(h,tp,rd),smin(bt,jo+.02f+.45f*(1-oj),rd*.7f),rd*.7f);
  if(P[1]<2.5f){op*=.35f;oj*=.4f;}if(fam==3){op*=.55f;oj=.4f+.6f*oj;}F core=smin(h-.05f-.34f*op*(.4f+.6f*oj)*(.6f+.25f*P[0]),tp-.02f,.4f);F r=blk>core?blk:core;r+=fine;r=smin(r,de,.32f);
  return r>gmin||di<.25f?r:gmin; }
static F bil(const F*g,int w,int h,F u,F v){u=u<0?0:u>w-1.001f?w-1.001f:u;v=v<0?0:v>h-1.001f?h-1.001f:v;int i=u,j=v;F a=u-i,b=v-j;const F*p=g+j*w+i;return (p[0]*(1-a)+p[1]*a)*(1-b)+(p[w]*(1-a)+p[w+1]*a)*b;}
// tile nx,ny,nz from (x0,y0,z0), step vx; grids at step gs from (gx,gy)
API void tile(F*out,int nx,int ny,int nz,F x0,F y0,F z0,F vx,int fam,const F*G,const F*Gs,const F*S,const F*D,const F*U,const F*V,const F*EE,int w,int h,F gx,F gy,F gs,F*P,int seed){
 for(int i=0;i<nx;i++)for(int j=0;j<ny;j++){F x=x0+i*vx,y=y0+j*vx,u=(x-gx)/gs,v=(y-gy)/gs;F d=bil(D,w,h,u,v);F*o=out+(size_t)(i*ny+j)*nz;if(d<-1.2f){for(int k=0;k<nz;k++)o[k]=-1;continue;}F g=bil(G,w,h,u,v),g2=bil(Gs,w,h,u,v),s=bil(S,w,h,u,v),a=bil(U,w,h,u,v),b=bil(V,w,h,u,v),ed=bil(EE,w,h,u,v);for(int k=0;k<nz;k++){F z=z0+k*vx;if(z<g-.9f){o[k]=d>0?1:-.3f;if(d<=0)o[k]=d;continue;}F l1=g+5.5f,l2=g+5.5f+2.4f*(s<7.f?s:7.f),l3=a+1.2f;if(l2>l3)l2=l3;if(z>(l1>l2?l1:l2)){o[k]=-1;continue;}F r=rock(fam,x,y,z,g,g2,s,d,a,b,ed,P,seed);o[k]=r>1?1:r<-1?-1:r;}}}
