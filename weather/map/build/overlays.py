"""4 个叠加层 -> ../{mrt,expressway,landmarks,town}.svg。标注位置是手工摆的，改完要看图检查有没有重叠"""
from geo import *
import pickle,html
from shapely import maximum_inscribed_circle
land=pickle.loads((DATA/'land.pkl').read_bytes())
F=12.5; LH=12.5; SRC='Map data © OpenStreetMap contributors, ODbL 1.0'
def text(x,y,ls,anchor='start',LH=LH):
    a={'start':'','middle':' text-anchor="middle"','end':' text-anchor="end"'}[anchor]
    sp=''.join(f'<tspan x="{round(x*S)}" y="{round((y+i*LH)*S)}">{html.escape(l)}</tspan>' for i,l in enumerate(ls))
    return f'<text{a}>{sp}</text>'
def lead(pts): return path(pts)
def svg(name,body):
    s=f'<svg xmlns="http://www.w3.org/2000/svg" width="853" height="479" viewBox="0 0 {W*S} {H*S}"><!-- {SRC} --><g font-family="Helvetica Neue,Arial,sans-serif" font-size="{F*S:.0f}" fill="#111" stroke-linejoin="round" stroke-linecap="round">{body}</g></svg>'
    (OUT/f'{name}.svg').write_text(s); print(name,len(s))
halo=lambda t:f'<g stroke="#fff" stroke-width="30" stroke-opacity=".85" paint-order="stroke">{"".join(t)}</g>'
def leaders(ds): d=''.join(ds); return f'<path fill="none" stroke="#fff" stroke-width="20" stroke-opacity=".7" d="{d}"/><path fill="none" stroke="#222" stroke-width="7" d="{d}"/>'

# ---- 地铁 ----
geo,sta,COL=pickle.loads((DATA/'mrt.pkl').read_bytes())
geo={k:linemerge(unary_union(v)) for k,v in geo.items()}
TERM=[('NSL','Jurong East'),('NSL','Marina South Pier'),('EWL','Pasir Ris'),('EWL','Tuas Link'),('EWL','Changi Airport'),('NEL','HarbourFront'),('NEL','Punggol Coast'),('CCL','Dhoby Ghaut'),('DTL','Bukit Panjang'),('DTL','Sungei Bedok'),('TEL','Woodlands North'),('TEL','Sungei Bedok')]
for k,n in TERM:
    p=Point(sta[n][0]); g=geo[k]; ends={}
    for l in lines(g):
        for c in (l.coords[0],l.coords[-1]): ends[c]=ends.get(c,0)+1
    tail=[Point(c) for c,q in ends.items() if q==1 and .5<p.distance(Point(c))<22]
    if not tail: continue
    ring=[q for l in lines(g.intersection(p.buffer(4).boundary)) for q in l.coords] or [q.coords[0] for q in getattr(g.intersection(p.buffer(4).boundary),'geoms',[])]
    e=max(tail,key=p.distance); far=e if e.distance(p)<4 else min((Point(q) for q in ring),key=e.distance)
    u=np.array(far.coords[0])-p.coords[0]; u/=np.hypot(*u); v=np.array([-u[1],u[0]]); o=np.array(p.coords[0])+u*.1
    half=Polygon([o+v*30,o+v*30+u*30,o-v*30+u*30,o-v*30]); zone=half.intersection(p.buffer(e.distance(p)+1.5))
    geo[k]=g.difference(zone); print('  剪尾轨',k,n,'%.1f'%e.distance(p),'剪掉长度 %.1f'%(g.length-geo[k].length))
ends={n for _,n in TERM}
body=''.join(f'<path fill="none" stroke="{COL[k]}" stroke-width="22" d="{lpath(linemerge(unary_union(geo[k])).simplify(.12))}"/>' for k in COL)
dots={1:'',2:''}
for n,(p,k) in sta.items(): dots[2 if n in ends else min(k,2)]+=f'M{p[0]*S:.0f} {p[1]*S:.0f}h0'
for k,w in ((1,27),(2,42)): body+=f'<path stroke="#333" stroke-width="{w}" d="{dots[k]}"/><path stroke="#fff" stroke-width="{w-12}" d="{dots[k]}"/>'
st=lambda n:sta[n][0]
def rel(n,*steps):  # 从站点出发的折线，V/H 为绝对坐标
    x,y=st(n); o=[(x,y)]
    for c,v in steps:
        x,y=(x,v) if c=='V' else (v,y); o.append((x,y))
    return lead(o)
T=[];D=[]
def lab(n,x,y,anchor='start',ls=None,steps=()):
    T.append(text(x,y,ls or [n],anchor)); 
    if steps: D.append(rel(n,*steps))
lab('Woodlands North',334,25,'end',['Woodlands','North'])
lab('Sembawang',406,35,steps=(('V',31),('H',403)))
lab('Yishun',418,76); lab('Choa Chu Kang',274,141,'end'); lab('Bukit Panjang',313,150)
lab('Beauty World',335,175,ls=['Beauty','World'],steps=(('V',177),('H',332)))
lab('Bishan',418,179,'end',steps=(('V',175),('H',421)))
lab('Botanic Gardens',383,198,'middle',['Botanic','Gardens'],(('V',214),))
lab('Buona Vista',346,223,'middle',['Buona','Vista'],(('V',239),))
lab('Newton',411,228,'middle',steps=(('V',231),)); lab('Little India',433,238,steps=(('V',241),))
lab('Dhoby Ghaut',410,298,'end',steps=(('H',405),('V',287)))
lab('Punggol Coast',529,97); lab('Tampines',552,128,'middle',steps=(('H',554),('V',132)))
lab('Bedok North',532,148,'middle',['Bedok','North'],(('V',164),))
lab('Pasir Ris',582,148,'middle'); lab('Upper Changi',607,158,steps=(('H',612),('V',162)))
lab('Changi Airport',645,182); lab('Serangoon',489,192,steps=(('H',486),)); lab('MacPherson',488,206,steps=(('V',209),))
lab('Expo',606,214); lab('Sungei Bedok',602,259,steps=(('V',255),('H',599))); lab('Tanah Merah',586,274,steps=(('V',270),('H',583)))
lab('Paya Lebar',503,254,steps=(('H',521),('V',243)))
lab('Bugis',494,267,steps=(('H',491),)); lab('Promenade',488,281,steps=(('H',467),('V',277),('H',485)))
lab('City Hall',482,295,steps=(('V',280),('H',461),('V',291),('H',479))); lab('Marina South Pier',470,308,steps=(('H',467),))
lab('Bayfront',476,322,steps=(('V',318),('H',473))); lab('Marina Bay',467,336,steps=(('V',332),('H',464)))
lab('Raffles Place',456,350,steps=(('V',346),('H',453))); lab('Chinatown',444,364,steps=(('V',360),('H',441)))
lab('Outram Park',419,376,'middle',['Outram','Park'],(('V',364),)); lab('HarbourFront',397,328,'end')
lab('Jurong East',248,231,'middle',steps=(('H',252),('V',220))); lab('Joo Koon',182,197,'middle',steps=(('V',200),))
lab('Tuas Link',112,196,'middle'); lab('Tuas Crescent',126,231,'end',['Tuas','Crescent'],(('H',129),))
svg('mrt',body+leaders(D)+halo(T))

# ---- 高速公路 ----
NAMES='AYE BKE CTE ECP KJE KPE MCE PIE SLE TPE'.split(); E={k:[] for k in NAMES}
for w in load('moto.json')['elements']:
    if w['tags'].get('ref') in E: E[w['tags']['ref']].append(LineString(g2(w['geometry'])))
E={k:unary_union(v) for k,v in E.items()}
# 互通立交处主线标签中断，把末端接到最近的另一条高速上
gap=[]
for k,g in E.items():
    rest=unary_union([v for j,v in E.items() if j!=k]); cnt={}
    for l in lines(linemerge(g)):
        for c in (l.coords[0],l.coords[-1]): cnt[c]=cnt.get(c,0)+1
    for c,n in cnt.items():
        d=rest.distance(Point(c))
        if n==1 and .3<d<16:
            q=rest.interpolate(rest.project(Point(c))) if rest.geom_type=='LineString' else min((l.interpolate(l.project(Point(c))) for l in lines(rest)),key=lambda q:q.distance(Point(c)))
            gap.append((k,LineString([c,q]))); print('  接缝',k,[round(v) for v in c],round(d,1))
# 每条高速一种颜色，路牌底色和路一致
EC=dict(AYE='#d18f00',BKE='#2e9d48',CTE='#8b5a2b',ECP='#7b3fa0',KJE='#6aa63a',KPE='#00897b',MCE='#e8590c',PIE='#d62828',SLE='#1d3f94',TPE='#1e9fd9')
body=''.join(f'<path fill="none" stroke="{EC[k]}" stroke-width="24" d="{lpath(linemerge(unary_union([g,*(l for j,l in gap if j==k)])).simplify(.12))}"/>' for k,g in E.items())
T=[];B=[]; BW,BH=26,13
def shield(k,x,y):  # 吸附到该条高速上最近的点
    g=E[k]; q=min((l.interpolate(l.project(Point(x,y))) for l in lines(g)),key=lambda q:q.distance(Point(x,y))); x,y=q.x,q.y
    B.append((k,x,y)); return x,y
def xl(k,x,y,tx,ty,ls,anchor='start'): shield(k,x,y); T.append(text(tx,ty,ls,anchor,11.5))
xl('BKE',322,104,304,100,['Bukit Timah','Expressway'],'end')
xl('KJE',250,156,231,146,['Kranji','Expressway'],'end')
xl('SLE',398,124,398,99,['Seletar','Expressway'],'middle')
xl('TPE',560,151,570,130,['Tampines','Expressway'])
xl('KPE',507,190,525,178,['Kallang–','Paya Lebar','Expressway'])
xl('PIE',395,222,398,198,['Pan-Island','Expressway'],'middle')
xl('CTE',427,246,409,244,['Central','Expressway'],'end')
xl('AYE',318,256,313,278,['Ayer Rajah','Expressway'],'end')
xl('ECP',550,253,556,272,['East Coast','Parkway'])
xl('MCE',462,298,480,304,['Marina Coastal','Expressway'])
for k,x,y in (('PIE',181,204),('PIE',287,205),('PIE',540,215),('AYE',205,229),('CTE',449,155),('TPE',478,113)): shield(k,x,y)
rect=lambda x,y:f'M{(x-BW/2)*S:.0f} {(y-BH/2)*S:.0f}h{BW*S}v{BH*S}h-{BW*S}z'
sh=f'<path fill="#fff" stroke="#fff" stroke-width="22" d="{"".join(rect(x,y) for _,x,y in B)}"/>'+''.join(f'<path fill="{EC[k]}" stroke="{EC[k]}" stroke-width="10" d="{"".join(rect(x,y) for j,x,y in B if j==k)}"/>' for k in NAMES)
sh+=f'<g fill="#fff" font-size="100" font-weight="700" text-anchor="middle">'+''.join(f'<text x="{x*S:.0f}" y="{(y+3.6)*S:.0f}">{k}</text>' for k,x,y in B)+'</g>'
svg('expressway',body+'<g font-size="108">'+halo(T)+'</g>'+sh)

# ---- 地标 ----
LM=[('Sungei Buloh',1.44494,103.72658,'t'),('Woodlands|Checkpoint',1.44591,103.76856,'r'),('Singapore Zoo',1.40371,103.79442,'r'),('Bird Paradise',1.40547,103.78143,'l'),('Night Safari',1.4014,103.78735,'b'),('Coney Island',1.40947,103.92315,'l'),('NUS',1.29628,103.77731,'l'),('Haw Par Villa',1.28418,103.78247,'l'),('Orchard Road',1.30395,103.83197,'l'),('Chinatown',1.2815,103.84423,'l'),('National|Stadium',1.30444,103.87435,'r'),('Seletar Airport',1.41706,103.86807,'t'),
('Pulau Ubin',1.41352,103.9593,'t'),('Chek Jawa',1.40869,103.99077,'r'),('Tuas|Checkpoint',1.3485,103.636,'t'),('NTU',1.3483,103.68297,'t'),
('Singapore|Discovery|Centre',1.33266,103.67905,'l'),('Chinese|Garden',1.33858,103.73047,'t'),('Science|Centre',1.33287,103.73605,'r'),('Bukit Timah|Hill',1.35469,103.77637,'t'),
('TreeTop Walk',1.361,103.81159,'r'),('MacRitchie Reservoir',1.34481,103.82393,'r'),('Botanic Gardens',1.31467,103.81606,'l'),
('Mount Faber',1.27357,103.81764,'l'),('Fort Siloso',1.25875,103.80855,'l'),('East Coast|Park',1.30473,103.92227,'r'),('Changi Airport|& Jewel',1.3602,103.9898,'t')]
LL=[('National|Museum',1.29656,103.84841,439,227,'end',[('V',243)]),('Esplanade',1.28966,103.85568,455,215,'start',[('V',211),('H',452)]),('Kampong|Glam',1.30222,103.85899,455,229,'start',[('V',235),('H',452)]),
('Fort Canning',1.29404,103.8467,412,272,'end',[('H',415)]),('Singapore Flyer',1.28942,103.86313,484,282,'start',[('H',481)]),('Gardens by the Bay',1.2816,103.8636,484,297,'start',[('H',467),('V',293),('H',481)]),
('Marina Bay Sands',1.2837,103.86072,484,312,'start',[('V',308),('H',481)]),('Merlion Park',1.28678,103.8545,484,327,'start',[('V',323),('H',481)]),('Lau Pa Sat',1.28061,103.85048,484,342,'start',[('V',338),('H',481)]),
('Oceanarium',1.25834,103.82046,373,344,'end',[('V',340),('H',376)]),('Universal Studios|Sentosa',1.25423,103.82299,395,367,'middle',[('V',355)])]
T=[];D=[];dd=''
for n,la,lo,d in LM:
    x,y=xy(lo,la); ls=n.split('|'); k=len(ls); dd+=f'M{x*S:.0f} {y*S:.0f}h0'
    if d=='t': T.append(text(x,y-6-(k-1)*LH,ls,'middle'))
    elif d=='b': T.append(text(x,y+14,ls,'middle'))
    else: T.append(text(x+(5.5 if d=='r' else -5.5),y+4-(k-1)*LH/2,ls,'start' if d=='r' else 'end'))
for n,la,lo,tx,ty,an,steps in LL:
    x,y=xy(lo,la); dd+=f'M{x*S:.0f} {y*S:.0f}h0'; o=[(x,y)]
    for c,v in steps: x,y=(x,v) if c=='V' else (v,y); o.append((x,y))
    D.append(lead(o)); T.append(text(tx,ty,n.split('|'),an))
svg('landmarks',leaders(D)+halo(T)+f'<path stroke="#fff" stroke-width="60" d="{dd}"/><path stroke="#d0104c" stroke-width="46" d="{dd}"/>')

# ---- 市镇（URA 2025 总规规划区，中央区 11 个小区合并为 City）----
P={}; CA=[]
for f in load('planning-area.geojson')['features']:
    g=f['geometry']; ps=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']; n=f['properties']['PLN_AREA_N']
    P[n]=unary_union([make_valid(Polygon([xy(*c[:2]) for c in p[0]],[[xy(*c[:2]) for c in r] for r in p[1:]])) for p in ps])
    if f['properties']['CA_IND']=='Y': CA.append(n)
Z={k:v for k,v in P.items() if k not in CA}; Z['CITY']=unary_union([P[k] for k in CA])
outer=unary_union([Polygon(p.exterior) for p in polys(unary_union(list(Z.values())).buffer(.3).buffer(-.3))]).boundary
inner=unary_union([z.boundary for z in Z.values()]).difference(outer.buffer(.45)).intersection(land.buffer(.5)).difference(unary_union([box(0,268,300,H),box(355,316,W,H)]))
inner=linemerge(unary_union(inner)); LS=lines(inner)
def linked(i,c):  # 端点是否接着别的边界线或海岸
    p=Point(c); return p.distance(outer)<1.2 or any(j!=i and p.distance(m)<.3 for j,m in enumerate(LS))
inner=MultiLineString([l for i,l in enumerate(LS) if l.length>12 or (linked(i,l.coords[0]) and linked(i,l.coords[-1]) and not (l.length<8 and all(Point(c).distance(outer)<1.2 for c in (l.coords[0],l.coords[-1]))))]).simplify(.12)
print('内部边界段数',len(lines(inner)),'总长',round(inner.length))
NM={'CENTRAL WATER CATCHMENT':'Central Water|Catchment','WESTERN WATER CATCHMENT':'Western|Water|Catchment','LIM CHU KANG':'Lim|Chu Kang','SUNGEI KADUT':'Sungei|Kadut','CHOA CHU KANG':'Choa|Chu Kang','BUKIT PANJANG':'Bukit|Panjang','BUKIT BATOK':'Bukit|Batok','JURONG WEST':'Jurong|West','JURONG EAST':'Jurong|East','BOON LAY':'Boon|Lay','PAYA LEBAR':'Paya|Lebar','MARINE PARADE':'Marine|Parade','BUKIT MERAH':'Bukit|Merah','CHANGI BAY':'Changi|Bay'}
POS={'ANG MO KIO':(424,137),'CENTRAL WATER CATCHMENT':(350,133),'SERANGOON':(461,153),'HOUGANG':(494,172),'BUKIT BATOK':(290,187),'BUKIT PANJANG':(327,166),'BUKIT TIMAH':(347,215),'NOVENA':(411,223),'TOA PAYOH':(454,206),'JURONG EAST':(271,218),'CLEMENTI':(308,241)}
T=[]
for k,z in Z.items():
    if k in('NORTH-EASTERN ISLANDS','WESTERN ISLANDS','SOUTHERN ISLANDS'): continue
    ls=NM.get(k,k.title()).split('|'); c=maximum_inscribed_circle(max(polys(z.intersection(land)),key=lambda p:p.area),tolerance=.5).coords[0]
    x,y=POS.get(k,c); T.append(text(x,y+4-(len(ls)-1)*LH/2,ls,'middle'))
for n,x,y in (('Pulau Ubin',600,79),('Pulau Tekong',738,103),('Jurong|Island',172,305),('Sentosa',382,349),('Southern|Islands',439,400),('Western|Islands',283,400)): T.append(text(x,y,n.split('|'),'middle'))
SRC='Planning areas: URA Master Plan 2025 via data.gov.sg, Singapore Open Data Licence 1.0'
svg('town',f'<path fill="none" stroke="#ff5f9e" stroke-width="9" d="{lpath(inner)}"/>'+halo(T))
