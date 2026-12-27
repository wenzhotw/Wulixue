// 天空、時辰、日照與霧
import {T, U, lerp, sm} from './core.js';
import {FOG} from './mat.js';
import {scene} from './land.js';
// ---- 天空與時辰
export const SKY = {
  uTop: {value: new T.Color()},
  uMid: {value: new T.Color()},
  uHor: {value: new T.Color()},
  uCloud: {value: new T.Color()},
  uCloudS: {value: new T.Color()},
  uLit: {value: 1}
};
let dome;
export const sun = new T.DirectionalLight(0xffffff, 2),
  hemi = new T.HemisphereLight(0xffffff, 0x888866, 1.5);
export function buildSky(q) {
  dome = new T.Mesh(
    new T.SphereGeometry(1800, 40, 24),
    new T.ShaderMaterial({
      side: T.BackSide,
      depthWrite: false,
      uniforms: {...U, ...SKY},
      vertexShader: `varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.);gl_Position.z=gl_Position.w*.999999;}`,
      fragmentShader: `precision highp float;varying vec3 d;uniform vec3 uTop,uMid,uHor,uCloud,uCloudS;uniform sampler2D uNoise;uniform float uTime;${FOG}
 float cl(vec2 p){return texture2D(uNoise,p).r*.62+texture2D(uNoise,p*2.7+.2).g*.27+texture2D(uNoise,p*7.1).b*.11;}
 void main(){vec3 v=normalize(d);float h=max(v.y,0.);vec3 c=mix(uHor,uMid,smoothstep(0.,.22,h));c=mix(c,uTop,smoothstep(.16,.75,h));
  float s=max(dot(v,uSun),0.);c+=mix(vec3(.28,.20,.10),vec3(.05,.07,.10),uNight)*pow(s,7.);
  float paint=(texture2D(uNoise,v.xz/(h+.35)*.9).b-.5)*.018;c+=paint;
  if(uNight>.02){vec2 g=v.xz/(1.+v.y)*70.;vec2 id=floor(g);float r=texture2D(uNoise,(id+.5)/256.).b*7.3+texture2D(uNoise,(id.yx+.5)/256.).a*13.7;r=fract(r*17.);float st=smoothstep(.16,.02,length(fract(g)-.5))*step(.93,r)*(.6+.4*sin(uTime*2.+r*90.));c+=st*uNight*(1.-uRain)*smoothstep(.03,.25,h)*vec3(.9,.95,1.);}
  float disc=smoothstep(mix(.99925,.9994,uNight),mix(.99955,.9996,uNight),s);
  // 水彩雲：兩層，邊緣留飛白
  vec2 p=v.xz/(h+.16);float m=smoothstep(.02,.16,h);
  float a=cl(p*vec2(.055,.085)+uTime*.0009),b=cl(p*vec2(.055,.085)+uTime*.0009+uSun.xz*.018);
  float e=smoothstep(.485-uRain*.22,.585-uRain*.12,a)*m;vec3 cc=mix(uCloud,uCloudS,smoothstep(.0,.10,b-a+.045)*.85+smoothstep(.6,.75,a)*.35);cc+=vec3(.16,.12,.05)*pow(s,5.)*(1.-uNight);
  c=mix(c,mix(c,vec3(1.,.97,.86),1.),disc*(1.-e*.9)*(1.-uRain));c=mix(c,cc,e*.88);
  float a2=cl(p*vec2(.085,.06)+vec2(uTime*.0016,.4));c=mix(c,uCloud,smoothstep(.54,.74,a2)*m*.16);
  // 地平線積雲
  float az=atan(v.z,v.x)/6.2832;float t=cl(vec2(az*2.,.13))*.24+cl(vec2(az*6.,.61))*.07;t+=(texture2D(uNoise,vec2(az*9.,h*3.)).g-.5)*.10;float bank=smoothstep(t,t-.10,h+.055);c=mix(c,mix(uCloud,uHor,.35+.4*smoothstep(.12,.0,h)),bank*.75);
  c=mix(c,mix(uFogA,uFogB,pow(s,5.)*.85),smoothstep(.10,-.02,v.y)*.85);
  gl_FragColor=vec4(grade(c),1.);}`
    })
  );
  dome.frustumCulled = false;
  dome.renderOrder = 1.5; // 貼在最遠處、最後才畫：被山和樹擋住的天空不必算雲
  scene.add(dome);
  scene.add(sun, sun.target, hemi);
}
const K = [
  // 時，日光色，強度，天光，地光，霧A，霧B，天頂，天中，地平，雲亮，雲影，霧濃，水亮
  [0, '#8fa8e0', 0.75, '#4d638f', '#2b3a44', '#28395c', '#3a4c70', '#0d1a38', '#182a50', '#2d4268', '#3c4f78', '#22325a', 0.28, 0.36],
  [4.7, '#8fa8e0', 0.7, '#566c98', '#33414a', '#3b4c70', '#6d6a86', '#16264c', '#2f4470', '#6d7396', '#5a6690', '#33446e', 0.55, 0.42],
  [6, '#ffc08a', 1.7, '#a9b8d2', '#7b7a62', '#c3c4c8', '#f7cfa0', '#5f8fc0', '#a9c3d2', '#f3d3ae', '#fdeed8', '#b9b2c0', 0.62, 0.85],
  [8.2, '#ffe9c2', 2.35, '#c2d8ec', '#8f9068', '#bfd3da', '#f0e4c4', '#4a8ec6', '#8fc0dc', '#dfe9dd', '#fffdf4', '#b8c8d8', 0.26, 1],
  [12, '#fff6e0', 2.55, '#cfe2f2', '#9c9c70', '#b4d0dd', '#e2ebdf', '#3c82c2', '#7db6dc', '#d3e6e6', '#ffffff', '#b6cadc', 0.13, 1],
  [16, '#ffe6bd', 2.35, '#c6d8ea', '#9b9566', '#c2d1d2', '#f5e0b0', '#4888bf', '#93bcd2', '#eee3c4', '#fffaea', '#bcc3cf', 0.17, 1],
  [18.1, '#ffa468', 1.85, '#b3aec8', '#86705a', '#d9ad96', '#ffc07c', '#5b77ae', '#c79fa2', '#ffc48c', '#ffdcb8', '#a98ba2', 0.3, 0.82],
  [19.3, '#a592c8', 0.8, '#62699c', '#3d4152', '#56577f', '#8b6a80', '#1f2f5e', '#4b4c80', '#a07488', '#7a6a90', '#40446e', 0.34, 0.48],
  [21, '#8fa8e0', 0.75, '#4d638f', '#2b3a44', '#28395c', '#3a4c70', '#0d1a38', '#182a50', '#2d4268', '#3c4f78', '#22325a', 0.26, 0.36],
  [24, '#8fa8e0', 0.75, '#4d638f', '#2b3a44', '#28395c', '#3a4c70', '#0d1a38', '#182a50', '#2d4268', '#3c4f78', '#22325a', 0.28, 0.36]
].map(k => k.map((v, i) => (typeof v === 'string' ? new T.Color().setStyle(v, i < 5 && i !== 2 ? T.SRGBColorSpace : T.LinearSRGBColorSpace) : v)));
export const env_ = {night: 0, t: 8, rain: 0};
const RG = [
    new T.Color(0.5, 0.56, 0.6),
    new T.Color(0.62, 0.66, 0.67),
    new T.Color(0.4, 0.46, 0.52),
    new T.Color(0.52, 0.58, 0.62),
    new T.Color(0.64, 0.68, 0.69),
    new T.Color(0.7, 0.73, 0.75),
    new T.Color(0.46, 0.51, 0.56)
  ],
  rc_ = new T.Color();
export function setTime(t, cam, pp) {
  t = (t + 24) % 24;
  env_.t = t;
  let i = 0;
  while (K[i + 1][0] < t) i++;
  const a = K[i],
    b = K[i + 1],
    f = (t - a[0]) / (b[0] - a[0]),
    C = (o, k) => o.copy(a[k]).lerp(b[k], f);
  C(sun.color, 1);
  sun.intensity = lerp(a[2], b[2], f);
  C(hemi.color, 3);
  C(hemi.groundColor, 4);
  hemi.intensity = 1.55 + 0.45 * (t < 12 ? 1 - sm(4.6, 6, t) : sm(18.3, 19.6, t));
  C(U.uFogA.value, 5);
  C(U.uFogB.value, 6);
  C(SKY.uTop.value, 7);
  C(SKY.uMid.value, 8);
  C(SKY.uHor.value, 9);
  C(SKY.uCloud.value, 10);
  C(SKY.uCloudS.value, 11);
  U.uMist.value = lerp(a[12], b[12], f);
  SKY.uLit.value = lerp(a[13], b[13], f);
  {
    const r = (U.uRain.value = env_.rain),
      l = SKY.uLit.value;
    U.uFogD.value = 0.0016 * (1 + 1.1 * r);
    if (r > 0.001) {
      sun.intensity *= 1 - 0.62 * r;
      hemi.intensity *= 1 - 0.05 * r;
      U.uMist.value += 0.22 * r;
      [U.uFogA, U.uFogB, SKY.uTop, SKY.uMid, SKY.uHor, SKY.uCloud, SKY.uCloudS].forEach((u, i) =>
        u.value.lerp(rc_.copy(RG[i]).multiplyScalar(l), r * 0.82)
      );
      SKY.uLit.value *= 1 - 0.14 * r;
    }
  }
  env_.night = U.uNight.value = t < 12 ? 1 - sm(4.6, 6, t) : sm(18.3, 19.6, t);
  const day = t > 5.2 && t < 18.9,
    w = day ? (t - 5.2) / 13.7 : ((t < 12 ? t + 24 : t) - 18.9) / 10.3,
    e = Math.sin(w * Math.PI),
    az = lerp(-0.25, Math.PI + 0.25, w);
  const s = U.uSun.value.set(Math.cos(az), 0.16 + e * 0.95, -0.42 + -0.25 * e).normalize();
  if (s.z < 0) s.z = -s.z * 0.0 + 0.42;
  s.normalize();
  sun.target.position.copy(pp);
  sun.position.copy(pp).addScaledVector(s, 130);
}
export {dome};
