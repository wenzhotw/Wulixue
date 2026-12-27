# 真實地理：內政部 20 公尺數值地形模型（政府資料開放授權，經 OsmHackTW/terrain-rgb 轉成圖磚，z12，約 35 公尺一點）
# 遊戲座標：x 向東、z 向南，單位 0.18／公尺（1:5.56），水平與垂直同一比例，不誇大高度
import numpy as np,cv2,math,os
LA,LO,K=24.9815,121.5783,.18
MX=math.cos(math.radians(24.98))*111320*K; MZ=110760*K
X0,Y0=3429,1752; T=256; D=cv2.imread(os.path.join(os.path.dirname(os.path.abspath(__file__)),'dem','muzha_z12.png'),-1).astype(np.float32)/10
D=cv2.GaussianBlur(D,(0,0),.75)      # 圖磚是最近鄰取樣，抹掉階梯
def world(la,lo): return (lo-LO)*MX,-(la-LA)*MZ
def geo(x,z): return LA-np.asarray(z)/MZ,LO+np.asarray(x)/MX
def elev(x,z):
    """遊戲座標處的真實海拔（公尺）"""
    la,lo=geo(x,z); N=4096; u=((lo+180)/360*N-X0)*T-.5; v=((1-np.arcsinh(np.tan(np.radians(la)))/math.pi)/2*N-Y0)*T-.5
    u=np.atleast_2d(np.asarray(u,np.float32)); v=np.atleast_2d(np.asarray(v,np.float32)); return cv2.remap(D,u,v,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
