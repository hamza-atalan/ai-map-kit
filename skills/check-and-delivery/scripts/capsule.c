// Player capsule against a triangle soup (y up). gcc -O3 -march=native -ffast-math -shared -fPIC -o capsule.so capsule.c -lm
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef struct{float x,y,z;}v3;
static inline v3 S(v3 a,v3 b){return(v3){a.x-b.x,a.y-b.y,a.z-b.z};} static inline v3 A(v3 a,v3 b){return(v3){a.x+b.x,a.y+b.y,a.z+b.z};}
static inline v3 M(v3 a,float k){return(v3){a.x*k,a.y*k,a.z*k};} static inline float D(v3 a,v3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline v3 X(v3 a,v3 b){return(v3){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static v3*T;static int nt,*head,*item,nx,ny,nz;static float ox,oy,oz;static const float C=.5f;static int*stamp,tick;
static inline int ci(float v,float o,int n){int i=(int)floorf((v-o)/C);return i<0?0:i>=n?n-1:i;}
void build(const float*t,int n){free(T);free(head);free(item);free(stamp);nt=n;T=malloc(sizeof(v3)*3*(size_t)n);memcpy(T,t,sizeof(v3)*3*(size_t)n);float lo[3]={1e9,1e9,1e9},hi[3]={-1e9,-1e9,-1e9};
 for(int i=0;i<3*n;i++){float*p=(float*)&T[i];for(int k=0;k<3;k++){if(p[k]<lo[k])lo[k]=p[k];if(p[k]>hi[k])hi[k]=p[k];}}
 ox=lo[0]-.5;oy=lo[1]-.5;oz=lo[2]-.5;nx=(hi[0]-ox)/C+2;ny=(hi[1]-oy)/C+2;nz=(hi[2]-oz)/C+2;size_t N=(size_t)nx*ny*nz;head=calloc(N+1,4);stamp=calloc(n,4);tick=0;
 for(int pass=0;pass<2;pass++){ if(pass){int s=0;for(size_t i=0;i<=N;i++){int c=head[i];head[i]=s;s+=c;}item=malloc(4*(size_t)(s+1));}
  for(int i=0;i<n;i++){v3*p=T+3*i;float a0=fminf(p[0].x,fminf(p[1].x,p[2].x)),a1=fmaxf(p[0].x,fmaxf(p[1].x,p[2].x)),b0=fminf(p[0].y,fminf(p[1].y,p[2].y)),b1=fmaxf(p[0].y,fmaxf(p[1].y,p[2].y)),c0=fminf(p[0].z,fminf(p[1].z,p[2].z)),c1=fmaxf(p[0].z,fmaxf(p[1].z,p[2].z));
   v3 nn=X(S(p[1],p[0]),S(p[2],p[0]));float d=D(nn,p[0]);
   for(int z=ci(c0,oz,nz);z<=ci(c1,oz,nz);z++)for(int y=ci(b0,oy,ny);y<=ci(b1,oy,ny);y++)for(int x=ci(a0,ox,nx);x<=ci(a1,ox,nx);x++){
     v3 c={ox+(x+.5f)*C,oy+(y+.5f)*C,oz+(z+.5f)*C};if(fabsf(D(nn,c)-d)>.51f*C*(fabsf(nn.x)+fabsf(nn.y)+fabsf(nn.z)))continue;
     size_t k=((size_t)z*ny+y)*nx+x;if(!pass)head[k]++;else item[head[k]++]=i;}}
  if(pass){for(size_t i=N;i>0;i--)head[i]=head[i-1];head[0]=0;}}}
static v3 onT(v3 p,v3 a,v3 b,v3 c){v3 ab=S(b,a),ac=S(c,a),ap=S(p,a);float d1=D(ab,ap),d2=D(ac,ap);if(d1<=0&&d2<=0)return a;v3 bp=S(p,b);float d3=D(ab,bp),d4=D(ac,bp);if(d3>=0&&d4<=d3)return b;float vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0)return A(a,M(ab,d1/(d1-d3)));
 v3 cp=S(p,c);float d5=D(ab,cp),d6=D(ac,cp);if(d6>=0&&d5<=d6)return c;float vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0)return A(a,M(ac,d2/(d2-d6)));float va=d3*d6-d5*d4;if(va<=0&&(d4-d3)>=0&&(d5-d6)>=0)return A(b,M(S(c,b),(d4-d3)/((d4-d3)+(d5-d6))));
 float q=1/(va+vb+vc);return A(a,A(M(ab,vb*q),M(ac,vc*q)));}
static const float R=.35f,H=1.8f;
// push the capsule (feet at p) out; returns deepest remaining overlap, best ground normal in *g
static float solve(v3*p,float*g){float left=0;*g=-1;for(int it=0;it<10;it++){tick++;v3 best={0,0,0};float deep=1e-4f;
  int x0=ci(p->x-R,ox,nx),x1=ci(p->x+R,ox,nx),y0=ci(p->y-.02f,oy,ny),y1=ci(p->y+H,oy,ny),z0=ci(p->z-R,oz,nz),z1=ci(p->z+R,oz,nz);
  for(int z=z0;z<=z1;z++)for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){size_t k=((size_t)z*ny+y)*nx+x;for(int j=head[k];j<head[k+1];j++){int i=item[j];if(stamp[i]==tick)continue;stamp[i]=tick;v3*t=T+3*i;
    // capsule axis point nearest: a few steps of alternate projection
    float ya=p->y+R,yb=p->y+H-R;v3 s={p->x,ya,p->z},q;float bd=1e9;v3 bs=s,bq=s;for(int m=0;m<3;m++){s.y=m==0?ya:m==1?yb:.5f*(ya+yb);for(int r=0;r<4;r++){q=onT(s,t[0],t[1],t[2]);s.y=fminf(yb,fmaxf(ya,q.y));}v3 d=S(s,q);float l=D(d,d);if(l<bd){bd=l;bs=s;bq=q;}}
    if(bd<R*R){float l=sqrtf(bd);v3 n;if(l>1e-5f)n=M(S(bs,bq),1/l);else{n=X(S(t[1],t[0]),S(t[2],t[0]));float w=sqrtf(D(n,n));if(w<1e-9f)continue;n=M(n,1/w);}
      if(n.y>*g)*g=n.y;if(R-l>deep){deep=R-l;best=n;}}}}
  left=deep;if(deep<=1e-3f)break;*p=A(*p,M(best,deep));}return left;}
static int isfree(v3 p){float g;v3 q=p;return solve(&q,&g)<=.002f&&D(S(q,p),S(q,p))<.0009f;}
// one push: walk dir (dx,dz) for t seconds, step height st, jump height jh (0 none). returns 1 when it stands at the end
int go(float*pos,float dx,float dz,float t,float st,float jh,float slope){v3 p={pos[0],pos[1],pos[2]};float vy=jh>0?sqrtf(2*20*jh):-2,g=-1;int stand=0;float dt=.01f;int n=t/dt;float sl=cosf(slope*3.14159265f/180);
 for(int i=0;i<n+300;i++){float sp=i<n?5.f:0;v3 a=p;vy-=20*dt;if(vy<-30)vy=-30;
   v3 q=A(p,(v3){dx*sp*dt,0,dz*sp*dt});float gg;int stp=0;v3 b=q;solve(&b,&gg);
   if(stand&&sp>0){float want=sp*dt,got=(b.x-p.x)*dx+(b.z-p.z)*dz;if(got<want*.3f){v3 u=A(p,(v3){0,st,0});if(isfree(u)){v3 w=A(u,(v3){dx*.16f,0,dz*.16f});if(isfree(w)){float g2;v3 f=w;int ok=0;for(int s=0;s<(int)(st/.02f)+1;s++){v3 h=A(f,(v3){0,-.02f,0});solve(&h,&g2);if(g2>=sl){ok=1;f=h;break;}f=h;}if(ok&&f.y>p.y+.01f){b=f;stp=1;}}}}}
   if(!stp&&stand&&b.y>p.y&&gg>-1&&gg<sl)b=(v3){p.x,p.y,p.z};           // too steep to climb
   p=b;v3 f=A(p,(v3){0,vy*dt,0});float want=f.y;solve(&f,&g);
   if(vy<=0&&f.y>want+1e-4f&&g>=sl){stand=1;vy=-2;f.x=p.x;f.z=p.z;}else{stand=vy<=0&&g>=sl;if(vy>0&&f.y<want-1e-3f)vy=0;}
   p=f;if(p.y<-60)break;if(i>=n&&stand)break;if(i>=n+60&&fabsf(p.y-a.y)<1e-4f)break;}
 pos[0]=p.x;pos[1]=p.y;pos[2]=p.z;return stand;}
int overlap(float*pos){return !isfree((v3){pos[0],pos[1],pos[2]});}
