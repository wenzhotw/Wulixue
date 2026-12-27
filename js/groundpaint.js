// 地面快取的上筆著色器：底色 → 大筆 → 中筆 → 路面 → 草筆 → 散落物。
// 全部在世界座標裡用雜湊決定，同一塊地不論分幾次補都畫得一模一樣，條帶之間不會有接縫。
import {N, S, T} from './core.js';
import {HGLSL} from './mat.js';
// 顏色一律開根號存放：八位元在暗部才夠細，混色也比較接近顏料
const C = h => {
  const c = new T.Color(h);
  return `vec3(${[c.r, c.g, c.b].map(v => Math.sqrt(v).toFixed(4)).join(',')})`;
};
const HEAD = `precision highp float;precision highp int;precision highp sampler2D;
uniform vec4 uRect;uniform float uPx;uniform sampler2D uNoise,uMask,uNrm,uSrc,uSite,uAtlas;${HGLSL}
uvec3 pcg(uvec3 v){v=v*1664525u+1013904223u;v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y;v^=v>>16u;v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y;return v;}
vec3 h3(ivec2 c,int k){return vec3(pcg(uvec3(uint(c.x+4096),uint(c.y+4096),uint(k)))>>8u)/16777216.;}
vec2 nuv(vec2 uv){return (uv*${(N - 1).toFixed(1)}+.5)/${N.toFixed(1)};}
`;
const V0 = `in vec3 position;`;
/** 岩層面的高度：主畫面的側面細節和快取裡的砂頁岩條紋共用同一組起伏，才對得起來 */
export const STRATA = (y, w) => `(${y}*1.02+.36*(${w}.x+${w}.y)+sin(${w}.x*.17+sin(${w}.y*.11)*1.7)*1.1+sin(${w}.y*.29+${w}.x*.09)*.5)`;
const TOCLIP = `vec4 clip(vec2 w){return vec4((w-uRect.xy)/uRect.zw*2.-1.,0.,1.);}`;

// ---- 場地圖：到路、水、房、樹的遠近，取最近的一個（混色方程式用 MAX）
export const SITE_VS = `${HEAD}${V0}in vec4 sA,sB;in float sC;out vec2 vW;flat out vec4 fA,fB;flat out float fC;${TOCLIP}
void main(){vec2 a=sA.xy,b=sA.zw,d=b-a;float l=length(d);d=l>1e-4?d/l:vec2(1.,0.);vec2 e=vec2(-d.y,d.x);float r=sB.y+sC;
 vW=(a+b)*.5+d*position.x*(l*.5+r)+e*position.y*r;fA=sA;fB=sB;fC=sC;gl_Position=clip(vW);}`;
export const SITE_FS = `${HEAD}in vec2 vW;flat in vec4 fA,fB;flat in float fC;out vec4 o;
void main(){vec2 a=fA.xy,d=fA.zw-a;float t=clamp(dot(vW-a,d)/max(dot(d,d),1e-6),0.,1.);float q=length(vW-a-d*t);int k=int(fB.x+.5);o=vec4(0.);gl_FragDepth=clamp(q/64.,0.,1.);
 if(k==0)o.r=1.-q/fB.y;
 else if(k==1){float rel=hAt(vW)-mix(fB.z,fB.w,t);o.g=clamp(.75-rel*.25,0.,1.)*smoothstep(fB.y,fB.y-3.5,q);}
 else if(k==2){vec2 u=d/max(length(d),1e-4);vec2 p=vec2(abs(dot(vW-(a+d*.5),u))-length(d)*.5-fC,abs(dot(vW-a,vec2(-u.y,u.x)))-fC);float s=length(max(p,0.))+min(max(p.x,p.y),0.);o.b=clamp(1.-s/fB.y,0.,1.);}
 else o.a=1.-q/fB.y;
 o=max(o,0.);}`;

export const QUAD_VS = `${HEAD}${V0}out vec2 vW;void main(){vW=uRect.xy+(position.xy*.5+.5)*uRect.zw;gl_Position=vec4(position.xy,0.,1.);}`;

// 草色與土色；草場在 CPU 上用同一組顏色，草根才會融進地面
const HEX = {G1: '#93ab55', G2: '#6b8d47', G3: '#b0ad60', G4: '#557a4a', D1: '#bd9f72', D2: '#967f5d', D3: '#cfbd96', D4: '#ad8660'};
/** 調色盤，開根號後的數值 */
export const PAL = Object.fromEntries(
  Object.entries(HEX).map(([k, h]) => {
    const c = new T.Color(h);
    return [k, [c.r, c.g, c.b].map(Math.sqrt)];
  })
);
const PALG = `
const vec3 ${Object.keys(HEX)
  .map(k => `${k}=${C(HEX[k])}`)
  .join(',')};`;
// 底色與地表狀態
export const BASE_FS = `${HEAD}${PALG}in vec2 vW;layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;
float bump(vec2 w){return texture(uNoise,w*.163).g*.55+texture(uNoise,mat2(.8,.6,-.6,.8)*w*.61).g*.22;}
void main(){vec2 w=vW,uv=w/${S.toFixed(1)}+.5;vec4 mk=texture(uMask,uv),st=texture(uSite,uv);
 vec4 a=texture(uNoise,w*.045),b=texture(uNoise,w*.31),c=texture(uNoise,mat2(.8,.6,-.6,.8)*w*.93),e=texture(uNoise,mat2(.6,-.8,.8,.6)*w*.0127+.37);
 vec3 n=normalize(texture(uNrm,nuv(uv)).xyz*2.-1.);float h=hAt(w),sl=1.-n.y;
 float dP=(1.-st.r)*5.,rel=st.g<.004?9.:(.75-st.g)*4.,dB=(1.-st.b)*4.,tr=st.a,hill=smoothstep(4.,14.,h);
 vec3 s=texture(uSrc,uv).rgb;
#ifdef FAR
 s=sqrt(s);
#else
 s/=1.-.17*mk.b;
#endif
 float g=smoothstep(.20,.60,mk.r+(b.g-.5)*.55+(c.g-.5)*.40);
 // 踩禿的院子和山頭上留幾塊小草
 g=max(g,smoothstep(.565,.64,a.r*.62+b.g*.38)*smoothstep(.03,.09,mk.r)*smoothstep(2.0,3.0,dP)*smoothstep(.6,1.4,dB)*step(.6,rel)*.72);
 // 土：乾燥的淺色、踩實的赭色、帶濕氣的褐色，三種大塊交錯；山上偏紅黃壤
 vec3 d1=mix(D1,D4,hill*.55*smoothstep(.35,.65,e.g)),d=mix(D2,d1,smoothstep(.36,.56,a.r*.7+b.g*.3));d=mix(d,D3,smoothstep(.50,.66,a.g*.6+e.r*.4+(c.b-.5)*.12)*.75);
 vec3 dirt=mix(s,d,.62);dirt*=.93+.14*b.b+.10*(c.g-.5);
 // 草：黃綠、深綠、枯黃的斑塊
 vec3 t=mix(G2,G1,smoothstep(.36,.60,a.r*.55+e.g*.45));t=mix(t,G3,smoothstep(.54,.68,e.r*.5+a.g*.5)*.7);t=mix(t,G4,smoothstep(.2,.8,mk.b)*.75);
 vec3 gr=mix(s,t,.55);gr*=.90+.20*b.g+.12*(c.b-.5);
 vec3 col=mix(dirt,gr,g);
 // 草葉在土面上壓出的暗邊
 col*=1.-.20*smoothstep(.0,.5,g)*smoothstep(1.,.45,g);
 // 樹下：落葉腐土，越靠近樹幹越深
 float lit=smoothstep(.10,.85,tr+(b.g-.5)*.45+(c.g-.5)*.25)*(1.-smoothstep(.6,.9,st.r));col=mix(col,mix(${C('#6b5a3c')},${C('#4c4a30')},c.g),lit*.62);g*=1.-lit*.75;
 // 屋邊：踩實的泥地，簷下一圈滴水溝
 {float m=smoothstep(3.4,.4,dB+(b.g-.5)*1.6);col=mix(col,mix(D2,${C('#a08a66')},b.g),m*.55);g*=1.-m*.9;float dr=smoothstep(.34,.06,abs(dB-.10+(c.g-.5)*.16));col*=1.-.22*dr*step(.001,st.b);}
 // 路：踩得越多越淺越平
 float path=smoothstep(1.9,.5,dP+(b.g-.5)*1.1);col=mix(col,mix(D3,D1,c.g*.6+.1),path*.34);
 // 岩壁：砂岩夾頁岩，層面向東南傾；a 頻道留給主畫面加側面的細節
 float rk=smoothstep(.215,.33,sl+(b.g-.5)*.16+(a.g-.5)*.10);
 {float sy=${STRATA('h', 'w')}*.15;float l=texture(uNoise,vec2(sy*.9,.37+w.x*.002)).g,l2=texture(uNoise,vec2(sy*3.7,.11+w.y*.004)).b;
  vec3 rc=mix(vec3(.557,.555,.530),mix(vec3(.707,.660,.560),vec3(.785,.735,.625),a.r),smoothstep(.36,.62,l*.7+l2*.3));rc*=.88+.24*b.g;float mo=smoothstep(.50,.66,a.g*.62+b.r*.38);rc=mix(rc,col*.92,mo*.62);col=mix(col,rc,rk*.94);g*=1.-rk*.8;}
 // 水邊：卵石灘、濕痕、水下的泥沙
 if(rel<4.){float k=rel+(b.g-.5)*.5+(c.g-.5)*.22;vec3 sand=mix(${C('#c0b291')},${C('#a89c7f')},smoothstep(.38,.62,c.g*.6+b.g*.4));float q=smoothstep(1.7,.7,k);col=mix(col,sand*(.90+.22*smoothstep(.3,1.2,k)),q*.85*(1.-rk*.6));g*=1.-q;
  float ms=smoothstep(.18,.34,k)*smoothstep(1.0,.5,k)*smoothstep(.46,.60,b.g*.5+a.g*.5);col=mix(col,${C('#6f7a45')},ms*.6);g=max(g,ms*.5);
  float wet=smoothstep(.36,.06,k);col*=mix(vec3(1.),vec3(.76,.78,.80),wet);col=mix(col,${C('#6b7660')},smoothstep(-.1,-1.3,k)*.6);}
 // 水田：泥水、田埂；田埂頂上長草，內緣有一道濕泥
 float pd=0.;{vec2 q=vec2(1.8,0.);float pm=max(max(texture(uMask,uv+q.xy/900.).g,texture(uMask,uv-q.xy/900.).g),max(max(texture(uMask,uv+q.yx/900.).g,texture(uMask,uv-q.yx/900.).g),mk.g));
  if(pm>.05){float u1=abs(fract((w.x+w.y*.12)/13.)-.5)*13.,u2=abs(fract((w.y-w.x*.1)/10.)-.5)*10.,bd=min(u1,u2)+(b.g-.5)*.34+(c.g-.5)*.14;float in_=smoothstep(.35,.75,pm)*smoothstep(.030,.012,1.-normalize(textureLod(uNrm,nuv(uv),3.2).xyz*2.-1.).y);
   pd=in_*smoothstep(.62,.80,bd);float mud=in_*smoothstep(.44,.62,bd)*(1.-pd),top=in_*(1.-smoothstep(.34,.46,bd));
   vec3 pc=mix(${C('#5a5136')},${C('#6f6a48')},smoothstep(.35,.65,b.g*.6+a.g*.4));
   {vec2 q2=vec2(.995*w.x+.1*w.y,.995*w.y-.1*w.x)/vec2(.52,.44),f2=abs(fract(q2)-.5);float row=mix(.42,smoothstep(.34,.16,length(f2)),smoothstep(.20,.08,uPx));pc=mix(pc,mix(${C('#8fae4e')},${C('#a5bd5c')},b.g),row*smoothstep(.03,.05,uPx)*smoothstep(.95,1.15,bd)*.85);}col=mix(col,pc,pd);col=mix(col,${C('#6d5a3c')},mud*.9);col=mix(col,mix(G1,G2,c.g)*(.92+.2*b.g),top*.7);g=mix(g*(1.-in_),.9,top);}}
#ifdef FAR
 // 遠處的林地壓暗，當成樹冠的影子
 col*=1.-.17*mk.b;
#endif
 float pud=smoothstep(.55,.70,e.g*.45+a.g*.55+(b.g-.5)*.12)*(1.-smoothstep(.1,.4,g))*(1.-rk)*smoothstep(.10,.03,sl)*step(.9,rel);
 float amp=mix(.9,1.7,g)*(1.-path*.55)*(1.-pd);vec2 ee=vec2(max(uPx,.04),0.);float h0=bump(w);vec2 dh=vec2(bump(w+ee.xy)-h0,bump(w+ee.yx)-h0)/ee.x;
 n=normalize(n-vec3(dh.x,0.,dh.y)*amp*.16);
 float dz=(h3(ivec2(gl_FragCoord.xy),3).x-.5)/255.;
 o0=vec4(col+dz,rk);o1=vec4(n.x*.5+.5+dz,n.z*.5+.5+dz,g,max(pd,pud*.45));}`;

// ---- 筆觸與散落物：一格撒 K 筆，位置、方向、深淺都由格子座標雜湊
export const DAB_VS = `${HEAD}${PALG}${V0}uniform vec4 uCell,uGrid;out vec2 vT;flat out vec4 vC,vP,vN;${TOCLIP}
float NG(vec2 p){return textureLod(uNoise,p,0.).g;}float NR(vec2 p){return textureLod(uNoise,p,0.).r;}
void main(){int K=int(uCell.y),k=gl_InstanceID%K,q=gl_InstanceID/K,nx=int(uGrid.z);ivec2 ij=ivec2(q%nx,q/nx)+ivec2(uGrid.xy);int sd=int(uCell.w)*977+k*31;
 vec3 r=h3(ij,sd),r2=h3(ij,sd+7),r3=h3(ij,sd+13);vec2 p=(vec2(ij)+r.xy)*uCell.x,uv=p/${S.toFixed(1)}+.5;
 gl_Position=vec4(3.,3.,3.,1.);vC=vec4(0.);vP=vec4(0.);vN=vec4(0.);vT=vec2(0.);
 if(any(greaterThan(abs(p),vec2(${(S / 2).toFixed(1)}))))return;
 vec4 mk=textureLod(uMask,uv,0.),st=textureLod(uSite,uv,0.);vec3 n=normalize(textureLod(uNrm,nuv(uv),0.).xyz*2.-1.);
 float dP=(1.-st.r)*5.,rel=st.g<.004?9.:(.75-st.g)*4.,dB=(1.-st.b)*4.,sl=1.-n.y;
 vec3 s=textureLod(uSrc,uv,0.).rgb;
#ifdef FAR
 s=sqrt(s);
#endif
 float ng=NG(p*.31),g=max(smoothstep(.22,.58,mk.r+(ng-.5)*.55),smoothstep(.565,.64,NR(p*.045)*.62+ng*.38)*smoothstep(.03,.09,mk.r)*smoothstep(2.0,3.0,dP)*smoothstep(.6,1.4,dB)*.72),len=uCell.z*(.65+.7*r2.x),wid,ang=r.z*6.2832,al=0.,cell=floor(r2.z*2.99),hk=0.,gn=0.;vec3 col=s;
 vec2 gd=vec2(textureLod(uSite,uv+vec2(.0014,0.),0.).r-textureLod(uSite,uv-vec2(.0014,0.),0.).r,textureLod(uSite,uv+vec2(0.,.0014),0.).r-textureLod(uSite,uv-vec2(0.,.0014),0.).r);
#ifdef WASH
 // 大筆：順著等高線或路的方向掃，顏色取自腳下，深淺冷暖各自偏一點
 if(rel<.9||mk.g>.12)return;
 float sm_=length(n.xz);if(dP<4.2&&length(gd)>.004)ang=atan(gd.x,-gd.y)+(r.z-.5)*.5;else if(sm_>.10)ang=atan(n.x,-n.z)+(r.z-.5)*1.3;
 float room=dP<4.99?abs(dP-1.7)*1.1+.35:9.;if(dB<3.9)room=min(room,dB*.9+.3);len=min(len,max(room,.3));if(dP>1.7&&dP<4.99&&len<uCell.z*.25)return;
 wid=len*(.24+.22*r2.y);
 float v=(r2.z-.5),hot=NR(p*.021+.4)+(r3.x-.5)*.35;
 vec3 gt=hot<.44?G2:hot<.54?G1:hot<.62?G3:mix(G1,G3,.4),dt=hot<.46?D2:hot<.58?D1:D3;gt=mix(gt,G4,mk.b*.7);
 col=mix(s,mix(dt,gt,g),.36+.24*r3.y)*(1.+v*mix(.30,.24,g));
 al=mix(.46,.52,g)*(.6+.5*r3.z);al*=1.-.6*smoothstep(.16,.26,sl);if(r3.y>.72){cell=3.;wid=len*.8;al*=.8;}
#ifdef FAR
 al*=.95;
#endif
 gn=-1.;
#endif
#ifdef TURF
 if(rel<.12||mk.g>.12&&NG(p*.9)<.7)return;
 float ld=smoothstep(.15,.7,st.a)*step(r3.x,.55);
 if(g>.12+.5*r3.y&&ld<.5){ // 草葉
  bool sh=mk.b>.45&&r3.z<.5;cell=sh?7.:r3.z<.10?6.:4.+step(.5,r2.z);len*=sh?1.25:1.;wid=len*(cell==6.?.9:.62);
  float hot=NR(p*.045)+(r3.x-.5)*.3;vec3 t=hot<.46?G2:hot<.60?G1:G3;t=mix(t,G4,mk.b*.6);col=mix(s,t,.5)*(.88+.30*r2.y);al=.9;hk=.05;gn=.95;
 }else if(r3.y>.962&&mk.r>.04&&dP>1.){ // 土縫裡冒出來的小草
  cell=r2.z>.4?6.:4.;len=.09+.10*r2.x;wid=len*(cell==6.?.9:.62);col=mix(G2,G1,r3.z)*(.86+.2*r2.y);al=.88;hk=.03;gn=.8;
 }else{ // 土面短筆
  wid=len*.32;len*=1.15;float hot=NR(p*.045+.2)+(r3.x-.5)*.4;col=mix(s,hot<.45?D2:hot<.6?D1:D3,.5)*(.80+.42*r2.y);al=.60*(1.-.30*smoothstep(1.4,.4,dP));if(dP<3.)ang=atan(gd.x,-gd.y)+(r.z-.5)*.7;gn=-1.;hk=.012;}
 al*=1.-.8*smoothstep(.20,.30,sl);
#endif
#ifdef TUFT
 // 中遠距離的草叢筆觸：真的草只長到幾十公尺，再遠用一簇一簇的草筆接下去
 if(rel<.9||mk.g>.12||g<.25+.5*r3.y||dB<.6||dP<1.9+len*.5||sl>.24)return;
 {float hot=NR(p*.045)+(r3.x-.5)*.4;vec3 t=hot<.46?G2:hot<.60?G1:G3;t=mix(t,G4,mk.b*.7);col=mix(s,t,.45)*(r3.z<.5?.80+.12*r2.y:1.04+.14*r2.y);cell=4.+step(.5,r2.z);wid=len*.66;al=.62*(.6+.4*r2.x);hk=len*.12;gn=-1.;}
#endif
#ifdef BITS
 float bank=smoothstep(1.5,.45,rel)*step(-.6,rel),edge=smoothstep(2.6,1.3,dP)*smoothstep(.35,1.1,dP),nest=smoothstep(.52,.64,NG(p*.17+.6)),lf=smoothstep(.08,.6,st.a)+mk.b*.35,yard=smoothstep(3.6,.6,dB)*step(.001,st.b);
 float x=r3.x;
 if(mk.g>.2&&rel>3.)return;
 if(x<bank*.95){cell=10.;len=.05+.17*r2.x*r2.x*r2.x+.03*r2.y;wid=len;col=mix(${C('#9a978a')},${C('#c0b496')},r3.y)*(.84+.3*r3.z);if(rel<.15)col*=.80;al=.97;hk=len*.4;gn=0.;if(r2.y>.80){cell=11.;len=.24;wid=.24;}}
 else if(x<bank+.12*edge+.11*nest*(1.-g)+.055*(1.-g)+smoothstep(.12,.2,sl)*.10){cell=r2.y>.90?11.:10.;len=cell>10.5?.10+.07*r2.x:.026+.085*r2.x*r2.x*r2.x;wid=len;col=mix(s,mix(${C('#9c9382')},${C('#d6c6a4')},r3.y),.7)*(.90+.28*r3.z);al=.95;hk=len*.35;gn=0.;}
 else if(r3.y<lf*.62&&rel>.3){cell=r2.y>.75?9.:8.;len=.07+.055*r2.x;wid=len*(cell>8.5?1.:.98);col=r3.z<.30?${C('#8c5a2c')}:r3.z<.55?${C('#a9823f')}:r3.z<.8?${C('#6b4a2c')}:${C('#7f8a45')};col*=.85+.3*r2.z;al=.96;hk=.02;gn=0.;}
 else if(yard>.05&&r3.y<yard*.30*smoothstep(.44,.60,NG(p*.37+.2))){cell=12.;len=.15+.13*r2.x;wid=len;col=mix(${C('#c7b27c')},${C('#a08a58')},r3.z);al=.75;hk=.012;gn=0.;}
 else if(yard>.02&&g<.2&&r3.y>.965){cell=13.;len=.13;wid=.13;col=s*.80;al=.55;hk=.02;gn=0.;}
 else if(mk.b>.3&&r3.y<.5||bank>.2&&r3.y<.3){cell=15.;len=.12+.16*r2.x;wid=len;col=mix(${C('#5f7a3c')},${C('#88994a')},r3.z);al=.55;hk=.02;gn=.6;}
 else if(r3.y>.93&&g>.4||r3.y>.975){cell=r2.x>.5?8.:9.;len=.06;wid=.06;col=${C('#a98a48')};al=.9;hk=.015;gn=0.;}
 else return;
#endif
 if(al<.02)return;
 float ca=cos(ang),sa=sin(ang);vec2 o=position.xy*vec2(len,wid);o=vec2(o.x*ca-o.y*sa,o.x*sa+o.y*ca);
 vec2 cl=vec2(mod(cell,4.),floor(cell/4.));vT=(cl+position.xy*.496+.5)*.25;vC=vec4(col,al);vP=vec4(hk,0.,0.,0.);vN=vec4(n.x,n.z,gn,0.);gl_Position=clip(p+o);}`;
export const DAB_FS = `${HEAD}in vec2 vT;flat in vec4 vC,vP,vN;layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;
void main(){vec4 s=texture(uAtlas,vT);float al=s.a*vC.a;if(al<.004)discard;vec3 c=vC.rgb*(.56+.88*s.r);
 float a2=vN.z<0.?0.:al;vec2 dh=vec2(dFdx(s.g),dFdy(s.g))*vP.x*2./uPx;dh*=min(1.,.75/max(length(dh),1e-4));vec3 n=normalize(vec3(vN.x,sqrt(max(0.,1.-dot(vN.xy,vN.xy))),vN.y)-vec3(dh.x,0.,dh.y));
 o0=vec4(c*al,al);o1=vec4(vec3(n.x*.5+.5,n.z*.5+.5,max(vN.z,0.))*a2,a2);}`;

// ---- 路面：踩實的路心、車轍、路肩碎土
export const PATH_VS = `${HEAD}${V0}in vec4 pA;out vec4 vA;out vec2 vW;flat out float vD;${TOCLIP}void main(){vA=pA;vW=position.xy;vD=position.z;gl_Position=clip(position.xy);}`;
export const PATH_FS = `${HEAD}${PALG}in vec4 vA;in vec2 vW;flat in float vD;layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;
float prof(float u,float v){float k=texture(uNoise,vec2(v*.021,.3)).g-.5,q=0.;
 if(vA.z>.5){float d=min(abs(u-.62-k*.35),abs(u+.62-k*.35));q-=smoothstep(.17,.03,d)*.055*(.35+.9*texture(uNoise,vec2(v*.013,.7)).g);q+=smoothstep(.10,.0,abs(d-.21))*.018;}
 return q-smoothstep(.75,.0,abs(u))*.014;}
void main(){float u=vA.x,v=vA.y;vec4 b=texture(uNoise,vW*.31),c=texture(uNoise,mat2(.8,.6,-.6,.8)*vW*.93);
 float x=abs(u)+(b.g-.5)*.9+(c.g-.5)*.4;float core=smoothstep(1.05,.35,x)*vA.w;
 float h0=prof(u,v),e=max(uPx,.02),hu=(prof(u+e,v)-h0)/e;
 float rut=vA.z>.5?smoothstep(-.012,-.045,h0)*smoothstep(.40,.56,texture(uNoise,vec2(v*.017,.52)).g+(b.g-.5)*.3):0.;
 vec3 col=mix(mix(D3,D1,.35+.5*(c.g-.5)),D2*.86,rut*.8);col*=.95+.12*b.b;
 float al=max(core*.42,rut*.55)*vA.w;if(al<.01)discard;
 vec2 dir=vec2(cos(vD),-sin(vD));vec3 n=normalize(texture(uNrm,nuv(vW/${S.toFixed(1)}+.5)).xyz*2.-1.);n=normalize(n-vec3(dir.x,0.,dir.y)*hu*1.4);
 float a2=max(core*.6,rut)*vA.w;o0=vec4(col*al,al);o1=vec4(vec3(n.x*.5+.5,n.z*.5+.5,0.)*a2,a2);}`;

// ---- 路上的腳印與牛蹄印：每一點 (x, z, 朝向, 種類＋雜湊)
export const STEP_VS = `${HEAD}${V0}in vec4 iS;out vec2 vT;flat out vec4 vC,vP,vN;${TOCLIP}
void main(){vec2 p=iS.xy,c=(p-uRect.xy)/uRect.zw;vT=vec2(0.);vC=vP=vN=vec4(0.);gl_Position=vec4(3.,3.,3.,1.);if(any(lessThan(c*uRect.zw,vec2(-.3)))||any(greaterThan((c-1.)*uRect.zw,vec2(.3))))return;
 float hoof=step(1.,iS.w),f=fract(iS.w);vec2 uv=p/${S.toFixed(1)}+.5;vec3 n=normalize(textureLod(uNrm,nuv(uv),0.).xyz*2.-1.),s=textureLod(uSrc,uv,0.).rgb;
 float len=mix(.135,.115,hoof),ca=cos(iS.z),sa=sin(iS.z),cl=13.+hoof;vec2 o=position.xy*len;o=vec2(o.x*ca-o.y*sa,o.x*sa+o.y*ca);
 vT=(vec2(mod(cl,4.),floor(cl/4.))+position.xy*.496+.5)*.25;vC=vec4(s*(.78+.10*f),.42+.28*f);vP=vec4(.022,0.,0.,0.);vN=vec4(n.x,n.z,0.,0.);gl_Position=clip(p+o);}`;
