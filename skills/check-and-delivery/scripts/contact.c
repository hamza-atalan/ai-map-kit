// Bodies (welded shells) of a triangle soup: which ones touch, and how far a loose group is from the rest.
// tri: 9 floats per triangle; body: body id per triangle. uf[] out: group id per body after joining all bodies closer than tol.
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <stdio.h>
typedef struct{float x,y,z;}v3;
static inline v3 S(v3 a,v3 b){return(v3){a.x-b.x,a.y-b.y,a.z-b.z};} static inline v3 A(v3 a,v3 b){return(v3){a.x+b.x,a.y+b.y,a.z+b.z};}
static inline v3 M(v3 a,float k){return(v3){a.x*k,a.y*k,a.z*k};} static inline float D(v3 a,v3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline v3 X(v3 a,v3 b){return(v3){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static v3 onT(v3 p,v3 a,v3 b,v3 c){v3 ab=S(b,a),ac=S(c,a),ap=S(p,a);float d1=D(ab,ap),d2=D(ac,ap);if(d1<=0&&d2<=0)return a;v3 bp=S(p,b);float d3=D(ab,bp),d4=D(ac,bp);if(d3>=0&&d4<=d3)return b;float vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0)return A(a,M(ab,d1/(d1-d3)));
 v3 cp=S(p,c);float d5=D(ab,cp),d6=D(ac,cp);if(d6>=0&&d5<=d6)return c;float vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0)return A(a,M(ac,d2/(d2-d6)));float va=d3*d6-d5*d4;if(va<=0&&(d4-d3)>=0&&(d5-d6)>=0)return A(b,M(S(c,b),(d4-d3)/((d4-d3)+(d5-d6))));
 float s=va+vb+vc;if(fabsf(s)<1e-20f)return a;float q=1/s;return A(a,A(M(ab,vb*q),M(ac,vc*q)));}
static float ss(v3 p1,v3 q1,v3 p2,v3 q2){v3 d1=S(q1,p1),d2=S(q2,p2),r=S(p1,p2);float a=D(d1,d1),e=D(d2,d2),f=D(d2,r),s,t;const float E=1e-12f;if(a<=E&&e<=E)return D(r,r);if(a<=E){s=0;t=f/e;t=t<0?0:t>1?1:t;}else{float c=D(d1,r);if(e<=E){t=0;s=-c/a;s=s<0?0:s>1?1:s;}else{float b=D(d1,d2),den=a*e-b*b;s=den>E?(b*f-c*e)/den:0;s=s<0?0:s>1?1:s;t=(b*s+f)/e;if(t<0){t=0;s=-c/a;s=s<0?0:s>1?1:s;}else if(t>1){t=1;s=(b-c)/a;s=s<0?0:s>1?1:s;}}}v3 c=S(A(p1,M(d1,s)),A(p2,M(d2,t)));return D(c,c);}
static int cut(v3 p,v3 q,v3*t){v3 e1=S(t[1],t[0]),e2=S(t[2],t[0]),d=S(q,p),h=X(d,e2);float a=D(e1,h);if(fabsf(a)<1e-14f)return 0;float f=1/a;v3 s=S(p,t[0]);float u=f*D(s,h);if(u<0||u>1)return 0;v3 k=X(s,e1);float v=f*D(d,k);if(v<0||u+v>1)return 0;float w=f*D(e2,k);return w>=0&&w<=1;}
static float tt(v3*a,v3*b,float lim2){float m=1e9;for(int i=0;i<3;i++){v3 q=onT(a[i],b[0],b[1],b[2]);v3 d=S(a[i],q);m=fminf(m,D(d,d));q=onT(b[i],a[0],a[1],a[2]);d=S(b[i],q);m=fminf(m,D(d,d));}if(m<=lim2)return m;
 for(int i=0;i<3;i++)if(cut(a[i],a[(i+1)%3],b)||cut(b[i],b[(i+1)%3],a))return 0;for(int i=0;i<3;i++)for(int j=0;j<3;j++)m=fminf(m,ss(a[i],a[(i+1)%3],b[j],b[(j+1)%3]));return m;}
static int*pa;static int fnd(int a){while(pa[a]!=a)a=pa[a]=pa[pa[a]];return a;}
// ask: per body 1 = wanted (loose candidate) ; result dist2 per body: smallest distance to a body of another group (only when ask)
int touch(const float*tr,const int*body,int n,int nb,float tol,float C,int*uf,const unsigned char*ask,float*dist,float reach){
 v3*T=(v3*)tr;float lo[3]={1e9,1e9,1e9},hi[3]={-1e9,-1e9,-1e9};for(int i=0;i<3*n;i++){float*p=(float*)&T[i];for(int k=0;k<3;k++){if(p[k]<lo[k])lo[k]=p[k];if(p[k]>hi[k])hi[k]=p[k];}}
 float g=ask?reach:tol;int nx=(hi[0]-lo[0]+2*g)/C+3,ny=(hi[1]-lo[1]+2*g)/C+3,nz=(hi[2]-lo[2]+2*g)/C+3;size_t N=(size_t)nx*ny*nz;if(N>900000000u)return -1;
 // hashed cells
 size_t HB=1;while(HB<(size_t)n*4)HB<<=1;int*head=calloc(HB+1,4),*it=0;
 #define HH(x,y,z) ((((size_t)(x)*73856093u)^((size_t)(y)*19349663u)^((size_t)(z)*83492791u))&(HB-1))
 #define LOOP(ii,gg,code) {v3*p=T+3*(ii);int x0=(fminf(p[0].x,fminf(p[1].x,p[2].x))-(gg)-lo[0]+g)/C,x1=(fmaxf(p[0].x,fmaxf(p[1].x,p[2].x))+(gg)-lo[0]+g)/C,y0=(fminf(p[0].y,fminf(p[1].y,p[2].y))-(gg)-lo[1]+g)/C,y1=(fmaxf(p[0].y,fmaxf(p[1].y,p[2].y))+(gg)-lo[1]+g)/C,z0=(fminf(p[0].z,fminf(p[1].z,p[2].z))-(gg)-lo[2]+g)/C,z1=(fmaxf(p[0].z,fmaxf(p[1].z,p[2].z))+(gg)-lo[2]+g)/C;\
  v3 nn=X(S(p[1],p[0]),S(p[2],p[0]));float dd=D(nn,p[0]),rr=(.5f*C)*(fabsf(nn.x)+fabsf(nn.y)+fabsf(nn.z))+(gg)*sqrtf(D(nn,nn));for(int z=z0;z<=z1;z++)for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){v3 c={lo[0]-g+(x+.5f)*C,lo[1]-g+(y+.5f)*C,lo[2]-g+(z+.5f)*C};if(fabsf(D(nn,c)-dd)>rr*1.01f)continue;code}}
 for(int i=0;i<n;i++)LOOP(i,0,{head[HH(x,y,z)]++;})
 {int s=0;for(size_t i=0;i<=HB;i++){int c=head[i];head[i]=s;s+=c;}it=malloc(4*(size_t)(s+1));}
 for(int i=0;i<n;i++)LOOP(i,0,{it[head[HH(x,y,z)]++]=i;})
 for(size_t i=HB;i>0;i--)head[i]=head[i-1];head[0]=0;
 float t2=tol*tol;pa=uf;
 if(!ask){for(int i=0;i<nb;i++)uf[i]=i;
  for(int i=0;i<n;i++){int bi=body[i];LOOP(i,tol,{size_t h=HH(x,y,z);for(int j=head[h];j<head[h+1];j++){int k=it[j];if(k<=i&&0)continue;int bk=body[k];if(bk==bi||fnd(bk)==fnd(bi))continue;if(tt(T+3*i,T+3*k,t2)<=t2)uf[fnd(bi)]=fnd(bk);}})}
  for(int i=0;i<nb;i++)uf[i]=fnd(i);}
 else{for(int i=0;i<nb;i++)dist[i]=reach*reach;
  for(int i=0;i<n;i++){int bi=body[i];if(!ask[bi])continue;LOOP(i,reach,{size_t h=HH(x,y,z);for(int j=head[h];j<head[h+1];j++){int k=it[j];if(uf[body[k]]==uf[bi])continue;float q=tt(T+3*i,T+3*k,0);if(q<dist[bi])dist[bi]=q;}})}
  for(int i=0;i<nb;i++)dist[i]=sqrtf(dist[i]);}
 free(head);free(it);return 0;}
// weld: vertices -> ids by position; then shells by shared ids
int shells(const int*f,int n,int nv,int*out){pa=malloc(4*(size_t)nv);for(int i=0;i<nv;i++)pa[i]=i;for(int i=0;i<n;i++){int a=fnd(f[3*i]);pa[fnd(f[3*i+1])]=a;pa[fnd(f[3*i+2])]=fnd(a);}int*m=malloc(4*(size_t)nv);for(int i=0;i<nv;i++)m[i]=-1;int c=0;for(int i=0;i<n;i++){int r=fnd(f[3*i]);if(m[r]<0)m[r]=c++;out[i]=m[r];}free(m);free(pa);return c;}
