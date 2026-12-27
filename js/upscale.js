// 低解析度放大：場景畫在畫布的左下角一塊，複製成貼圖，再用保留邊緣的方式放大到整張畫布。
//
// 取捨：反鋸齒（MSAA）留在瀏覽器給的畫布緩衝裡，不另外開多重取樣的離屏緩衝。Android 的 Chrome 會在圖塊記憶體裡
// 直接把多重取樣收成一點，樣本不必寫回主記憶體；自己開的離屏緩衝在 WebGL 沒有這種寫法，要整份寫出去再讀回來。
// 代價是每幀多一次複製（場景大小的一讀一寫），放大那一趟也畫在多重取樣的畫布上。iOS 是另外收樣，這裡不佔便宜，
// 所以輸出倍率不要開太大。解析度只改子區域的大小，畫布不重配，調整時不會頓。
// 倍率是 1 的時候直接畫，不複製也不放大。
//
// 放大的核心改寫自 AMD FidelityFX Super Resolution 1.0 的 EASU：看周圍 12 點找出邊緣方向，沿著邊緣拉長、
// 垂直邊緣縮窄的近似 Lanczos 濾波，再把結果限制在最近四點的範圍內避免光暈。這裡改成 WebGL2 沒有 textureGather
// 也能用的寫法，平坦的地方只取四點就提早結束，並把輕度銳化併進同一趟。
//
// FidelityFX Super Resolution 授權聲明：
// Copyright (c) 2021 Advanced Micro Devices, Inc. All rights reserved.
// Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation
// files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy,
// modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the
// Software is furnished to do so, subject to the following conditions:
// The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
// WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
// COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
// OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
import {T} from './core.js';

/** k 場景佔畫布的邊長比例；on 關掉就一律原尺寸；mode 0 邊緣放大、1 雙線性（測速與比較用）；w、h 是這一幀場景的像素大小 */
export const out = {on: true, k: 1, mode: 0, sharp: 0.35, w: 0, h: 0};
let rn,
  gl,
  tex = null,
  quad,
  mat,
  cam;
export function initOut(r) {
  rn = r;
  gl = rn.getContext();
  mat = new T.ShaderMaterial({
    depthTest: false,
    depthWrite: false,
    blending: T.NoBlending,
    uniforms: {t: {value: null}, uS: {value: new T.Vector4()}, uK: {value: new T.Vector2()}},
    vertexShader: 'void main(){gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader: `uniform mediump sampler2D t;uniform highp vec4 uS;uniform mediump vec2 uK;
mediump vec3 S(ivec2 p){return texelFetch(t,clamp(p,ivec2(0),ivec2(uS.xy)-1),0).rgb;}
mediump float Y(mediump vec3 c){return dot(c,vec3(.30,.59,.11));}
// 一次算四個取樣點的權重：先轉到邊緣的方向再拉長，近似 Lanczos-2
mediump vec4 W(mediump vec4 x,mediump vec4 y,mediump vec2 d,mediump vec2 l,mediump float lob,mediump float clp){
 mediump vec4 a=(x*d.x+y*d.y)*l.x,b=(y*d.x-x*d.y)*l.y,q=min(a*a+b*b,clp),u=.4*q-1.,v=lob*q-1.;u*=u;v*=v;return(1.5625*u-.5625)*v;}
void main(){
 highp vec2 p=gl_FragCoord.xy*uS.zw-.5,i=floor(p);mediump vec2 q=p-i;ivec2 o=ivec2(i);
 //    b c
 //  e f g h
 //  i j k l
 //    n o
 mediump vec3 cf=S(o),cg=S(o+ivec2(1,0)),cj=S(o+ivec2(0,1)),ck=S(o+ivec2(1,1));
 mediump vec4 w=vec4((1.-q.x)*(1.-q.y),q.x*(1.-q.y),(1.-q.x)*q.y,q.x*q.y);
 mediump vec3 base=cf*w.x+cg*w.y+cj*w.z+ck*w.w;
 mediump vec4 C=vec4(Y(cf),Y(cg),Y(cj),Y(ck));
 mediump float mn=min(min(C.x,C.y),min(C.z,C.w)),mx=max(max(C.x,C.y),max(C.z,C.w));
 if(uK.y>.5||mx-mn<.016){gl_FragColor=vec4(base,1.);return;}
 mediump vec3 cb=S(o+ivec2(0,-1)),cc=S(o+ivec2(1,-1)),ce=S(o+ivec2(-1,0)),ch=S(o+ivec2(2,0)),ci=S(o+ivec2(-1,1)),cl=S(o+ivec2(2,1)),cn=S(o+ivec2(0,2)),co=S(o+ivec2(1,2));
 mediump vec4 Lf=vec4(Y(ce),C.x,Y(ci),C.z),Rt=vec4(C.y,Y(ch),C.w,Y(cl)),Up=vec4(Y(cb),Y(cc),C.x,C.y),Dn=vec4(C.z,C.w,Y(cn),Y(co));
 // 四個中心各看左右與上下的變化，依遠近加權：方向是梯度，len 是這裡像不像一條乾淨的邊
 mediump vec4 dx=Rt-Lf,dy=Dn-Up,ex=clamp(abs(dx)/max(max(abs(Rt-C),abs(C-Lf)),.004),0.,1.),ey=clamp(abs(dy)/max(max(abs(Dn-C),abs(C-Up)),.004),0.,1.);
 mediump vec2 d=vec2(dot(dx,w),dot(dy,w));mediump float len=dot(ex*ex+ey*ey,w)*.5,n=dot(d,d);len*=len;
 d=n<.0001?vec2(1.,0.):d*inversesqrt(n);
 mediump vec2 l=vec2(1.+(1./max(abs(d.x),abs(d.y))-1.)*len,1.-.5*len);mediump float lob=.5-.29*len,clp=1./lob;
 mediump vec4 A=W(vec4(0.,1.,0.,1.)-q.x,vec4(0.,0.,1.,1.)-q.y,d,l,lob,clp),B=W(vec4(0.,1.,-1.,2.)-q.x,vec4(-1.,-1.,0.,0.)-q.y,d,l,lob,clp),D=W(vec4(-1.,2.,0.,1.)-q.x,vec4(1.,1.,2.,2.)-q.y,d,l,lob,clp);
 mediump vec3 c=(cf*A.x+cg*A.y+cj*A.z+ck*A.w+cb*B.x+cc*B.y+ce*B.z+ch*B.w+ci*D.x+cl*D.y+cn*D.z+co*D.w)/(dot(A,vec4(1.))+dot(B,vec4(1.))+dot(D,vec4(1.)));
 mediump vec3 lo=min(min(cf,cg),min(cj,ck)),hi=max(max(cf,cg),max(cj,ck));
 // 銳化：離周圍平均愈遠推得愈多，但不超出最近四點的範圍太多
 mediump vec3 m=(cb+cc+ce+ch+ci+cl+cn+co)*.125,e=(hi-lo)*uK.x*.35;
 c=clamp(c+(c-m)*uK.x,lo-e,hi+e);
 gl_FragColor=vec4(clamp(c,0.,1.),1.);}`
  });
  const g = new T.BufferGeometry().setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)),
    m = new T.Mesh(g, mat);
  m.frustumCulled = false;
  quad = new T.Scene();
  quad.matrixWorldAutoUpdate = false;
  quad.add(m);
  cam = new T.Camera();
  cam.matrixWorldAutoUpdate = false;
}
const sized = (w, h) => {
  if (tex && tex.image.width === w && tex.image.height === h) return;
  tex?.dispose();
  tex = new T.FramebufferTexture(w, h);
  rn.initTexture(tex);
  mat.uniforms.t.value = tex;
};
/** 畫一幀：需要時先畫小張再放大 */
export function present(scene, camera) {
  const c = rn.domElement,
    W = c.width,
    H = c.height,
    pr = rn.getPixelRatio(),
    k = out.on ? out.k : 1;
  if (k > 0.985) {
    out.w = W;
    out.h = H;
    rn.setViewport(0, 0, W / pr, H / pr);
    rn.render(scene, camera);
    return;
  }
  const w = (out.w = Math.max(16, Math.round((W * k) / 2) * 2)),
    h = (out.h = Math.max(16, Math.round((H * k) / 2) * 2));
  sized(W, H);
  rn.setViewport(0, 0, (w + 0.01) / pr, (h + 0.01) / pr);
  rn.render(scene, camera);
  // 深度用不到了，先告訴驅動不必寫回主記憶體
  gl.invalidateFramebuffer(gl.FRAMEBUFFER, [gl.DEPTH, gl.STENCIL]);
  rn.state.activeTexture(gl.TEXTURE0);
  rn.state.bindTexture(gl.TEXTURE_2D, rn.properties.get(tex).__webglTexture);
  gl.copyTexSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 0, 0, w, h);
  mat.uniforms.uS.value.set(w, h, w / W, h / H);
  mat.uniforms.uK.value.set(out.sharp, out.mode);
  rn.setViewport(0, 0, W / pr, H / pr);
  // 接著整張蓋掉，舊的內容也不必讀回圖塊
  gl.invalidateFramebuffer(gl.FRAMEBUFFER, [gl.COLOR, gl.DEPTH, gl.STENCIL]);
  const ac = rn.autoClear,
    r = rn.info.render,
    {calls, triangles} = r;
  rn.autoClear = false;
  rn.render(quad, cam);
  rn.autoClear = ac;
  r.calls += calls;
  r.triangles += triangles;
}
