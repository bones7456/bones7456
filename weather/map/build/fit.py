"""反推底图的经纬度范围：调整四条边界，让 OSM 海岸线和气象局旧底图上的描边重合。

结果已经写进 geo.py，平时不用跑；需要先把气象局的 base-853.png 存成 data/nea-base.png：
https://www.weather.gov.sg/wp-content/themes/wiptheme/assets/img/base-853.png
"""
import json, numpy as np
from pathlib import Path
from PIL import Image
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.optimize import least_squares
W,H=853,479
DATA=Path(__file__).parent/'data'
im=np.array(Image.open(DATA/'nea-base.png').convert('RGB')).astype(float)
# 描边：蓝色调像素
lum=im.mean(2); blue=im[...,2]-im[...,0]
line=(blue>25)
print('描边像素',line.sum())
dt=distance_transform_edt(~line)
d=json.loads((DATA/'coast.json').read_text())
pts=[]
for e in d['elements']:
    g=np.array([(p['lon'],p['lat']) for p in e['geometry']])
    for a,b in zip(g[:-1],g[1:]):
        n=max(1,int(np.hypot(*(b-a))/0.0004)); t=np.arange(n)/n
        pts.append(a+(b-a)*t[:,None])
P=np.concatenate(pts)
def proj(p,P,rot=False):
    L,R,T,B=p[:4]
    x=(P[:,0]-L)/(R-L)*W; y=(T-P[:,1])/(T-B)*H
    if len(p)>4:
        c=p[4]; x,y=x+c*(y-H/2),y-c*(x-W/2)
    return x,y
def res(p,P):
    x,y=proj(p,P)
    # 像素中心在 +0.5
    return map_coordinates(dt,[y-0.5,x-0.5],order=1,mode='nearest')
best=None
for name,p0 in {'最初的估算':[103.555426,104.132921,1.477355,1.158784],'常见值':[103.565,104.13,1.475,1.156]}.items():
    r=res(p0,P); print(name,p0,'中位误差px',np.median(r[r<15]).round(2),'<1px占比',(r<1).mean().round(3))
    p=np.array(p0)
    for cap in (12,6,3,2):
        # 只用当前离描边近的点（柔佛海岸、填海新地不在底图上，自动剔除）
        for _ in range(4):
            r=res(p,P); sel=P[r<cap]
            s=least_squares(lambda q:res(np.array(q),sel),p,loss='soft_l1',f_scale=0.5,x_scale=[1e-3]*4,diff_step=1e-6)
            p=s.x
    r=res(p,P); print('  拟合后 L,R,T,B =',p.round(6).tolist(),'点数',(r<3).sum(),'中位',np.median(r[r<3]).round(3),'<1px',(r[r<3]<1).mean().round(3))
    best=p
s=least_squares(lambda q:res(np.array(q),P[res(best,P)<2]),list(best)+[0],loss='soft_l1',f_scale=0.5,x_scale=[1e-3]*5)
print('加旋转项',s.x.round(6).tolist(),'=> 旋转角(度)',np.degrees(s.x[4]).round(4))
print('写进 geo.py 的 L,R,T,B =',*map(float,best))
kx=(best[1]-best[0])*111.32*np.cos(np.radians(1.32))/W; ky=(best[2]-best[3])*110.574/H
print('每像素 km: x',kx.round(5),'y',ky.round(5),' 云图每像素 km: x',(kx*W/217).round(4),'y',(ky*H/120).round(4))
print('--- 稳定性：只用部分海岸线重新拟合')
for nm,mask in {'西半':P[:,0]<103.82,'东半':P[:,0]>=103.82,'北半':P[:,1]>1.34,'南半':P[:,1]<=1.34}.items():
    Q=P[mask]; Q=Q[res(best,Q)<2]
    s=least_squares(lambda q:np.append(res(np.array(q),Q),0),best,loss='soft_l1',f_scale=0.5,x_scale=[1e-3]*4,diff_step=1e-6)
    print(nm,len(Q),((s.x-best)*[1477,1477,1471,1471]).round(2).tolist(),'px')
