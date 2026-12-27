# 建築材質：16 層 512x512、四邊無縫的手繪貼圖。考據：砂岩牆基、斗子砌、煙炙磚、土埆、編竹、茅草、春聯
import numpy as np, cairo, math, cv2, sys
from scipy.ndimage import gaussian_filter
N=512; h2=lambda h:np.array([int(h[i:i+2],16)/255 for i in(1,3,5)])
rg=lambda s:np.random.default_rng(s)
def noise(sy,sx,s): n=gaussian_filter(rg(s).standard_normal((N,N)),(sy,sx),mode='wrap'); return n/n.std()
mix=lambda a,b,t:a+(b-a)*(t[...,None] if np.ndim(t)==2 else t); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
flat=lambda c:np.tile(h2(c) if isinstance(c,str) else c,(N,N,1))
def draw(fn,blur=0,S=2):
    sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,N*S,N*S)
    for i in(-1,0,1):
        for j in(-1,0,1): c=cairo.Context(sf); c.scale(S,S); c.translate(i*N,j*N); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); fn(c)
    b=np.ndarray((N*S,N*S,4),np.uint8,sf.get_data()).astype(np.float32)/255; b=cv2.resize(b,(N,N),interpolation=cv2.INTER_AREA)[...,[2,1,0,3]].astype(float)
    return gaussian_filter(b,(blur,blur,0),mode='wrap') if blur else b
over=lambda im,l,k=1.:im*(1-l[...,3:]*k)+l[...,:3]*k
rgb=lambda c,col,a=1.:c.set_source_rgba(*(h2(col) if isinstance(col,str) else np.clip(col,0,1)),a)
def rrect(c,x,y,w,h,r): r=min(r,w/2,h/2); c.new_sub_path(); c.arc(x+w-r,y+r,r,-math.pi/2,0); c.arc(x+w-r,y+h-r,r,0,math.pi/2); c.arc(x+r,y+h-r,r,math.pi/2,math.pi); c.arc(x+r,y+r,r,math.pi,1.5*math.pi); c.close_path()
def paintvar(im,s,k=.06): return im*(1+k*.6*noise(26,26,s)+k*.4*noise(7,7,s+1)+k*.25*noise(1.2,1.2,s+2))[...,None]
def block(c,g,x,y,w,h,r,col,var,light=.22,dark=.28):
    """有上亮下暗倒角的磚石"""
    k=1+g.uniform(-var,var); q=np.clip(col*k*(1+g.uniform(-.03,.03,3)),0,1); rrect(c,x,y,w,h,r); rgb(c,q*(1-dark)); c.fill(); rrect(c,x,y,w,h*.90,r); rgb(c,np.clip(q*(1+light),0,1)); c.fill(); rrect(c,x+w*.02+.8,y+min(3,h*.12),w*.96-1.6,h*.80,r*.8); rgb(c,q); c.fill(); return q
def plaster(base,s,straw=0,crack=1,warm=.05):
    im=flat(base); im=mix(im,im*np.array([.90,.86,.80]),ss(.2,1.6,noise(34,46,s))*.55); im=mix(im,np.clip(im*1.10,0,1),ss(.3,1.6,noise(20,30,s+1))*.6); g=rg(s)
    if straw:
        def f(c):
            for i in range(straw): x,y=g.uniform(0,N,2); a=g.uniform(-.5,.5)+(math.pi if g.random()<.5 else 0); l=g.uniform(6,17); rgb(c,np.clip(h2(base)*g.choice([1.22,1.15,.78,.72]),0,1),.75); c.set_line_width(g.uniform(1.1,2.1)); c.move_to(x,y); c.line_to(x+math.cos(a)*l,y+math.sin(a)*l); c.stroke()
        im=over(im,draw(f))
    def cr(c):
        for i in range(crack*5):
            x,y=g.uniform(0,N,2); a=g.uniform(0,6.28); rgb(c,h2(base)*.55,.65); c.set_line_width(g.uniform(1,1.8)); c.move_to(x,y)
            for k in range(g.integers(4,9)): a+=g.uniform(-.7,.7); x+=math.cos(a)*13; y+=math.sin(a)*13; c.line_to(x,y)
            c.stroke()
    return paintvar(over(im,draw(cr)),s+3,.05)
def courses(rows,cols,gap,mort,cols_,var,seed,r=3,jit=.0,bond=.5,stripe=0,moss=0):
    g=rg(seed); h=N/rows; w=N/cols; im=paintvar(flat(mort),seed,.08)
    def f(c):
        for j in range(rows):
            for i in range(cols):
                x=(i+bond*(j%2))*w+gap/2; col=h2(cols_[g.integers(len(cols_))]); y=j*h+gap/2; W=w-gap; H=h-gap; dx=g.uniform(-jit,jit)*w; q=block(c,g,x+dx,y,W,H,r,col,var)
                if stripe and g.random()<stripe:   # 煙炙磚的深色斜紋
                    c.save(); rrect(c,x+dx,y,W,H,r); c.clip(); rgb(c,q*.42,.8); c.set_line_width(H*.34); o=g.uniform(.2,.5)*W; d=g.choice([-1,1])
                    for k in(0,1): c.move_to(x+o+k*H*1.25,y-2); c.line_to(x+o+k*H*1.25+d*H*.9,y+H+2); c.stroke()
                    c.restore()
    im=over(im,draw(f)); im=paintvar(im,seed+5,.07)
    if moss: im=mix(im,flat('#7d8a50')*(.9+.2*noise(3,3,seed+8)[...,None]*.3),ss(.9,2.0,noise(16,20,seed+7)+.4*noise(3,3,seed+9))*moss)
    return im
def rubble(seed,cols_,mort,n=34,moss=.5):
    g=rg(seed); P=[]
    while len(P)<n:
        q=g.uniform(0,N,2)
        if all(np.hypot(*[min(abs(q[k]-p[k]),N-abs(q[k]-p[k])) for k in(0,1)]*np.array([.75,1.15]))>54 for p in P) or g.random()<.004: P.append(q)
    Y,X=np.mgrid[0:N,0:N].astype(float); X+=7*noise(14,14,seed+1); Y+=7*noise(14,14,seed+2); D=[]
    for p in P: dx=np.abs(X-p[0])%N; dx=np.minimum(dx,N-dx); dy=np.abs(Y-p[1])%N; dy=np.minimum(dy,N-dy); D.append(np.hypot(dx*.75,dy*1.15))
    D=np.array(D); o=np.argsort(D,0); a=np.take_along_axis(D,o[:1],0)[0]; b=np.take_along_axis(D,o[1:2],0)[0]; e=b-a; id_=o[0]; C=np.array([h2(cols_[g.integers(len(cols_))])*(1+g.uniform(-.09,.09)) for _ in P]); im=C[id_]; ht=ss(0,22,e); gy=np.roll(ht,-3,0)-np.roll(ht,3,0); im=im*(1+.45*np.clip(gy,-.5,.5))[...,None]*(.80+.22*ht)[...,None]; im=mix(flat(mort),im,ss(3,8,e)); im=paintvar(im,seed+3,.10)
    return mix(im,flat('#73824a'),ss(.7,1.9,noise(12,16,seed+4))*moss*(1-.6*ss(5,16,e)))
def wood(base,seed,planks=0,along='v',var=.12,knots=5):
    g=rg(seed); a=noise(60,1.6,seed); b=noise(90,5,seed+1); c_=noise(40,.8,seed+2); im=flat(base)*(1+.10*a+.09*b+.04*c_)[...,None]
    if planks:
        w=N/planks; k=(np.arange(N)//w).astype(int); f=(np.arange(N)%w)/w; t=1+g.uniform(-var,var,planks); h_=g.uniform(-.03,.03,(planks,3)); im=im*(t[k]*(1-.62*np.exp(-(np.minimum(f,1-f)*w/2.1)**2)))[None,:,None]*(1+h_[k])[None]; im=im*(1+.14*np.exp(-((f-.09)*w/3.)**2))[None,:,None]
    def kn(c):
        for i in range(knots): x,y=g.uniform(0,N,2); rgb(c,h2(base)*.50,.75); c.save(); c.translate(x,y); c.scale(.55,1.); c.arc(0,0,g.uniform(4,8),0,7); c.restore(); c.fill(); rgb(c,h2(base)*.70,.6); c.save(); c.translate(x,y); c.scale(.55,1.); c.arc(0,0,g.uniform(10,14),0,7); c.restore(); c.set_line_width(1.6); c.stroke()
    im=np.clip(over(im,draw(kn)),0,1); return im if along=='v' else im.transpose(1,0,2)
def text(c,s,x,y,sz,col,vert=True,gap=1.12):
    c.select_font_face('Noto Serif CJK TC',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD); c.set_font_size(sz); rgb(c,col)
    for i,ch in enumerate(s): e=c.text_extents(ch); c.move_to((x if vert else x+i*sz*gap)-e.width/2-e.x_bearing,(y+i*sz*gap if vert else y)-e.height/2-e.y_bearing); c.show_text(ch)
def layers():
    L=[]
    L.append(plaster('#cfae7e',11,straw=520))                                                        # 0 抹泥牆
    L.append(courses(8,4,7,'#b8976a',['#c39a68','#b98d5b','#cca676'],.07,21,r=7,jit=.02))               # 1 土埆磚
    L.append(courses(20,6,3.2,'#d8cab2',['#b85f43','#ab5139','#c46f50','#b35840'],.08,31,r=1.5,stripe=.34)) # 2 煙炙磚順砌
    g=rg(41); im=paintvar(flat('#d8cab2'),41,.06)                                                        # 3 斗子砌
    def f(c):
        n=4; w=N/n; t=17
        for j in range(n):
            for i in range(n):
                x=i*w;y=j*w; q=block(c,g,x+t+2,y+t+2,w-t-4,w-t-4,2,h2(['#b85f43','#ad533b','#c26b4d'][g.integers(3)]),.06,.12,.16); block(c,g,x+2,y+t+2,t-3,w-t-4,1.5,h2('#a54e38'),.08); block(c,g,x+2,y+2,(w-t)*.5,t-3,1.5,h2('#b0573f'),.08); block(c,g,x+2+(w-t)*.5+3,y+2,(w+t)*.5-7,t-3,1.5,h2('#a54e38'),.08)
                c.save(); rrect(c,x+t+2,y+t+2,w-t-4,w-t-4,2); c.clip(); rgb(c,q*.45,.62); c.set_line_width(9); s=1 if (i+j)%2 else -1; cx,cy=x+t+(w-t)/2,y+t+(w-t)/2
                for k in(-1,0,1): c.move_to(cx+k*30-s*60,cy-60); c.line_to(cx+k*30+s*60,cy+60); c.stroke()
                c.restore()
    L.append(paintvar(over(im,draw(f)),42,.06))
    L.append(rubble(51,['#b9a888','#a89a7e','#c4b494','#9d927a'],'#6f6650'))                             # 4 砂岩亂石
    L.append(courses(4,3,5,'#7d745f',['#b8ab90','#aa9e85','#c2b698'],.06,61,r=5,jit=.05,moss=.35))         # 5 條石
    L.append(wood('#96714a',71,planks=7))                                                               # 6 直木板
    L.append(wood('#8f6b48',81,along='h',knots=4))                                                      # 7 木料（紋理沿 u）
    g=rg(91); im=flat('#8a4030')                                                                         # 8 屋瓦：4 壟 x 8 片
    def f(c):
        w=N/4;h=N/8
        for i in range(4):
            for j in range(8): col=h2(['#b5583f','#a94e38','#c06749','#b0604a','#9d4a37'][g.integers(5)])*(1+g.uniform(-.07,.07)); rgb(c,col*.55); c.rectangle(i*w,j*h,w,h); c.fill(); rgb(c,np.clip(col,0,1)); rrect(c,i*w+1,j*h-10,w-2,h+5,7); c.fill(); rgb(c,np.clip(col*1.22,0,1),.85); c.set_line_width(3); c.move_to(i*w+9,j*h+h-7); c.line_to(i*w+w-9,j*h+h-7); c.stroke()
    im=over(im,draw(f)); u=(np.arange(N)%(N/4))/(N/4); im=im*(.72+.36*np.sin(u*np.pi)**.8)[None,:,None]; im=paintvar(im,92,.09); L.append(mix(im,flat('#7f8a55'),ss(1.0,2.2,noise(13,13,93)+.4*noise(3,3,94))*.45))
    a=noise(46,1.0,101);b=noise(60,2.6,102);d=noise(26,.7,103); im=flat('#c3a05c')*(1+.13*a+.12*b+.07*d)[...,None]; im=mix(im,flat('#8f6f3c'),ss(1.0,2.2,noise(50,3.0,104))*.6); L.append(mix(im,flat('#dcc07c'),ss(1.1,2.2,noise(40,1.6,105))*.6)) # 9 茅草
    im=plaster('#e6dcc6',111,crack=2); L.append(mix(im,flat('#a89a7c'),ss(.6,2.,noise(60,14,112))*.35))      # 10 白灰
    # 11 門與春聯（不重複）：門 0..300x0..512；左右聯 304..388、392..476；橫批 304..512x(420..512)
    im=wood('#8a5236',121,planks=0); 
    def f(c):
        rgb(c,'#4d2c1e'); c.rectangle(0,0,300,512); c.fill()
        for s in(0,1):
            x=8+s*145; rgb(c,'#8c4a30'); c.rectangle(x,8,139,496); c.fill()
            for k in range(3): rgb(c,'#6d3824'); c.rectangle(x+46*(k+1)-1.5 if k<2 else x,8,3 if k<2 else 0,496); c.fill()
            for y in(60,250,440): rgb(c,'#74402a'); c.rectangle(x,y,139,18); c.fill(); rgb(c,'#a35c3d'); c.rectangle(x,y,139,4); c.fill()
            cx=x+(118 if s==0 else 21); rgb(c,'#3a2a20'); c.arc(cx,262,13,0,7); c.fill(); rgb(c,'#c79a48'); c.set_line_width(5); c.arc(cx,274,13,0,7); c.stroke(); c.save(); c.translate(x+69,158); c.rotate(math.pi/4); rgb(c,'#c43d2e'); c.rectangle(-36,-36,72,72); c.fill(); rgb(c,'#d9a441'); c.set_line_width(2.5); c.rectangle(-31,-31,62,62); c.stroke(); c.restore(); text(c,'福' if s==0 else '春',x+69,158,50,'#2a1c18')
        for i,s in enumerate(('春滿乾坤福滿門','天增歲月人增壽')): x=304+i*88; rgb(c,'#c23c2d'); c.rectangle(x,0,84,416); c.fill(); rgb(c,'#d8a13e'); c.set_line_width(3); c.rectangle(x+5,5,74,406); c.stroke(); text(c,s,x+42,40,50,'#241a17')
        rgb(c,'#c23c2d'); c.rectangle(304,420,208,92); c.fill(); rgb(c,'#d8a13e'); c.set_line_width(3); c.rectangle(309,425,198,82); c.stroke(); text(c,'門臨福五',333,466,46,'#241a17',False,1.0)
        rgb(c,'#6d4630'); c.rectangle(480,0,32,416); c.fill()
    L.append(paintvar(over(im,draw(f)),122,.05))
    # 12 窗與飾：直櫺窗 0..252x0..252；磚花窗 260..512x0..252；竹窗 0..252x260..512；懸魚 260..380x260..512；燈籠面 388..512
    im=flat('#7a5a3e')
    def f(c):
        rgb(c,'#2b231e'); c.rectangle(0,0,252,252); c.fill()
        for k in range(8): x=14+k*30; rgb(c,'#6a4a32'); c.rectangle(x,0,17,252); c.fill(); rgb(c,'#94704c'); c.rectangle(x,0,6,252); c.fill()
        for y in(0,118,236): rgb(c,'#5a3d29'); c.rectangle(0,y,252,16); c.fill(); rgb(c,'#8a6644'); c.rectangle(0,y,252,5); c.fill()
        rgb(c,'#2a221e'); c.rectangle(260,0,252,252); c.fill()
        for j in range(3):
            for i in range(3):
                x,y=260+i*84,j*84; rgb(c,'#7f3f2d'); c.set_line_width(17); c.rectangle(x+8,y+8,68,68); c.stroke(); rgb(c,'#b9654a'); c.set_line_width(11); c.rectangle(x+7,y+6,68,68); c.stroke(); c.move_to(x+42,y); c.line_to(x+42,y+84); c.move_to(x,y+42); c.line_to(x+84,y+42); c.stroke()
        rgb(c,'#2a2520'); c.rectangle(0,260,252,252); c.fill()
        for k in range(9): x=6+k*28; rgb(c,'#8a8a48'); c.rectangle(x,260,16,252); c.fill(); rgb(c,'#bdb873'); c.rectangle(x+3,260,5,252); c.fill(); [ (rgb(c,'#6d6a36'),c.rectangle(x-1,260+((k*53+y)%252),18,5),c.fill()) for y in(20,140)]
        rgb(c,'#ddd2ba'); c.rectangle(258,258,126,256); c.fill()
        for col,k in(('#8d3f2f',1.0),('#d9a94a',.90),('#3f7f8c',.80)):   # 懸魚：蝙蝠銜磬垂穗
            rgb(c,col); c.save(); c.translate(320,372); c.scale(k,k); c.move_to(0,-96); c.curve_to(22,-104,54,-86,56,-58); c.curve_to(44,-66,30,-60,26,-44); c.line_to(44,-10); c.line_to(16,-2); c.curve_to(26,30,16,70,0,112); c.curve_to(-16,70,-26,30,-16,-2); c.line_to(-44,-10); c.line_to(-26,-44); c.curve_to(-30,-60,-44,-66,-56,-58); c.curve_to(-54,-86,-22,-104,0,-96); c.fill(); c.restore()
        rgb(c,'#e9dfc9'); c.arc(320,340,9,0,7); c.fill()
        rgb(c,'#cf4430'); c.rectangle(388,260,124,252); c.fill()
        for k in range(6): rgb(c,'#a83324' if k%2 else '#e0603f',.7); c.rectangle(388+k*21,260,9,252); c.fill()
    L.append(paintvar(over(im,draw(f)),131,.06))
    g=rg(141); im=flat('#5f6132')                                                                        # 13 竹竿（直）
    def f(c):
        w=N/8
        for i in range(8):
            col=h2(['#b5b06a','#a3a458','#c4b878','#98994f'][g.integers(4)]); x=i*w
            for k in range(8): t=k/7; q=col*(.62+.52*math.sin(math.pi*min(1,.12+t*.86))); rgb(c,np.clip(q,0,1)); c.rectangle(x+2+t*(w-10),0,(w-4)/7+1,N); c.fill()
            o=g.uniform(0,170)
            for y in np.arange(o,o+N,N/3): rgb(c,col*.55); c.rectangle(x+1,y,w-2,4); c.fill(); rgb(c,np.clip(col*1.28,0,1)); c.rectangle(x+1,y+4,w-2,4); c.fill()
    L.append(paintvar(over(im,draw(f)),142,.07))
    k=16; Y,X=np.mgrid[0:N,0:N]; i,j=X//(N//k),Y//(N//k); fx,fy=(X%(N//k))/(N/k),(Y%(N//k))/(N/k); hz=((i+j)%2==0); im=flat('#c49d5e')*np.where(hz,.78+.34*np.sin(np.pi*fy),.70+.34*np.sin(np.pi*fx))[...,None]; im=im*np.where(hz,.86+.18*np.sin(np.pi*fx),.86+.18*np.sin(np.pi*fy))[...,None]; L.append(paintvar(im,151,.08)) # 14 竹編
    im=flat('#f2ede2')*(1+.018*noise(.6,5,161)+.018*noise(5,.6,162)+.02*noise(20,20,163))[...,None]; L.append(im)  # 15 中性布面／陶面，用頂點色上色
    return [np.clip(l,0,1) for l in L]
if __name__=='__main__':
    L=layers(); S=np.vstack([np.hstack(L[i*4:i*4+4]) for i in range(4)]); b=(S*255).round().astype(np.uint8)[...,::-1]; cv2.imwrite('/tmp/arch.png',b); cv2.imwrite('arch.webp',b,[cv2.IMWRITE_WEBP_QUALITY,86]); lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); np.save('/tmp/arch_mean.npy',np.array([lin(l).reshape(-1,3).mean(0) for l in L])); import os; print('KB',os.path.getsize('arch.webp')//1024)
