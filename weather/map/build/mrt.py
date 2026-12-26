"""地铁：整理各线走向和已运营车站，存成 data/mrt.pkl 给 overlays.py 用"""
from geo import *
import re,pickle,collections
RL=load('rail.json')['elements']; NEW=load('railnew.json')['elements']; ST=load('stn.json')['elements']
COL={'NSL':'#d42e12','EWL':'#009645','NEL':'#9900aa','CCL':'#fa9e0d','DTL':'#005ec4','TEL':'#9d5b25'}
PRE={'NSL':'NS','EWL':'EW|CG','NEL':'NE','CCL':'CC|CE','DTL':'DT','TEL':'TE'}
geo={k:[] for k in COL}; stops={k:[] for k in COL}
for e in RL:
    r=e['tags'].get('ref')
    if r in COL:
        for m in e['members']:
            if m['type']=='way' and m.get('role','')=='' and 'geometry' in m: geo[r].append(LineString(g2(m['geometry'])))
            if m['type']=='node' and 'stop' in m.get('role',''): stops[r].append(xy(m['lon'],m['lat']))
# 2026-12-26 开通的 TEL5 / DTL3e：下载时 OSM 的线路关系还没包含这几段，先按 way id 补上。
# 以后 OSM 更新了，这里和下面的 4 个站名特例就可以删掉（留着也只是重复，不影响结果）
ids={'TEL':[474446523,1388559110,1388559120,1388559121,1388559122,1388559123],'DTL':[178063325,1388559109,*range(1388559112,1388559118)]}
for e in NEW:
    for r,i in ids.items():
        if e['id'] in i: geo[r].append(LineString(g2(e['geometry'])))
sta={}
for e in ST:
    t=e['tags']; ref=t.get('ref',''); n=t.get('name:en') or t.get('name')
    c=e.get('center') or e
    if not n or not re.search(r'\b(NS|EW|CG|NE|CC|CE|DT|TE)\d+',ref): continue
    s=sta.setdefault(n,{'p':[],'ref':set()}); s['p'].append(xy(c['lon'],c['lat'])); s['ref']|=set(re.findall(r'(?:NS|EW|CG|NE|CC|CE|DT|TE)\d+[A-Z]?',ref))
out={}; cnt=collections.Counter()
for n,s in sta.items():
    p0=np.mean(s['p'],0); pts=[]
    for l,pre in PRE.items():
        if not any(re.match(f'({pre})\\d',r) for r in s['ref']): continue
        near=[q for q in stops[l] if np.hypot(*(np.array(q)-p0))<5]
        if near: pts.append(np.mean(near,0)); cnt[l]+=1
        elif (n,l) in {('Bedok South','TEL'),('Sungei Bedok','TEL'),('Sungei Bedok','DTL'),('Xilin','DTL')}: pts.append(p0); cnt[l]+=1
        elif l: print('  未运营或缺站点：',n,sorted(s['ref']),l)
    if pts: out[n]=(np.mean(pts,0),len(pts))
print('各线站数',dict(cnt),' 总站数(换乘合并)',len(out))
(DATA/'mrt.pkl').write_bytes(pickle.dumps((geo,out,COL)))
