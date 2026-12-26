"""共用：坐标投影、读取数据、生成 SVG 路径。画布单位沿用气象局底图的 853x479。"""
import json, numpy as np
from pathlib import Path
from shapely.geometry import Polygon, LineString, MultiLineString, Point, box
from shapely.ops import unary_union, linemerge, polygonize
from shapely import make_valid
# 画布的经纬度范围（左、右、上、下），由 fit.py 拟合得到；index.html 的 mapBounds 和小组件的 MAP 用的是同一组数
L,R,T,B=103.5542383513244,104.13403574062038,1.4781235633184333,1.1525586347145518
W,H=853,479
DATA=Path(__file__).parent/'data'; OUT=Path(__file__).parent.parent
load=lambda f:json.loads((DATA/f).read_text())
xy=lambda lon,lat:((lon-L)/(R-L)*W,(T-lat)/(T-B)*H)
g2=lambda g:[xy(p['lon'],p['lat']) for p in g]
def polys(geom):
    if geom.is_empty: return []
    if geom.geom_type=='Polygon': return [geom]
    return [p for g in getattr(geom,'geoms',[]) for p in polys(g)]
def lines(geom):
    if geom.is_empty: return []
    if geom.geom_type=='LineString': return [geom]
    return [p for g in getattr(geom,'geoms',[]) for p in lines(g)]
def rings(ways):  # 按端点首尾相接拼环，保留方向
    ways=[list(w) for w in ways]; out=[]
    while ways:
        c=ways.pop()
        while c[0]!=c[-1]:
            for i,w in enumerate(ways):
                if w[0]==c[-1]: c+=w[1:]; ways.pop(i); break
                if w[-1]==c[0]: c=w[:-1]+c; ways.pop(i); break
            else: break
        out.append(c)
    return out
S=10  # viewBox 放大 10 倍取整，精度 0.1 单位约 7.5 米
def path(coords,close=False):
    q=[(round(x*S),round(y*S)) for x,y in coords]; o=[q[0]]
    for p in q[1:]:
        if p!=o[-1]: o.append(p)
    if close and o[0]==o[-1]: o=o[:-1]
    if len(o)<(3 if close else 2): return ''
    s=f'M{o[0][0]} {o[0][1]}l'; prev=o[0]; first=True
    for p in o[1:]:
        for d in (p[0]-prev[0],p[1]-prev[1]):
            s+=('' if first or d<0 else ' ')+str(d); first=False
        prev=p
    return s+('z' if close else '')
def ppath(geom): return ''.join(path(r.coords,True) for p in polys(geom) for r in [p.exterior,*p.interiors])
def lpath(geom): return ''.join(path(l.coords) for l in lines(geom))
