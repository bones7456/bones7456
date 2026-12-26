"""底图：海岸线 + 内陆水体 -> ../base.svg，并把陆地多边形存给 overlays.py 用"""
from geo import *
import pickle
b=load('border.json')['elements'][0]
sg=unary_union(list(polygonize(unary_union([LineString(g2(m['geometry'])) for m in b['members'] if m['type']=='way' and len(m['geometry'])>1]))))
print('国界多边形 面积km2',round(sg.area*.07565*.07515,1))
cw=[g2(e['geometry']) for e in load('coast.json')['elements']]
land=[];hole=[]
for r in rings(cw):
    if r[0]!=r[-1] or len(r)<4: continue
    a=sum(x1*y2-x2*y1 for (x1,y1),(x2,y2) in zip(r[:-1],r[1:]))/2
    p=make_valid(Polygon(r)); 
    if p.representative_point().within(sg): (land if a<0 else hole).append(p)   # y 轴向下，逆时针(陆地在左)面积为负
land=unary_union(land); print('岛屿数',len(polys(land)),'海岸线内水域',len(hole))
if hole: land=land.difference(unary_union(hole))
print('陆地面积 km2',round(land.area*.07565*.07515,1),'(官方约 736-744)')
ws=[]
for e in load('water.json')['elements']:
    t=e['tags']
    if t.get('water') in('swimming_pool','fountain','wastewater'): continue
    if e['type']=='way':
        g=g2(e['geometry'])
        if len(g)>3 and g[0]==g[-1]: ws.append(make_valid(Polygon(g)))
    else:
        o=[g2(m['geometry']) for m in e['members'] if m['type']=='way' and m.get('role')!='inner' and 'geometry' in m]; i=[g2(m['geometry']) for m in e['members'] if m['type']=='way' and m.get('role')=='inner' and 'geometry' in m]
        mk=lambda ww: unary_union(list(polygonize(unary_union([LineString(w) for w in ww if len(w)>1])))) if ww else Polygon()
        ws.append(mk(o).difference(mk(i)))
water=unary_union(ws).intersection(land)
water=water.buffer(.08).buffer(-.08)
water=unary_union([p for p in polys(water) if p.area>2.0])
print('内陆水体',len(polys(water)),'km2',round(water.area*.07565*.07515,1))
(DATA/'land.pkl').write_bytes(pickle.dumps(land))
landS=unary_union([p for p in polys(land.simplify(.07)) if p.area>.12]); waterS=unary_union([p for p in polys(water.simplify(.08))])
lp=ppath(landS); wp=ppath(waterS)
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="853" height="479" viewBox="0 0 {W*S} {H*S}"><!-- Map data © OpenStreetMap contributors, ODbL 1.0 --><defs><path id="l" d="{lp}"/></defs><path fill="#eee" d="M0 0h{W*S}v{H*S}H0z"/><g stroke-linejoin="round"><g fill="none" stroke="#000" stroke-opacity=".03"><use href="#l" stroke-width="64"/><use href="#l" stroke-width="46"/><use href="#l" stroke-width="28"/></g><use href="#l" fill="#fff" stroke="#5b76a3" stroke-width="7"/><path fill="#e3e8ee" stroke="#7f95b9" stroke-width="4" d="{wp}"/></g></svg>'''
(OUT/'base.svg').write_text(svg); print('base.svg',len(svg),'陆地',len(lp),'水',len(wp))
