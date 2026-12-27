// 溪流、埤塘、瀑布
import {N, S, T, U, WORLD, clamp} from './core.js';
import {FOG, HGLSL} from './mat.js';
import {POND, loc, scene, spots} from './land.js';
import {SKY} from './sky.js';
// ---- 溪水
export function buildWater(q) {
  const mat = new T.ShaderMaterial({
    transparent: true,
    depthWrite: true,
    depthFunc: T.LessDepth,
    uniforms: {...U, uTop: SKY.uTop, uHor: SKY.uHor, uLit: SKY.uLit},
    vertexShader: `attribute vec3 flow;varying vec3 vRel,vW,vF;varying float vWY;void main(){vec4 m=viewMatrix*vec4(position,1.);vRel=transpose(mat3(viewMatrix))*m.xyz;vWY=position.y;vW=position;vF=flow;gl_Position=projectionMatrix*m;}`,
    fragmentShader: `precision highp float;varying vec3 vRel,vW,vF;varying float vWY;uniform float uTime;uniform sampler2D uNoise;uniform vec3 uTop,uHor;uniform float uLit;${HGLSL}${FOG}
 // 沿著流向把雜訊拉成絲：相位交錯的兩層往下游推，彎道與匯流處都不會斷紋
 vec3 swirl(vec2 p,vec2 f){vec2 g=f*2.6;float a=(texture2D(uNoise,p*.040).g+texture2D(uNoise,(p+g*2.)*.040).g+texture2D(uNoise,(p-g*2.)*.040).g)*.333,b=(texture2D(uNoise,p*.105+.37).g+texture2D(uNoise,(p+g)*.105+.37).g)*.5,c=texture2D(uNoise,p*.24).b;return vec3((a-.5)*1.5+.5,(b-.5)*1.25+.5,c);}
 void main(){float d=length(vRel);vec3 dir=vRel/d;float dep=vWY-hAt(vW.xz);if(dep<-.02)discard;
  float sp=vF.z;vec2 fd=vF.xy;float t0=fract(uTime*.16),t1=fract(uTime*.16+.5),k0=1.-abs(1.-2.*t0);vec2 wv=fd*sp*7.;vec3 s0=swirl(vW.xz-wv*(t0-.5),fd),s1=swirl(vW.xz-wv*(t1-.5)+vec2(37.,91.),fd);vec3 s=mix(s1,s0,k0);float a=s.x,b=s.y,c=s.z;
  float w=a*.55+b*.45;float amp=mix(1.,.30,smoothstep(8.,70.,d))*(.55+.45*min(sp-1.,1.5));vec3 n=normalize(vec3((a-b)*.30*amp,1.,(b-c)*.26*amp));
  if(uRain>.02&&d<48.){vec2 g=vW.xz*1.35,id=floor(g);vec4 rn=textureLod(uNoise,(id+.5)/256.,0.);vec2 o=fract(g)-.5-(fract(rn.xy*37.)-.5)*.5;float ph=fract(uTime*.95+fract(rn.z*53.)),l=length(o),w_=sin((l-ph*.42)*58.)*smoothstep(.10,.0,abs(l-ph*.42))*(1.-ph)*step(fract(rn.w*71.),uRain*.85);n=normalize(n+vec3(o.x,0.,o.y)/max(l,.03)*w_*.55*smoothstep(48.,20.,d));}
  float fr=pow(max(1.-max(dot(-dir,n),0.),0.),3.2);vec3 r=reflect(dir,n);vec3 sky=mix(uHor,uTop,smoothstep(0.,.62,max(r.y,0.)));sky=mix(sky,vec3(dot(sky,vec3(.3,.59,.11))),.22);
  ${q.shadow ? `if(d<230.){float rl=max(length(r.xz),1e-3);vec2 rx=r.xz/rl;float ry=r.y/rl,oc=0.;for(int i=0;i<${q.shadow > 1024 ? 3 : 2};i++){float L=i==0?${q.shadow > 1024 ? '9.:i==1?24.:58.' : '14.:44.'};vec2 q=vW.xz+rx*L+(vec2(b,c)-.5)*(3.+L*.12);float h=texelFetch(uHt,ivec2(clamp((q/${S.toFixed(1)}+.5)*${(N - 1).toFixed(1)}+.5,0.,${(N - 1).toFixed(1)})),0).r-vWY;h+=smoothstep(.5,1.4,h)*(1.2+5.5*smoothstep(.42,.66,textureLod(uNoise,q*.013,0.).g))*(.6+.8*c);oc=max(oc,smoothstep(-1.1-L*.075,.9+L*.075,h-ry*L+(c-.5)*L*.10));}sky=mix(sky,mix(vec3(.15,.22,.12),vec3(.24,.31,.19),b)*uLit,oc*.74*smoothstep(230.,170.,d));}` : ''}
  vec3 shal=vec3(.43,.57,.46),deep=vec3(.13,.33,.32);vec3 col=mix(shal,deep,smoothstep(.1,1.9,dep))*uLit;
  col+=smoothstep(.52,.62,w)*.035*uLit;col-=smoothstep(.50,.40,w)*.022*uLit;
  col=mix(col,sky,clamp(fr*.80+.08,0.,.84));
  float gl=pow(max(dot(r,uSun),0.),200.)*smoothstep(.49,.68,c)*1.25;col+=vec3(1.,.93,.75)*gl*1.3*(1.-uNight*.7);
  float ed=1.-smoothstep(.0,.30+.16*sin(uTime*.9+vW.x*.4+vW.z*.3),dep);float fo=max(ed*smoothstep(.38,.56,c*.6+b*.5),smoothstep(1.5,3.6,sp)*smoothstep(.56,.66,b*.6+c*.4));
  col=mix(col,vec3(.95,.97,.93)*mix(.35,1.,uLit),clamp(fo,0.,1.)*.8*mix(1.,.25,smoothstep(50.,140.,d)));
  float al=smoothstep(-.02,.22,dep)*mix(.66,.94,smoothstep(.1,1.5,dep));al=max(al,fo*.8);
  gl_FragColor=vec4(grade(aerial(col,vRel,vWY)),al);}`
  });
  const FL = [];
  for (const P of [WORLD.main, WORLD.creek, WORLD.rill])
    P.forEach((a, i) => {
      const b = P[Math.min(i + 1, P.length - 1)],
        c = P[Math.max(i - 1, 0)],
        l = Math.hypot(b[0] - c[0], b[1] - c[1]) || 1;
      FL.push([a[0], a[1], (b[0] - c[0]) / l, (b[1] - c[1]) / l, a[3] * a[3]]);
    });
  const fl = (x, z) => {
    let X = 0,
      Z = 0,
      s = 1e-9;
    for (const q of FL) {
      const d = (q[0] - x) ** 2 + (q[1] - z) ** 2;
      if (d < 1600) {
        const w = q[4] / (d + 9) ** 2;
        X += q[2] * w;
        Z += q[3] * w;
        s += w;
      }
    }
    return [X / s, Z / s];
  };
  const rib = (P, wide, lift, boil = 0) => {
    const p = [],
      f = [],
      ix = [],
      K = 8;
    P.forEach((a, i) => {
      const b = P[Math.min(i + 1, P.length - 1)],
        c = P[Math.max(i - 1, 0)];
      let tx = b[0] - c[0],
        tz = b[1] - c[1];
      const l = Math.hypot(tx, tz);
      tx /= l;
      tz /= l;
      const drop = Math.max((c[2] - b[2]) / l, i < boil ? 0.42 - 0.1 * i : 0);
      for (let k = 0; k <= K; k++) {
        const o = ((k / K) * 2 - 1) * a[3] * wide;
        const X = a[0] - tz * o,
          Z = a[1] + tx * o;
        p.push(X, a[2] + lift, Z);
        f.push(...fl(X, Z), 1 + clamp(drop * 7, 0, 2.6));
      }
      if (i)
        for (let k = 0; k < K; k++) {
          const q = (i - 1) * (K + 1) + k;
          ix.push(q, q + 1, q + K + 1, q + 1, q + K + 2, q + K + 1);
        }
    });
    const g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute(p, 3));
    g.setAttribute('flow', new T.Float32BufferAttribute(f, 3));
    g.setIndex(ix);
    const m = new T.Mesh(g, mat);
    m.renderOrder = 2;
    mat.side = T.DoubleSide;
    scene.add(m);
  };
  {
    const [fx, fz, lip, pool, , , fw, fj] = WORLD.fall,
      C = WORLD.creek;
    rib(WORLD.main, 1.9, 0);
    rib(C.slice(0, fj + 1), 1.42, 0);
    rib([[fx, fz, pool, fw * 1.45], ...C.slice(fj + 1)], 1.42, 0, 4);
    rib(WORLD.rill, 1.5, 0);
    waterfall();
  }
  const p = [POND.x, POND.y, POND.z],
    f = [1, 0.3, 0.35],
    ix = [];
  for (let i = 0; i <= 48; i++) {
    const a = (i / 48) * Math.PI * 2;
    p.push(POND.x + Math.cos(a) * POND.rx * 1.12, POND.y, POND.z + Math.sin(a) * POND.rz * 1.12);
    f.push(1, 0.3, 0.35);
    if (i) ix.push(0, i, i + 1);
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(p, 3));
  g.setAttribute('flow', new T.Float32BufferAttribute(f, 3));
  g.setIndex(ix);
  const m = new T.Mesh(g, mat);
  m.renderOrder = 2;
  scene.add(m);
}
// 指南溪瀑布：砂岩岩階、落水、潭面水花
function waterfall() {
  const [x, z, lip, pool, tx, tz, hw] = WORLD.fall,
    r = Math.atan2(tx, tz),
    L = loc(x, z, r),
    h = lip - pool;
  const pf = [
      [-1.5, 0.015],
      [-0.7, 0.012],
      [-0.1, 0],
      [0.24, -0.05],
      [0.46, -0.22],
      [0.6, -0.55],
      [0.71, -1.0],
      [0.8, -1.6],
      [0.87, -h + 0.02],
      [1.02, -h - 0.12]
    ],
    K = 18,
    p = [],
    a = [],
    ix = [];
  let sl = 0;
  pf.forEach(([d, y], i) => {
    if (i) sl += Math.hypot(d - pf[i - 1][0], y - pf[i - 1][1]);
    for (let k = 0; k <= K; k++) {
      const u = (k / K) * 2 - 1,
        j = Math.sin(k * 2.3) * 0.5 + Math.sin(k * 5.1 + 1) * 0.5,
        f = clamp((d + 0.1) / 0.5),
        [X, Z] = L(u * hw * (1.02 - 0.05 * f), d + f * (j * 0.13 - u * u * 0.18));
      p.push(X, lip + y + (i < 3 ? 0 : j * 0.02), Z);
      a.push(u * hw, sl, u);
      if (i && k < K) {
        const q = (i - 1) * (K + 1) + k;
        ix.push(q, q + K + 1, q + 1, q + 1, q + K + 1, q + K + 2);
      }
    }
  });
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(p, 3));
  g.setAttribute('st', new T.Float32BufferAttribute(a, 3));
  g.setIndex(ix);
  const m = new T.Mesh(
    g,
    new T.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      side: T.DoubleSide,
      uniforms: {...U, uLit: SKY.uLit, uHor: SKY.uHor},
      vertexShader:
        'attribute vec3 st;varying vec3 vRel,vS;varying float vWY;void main(){vec4 m=viewMatrix*vec4(position,1.);vRel=transpose(mat3(viewMatrix))*m.xyz;vWY=position.y;vS=st;gl_Position=projectionMatrix*m;}',
      fragmentShader: `precision highp float;varying vec3 vRel,vS;varying float vWY;uniform float uTime;uniform sampler2D uNoise;uniform vec3 uHor;uniform float uLit;${FOG}
  void main(){float s=vS.y,f=smoothstep(1.1,1.9,s),v=mix(s*.10-uTime*.16,pow(max(s-1.2,0.),.62)*.30-uTime*.62,f);
   float a=texture2D(uNoise,vec2(vS.x*.19+.3,v*.36)).g,b=texture2D(uNoise,vec2(vS.x*.55+.1,v*.62)).b,c=texture2D(uNoise,vec2(vS.x*1.3,v*1.1)).g,t=a*.5+b*.32+c*.18;
   float strand=texture2D(uNoise,vec2(vS.x*.11+.71,.13)).r;float w=smoothstep(.40,.60,t+.10*f);
   vec3 col=mix(vec3(.27,.43,.38),vec3(.90,.95,.94),mix(w*.35,.30+.70*w,f));col=mix(col,uHor,.12);
   float al=mix(.80,mix(.30,.96,w)*smoothstep(.36,.47,strand+.16*t+.02),f);al*=smoothstep(1.,.86,abs(vS.z)+(b-.5)*.25)*smoothstep(0.,.55,s);
   if(al<.01)discard;gl_FragColor=vec4(grade(aerial(col*uLit,vRel,vWY)),al);}`
    })
  );
  m.renderOrder = 3;
  scene.add(m);
  for (const [u, d] of [
    [-0.7, 1.1],
    [0, 1.25],
    [0.7, 1.1]
  ]) {
    const [X, Z] = L(u * hw, d);
    spots.smoke.push([X, pool + 0.05, Z, 2]);
  }
  spots.fall = [x, z, r, lip, pool];
}
