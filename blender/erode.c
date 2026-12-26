#include <stdlib.h>
#include <math.h>
static unsigned s=12345;static float rf(){s^=s<<13;s^=s>>17;s^=s<<5;return (s&0xffffff)/16777216.f;}
void erode(float*h,float*mask,int n,int drops){
 for(int k=0;k<drops;k++){float x=rf()*(n-3)+1,y=rf()*(n-3)+1,dx=0,dy=0,v=1,w=1,sed=0;
  for(int t=0;t<48;t++){int i=(int)x,j=(int)y;if(i<1||j<1||i>=n-2||j>=n-2)break;float u=x-i,q=y-j;int p=j*n+i;
   float a=h[p],b=h[p+1],c=h[p+n],d=h[p+n+1];float gx=(b-a)*(1-q)+(d-c)*q,gy=(c-a)*(1-u)+(d-b)*u;
   float H=a*(1-u)*(1-q)+b*u*(1-q)+c*(1-u)*q+d*u*q;
   dx=dx*.1f-gx*.9f;dy=dy*.1f-gy*.9f;float l=sqrtf(dx*dx+dy*dy);if(l<1e-5f)break;dx/=l;dy/=l;
   float nx=x+dx,ny=y+dy;int I=(int)nx,J=(int)ny;if(I<1||J<1||I>=n-2||J>=n-2)break;float U=nx-I,Q=ny-J;int P=J*n+I;
   float H2=h[P]*(1-U)*(1-Q)+h[P+1]*U*(1-Q)+h[P+n]*(1-U)*Q+h[P+n+1]*U*Q;float dh=H2-H;
   float cap=fmaxf(-dh,.02f)*v*w*5;
   if(sed>cap||dh>0){float dep=dh>0?fminf(dh,sed):(sed-cap)*.3f;sed-=dep;dep*=mask[p];h[p]+=dep*(1-u)*(1-q);h[p+1]+=dep*u*(1-q);h[p+n]+=dep*(1-u)*q;h[p+n+1]+=dep*u*q;}
   else{float er=fminf((cap-sed)*.3f,-dh);sed+=er;er*=mask[p];
    for(int b1=-1;b1<=1;b1++)for(int a1=-1;a1<=1;a1++){int pp=p+b1*n+a1;h[pp]-=er*((a1==0&&b1==0)?.28f:.09f);}}
   v=sqrtf(fmaxf(0,v*v-dh*3));w*=.98f;x=nx;y=ny;}}}
