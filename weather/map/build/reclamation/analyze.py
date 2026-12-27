"""逐期去云合成、判断水陆，推算每个像素是哪一期变成陆地的 -> data/ana.pkl、data/K.pkl，并和官方面积对照"""
import json, pickle, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage as nd
HERE = Path(__file__).parent; DATA = HERE / 'data'; MAP = HERE.parent / 'data'
W, H = 1706, 958
P = json.loads((HERE / 'periods.json').read_text()); Y = list(P); n = len(Y)
load = lambda i: dict(np.load(DATA / f'{i}.npz'))

# 今天的海岸线以内（含水库），来自 ../base.py
polys = lambda g: [g] if g.geom_type == 'Polygon' else [p for x in g.geoms for p in polys(x)]
m = Image.new('L', (W, H)); d = ImageDraw.Draw(m)
for p in polys(pickle.loads((MAP / 'land.pkl').read_bytes())): d.polygon([(x * 2, y * 2) for x, y in p.exterior.coords], fill=1)
OUT = np.array(m).astype(bool)

# 1. 每期取多张影像的中位数，去掉云
wet, rgb = [], {}
for y in Y:
    S = [load(i) for i in P[y]]; mss = 'nir09' in S[0]; st = {}   # MSS：1970 年代的老传感器，波段不同，且是原始 DN
    for k in ('green', 'red', 'nir08', 'nir09', 'swir16', 'blue'):
        if not all(k in s for s in S): continue
        a = []
        for s in S:
            v = s[k].astype('float32'); q = s['qa_pixel']; v[(s[k] == 0) | (q & 1 > 0)] = np.nan
            v = v / np.nanpercentile(v, 99.5) * .35 if mss else v * 2.75e-5 - .2
            if len(S) > 1: v[(q & (8 if mss else 0b11010)) > 0] = np.nan
            a.append(v)
        b = np.nanmedian(np.stack(a), 0)
        if np.isnan(b).any():   # 每张都有云的像素，退回未去云的最小值
            a0 = []
            for s in S:
                v = s[k].astype('float32'); v[s[k] == 0] = np.nan
                a0.append(v / np.nanpercentile(v, 99.5) * .35 if mss else v * 2.75e-5 - .2)
            b = np.where(np.isnan(b), np.nanmin(np.stack(a0), 0), b)
        st[k] = np.nan_to_num(b)
    rgb[y] = st
    if mss:   # 按 1973 年那张定的阈值；只看近红外会把市区误判成水
        g, i9 = S[0]['green'].astype(float), S[0]['nir09'].astype(float); w = ((g - i9) / (g + i9 + 1) > .35) & (i9 < 37)
    else: w = (st['green'] - st['swir16']) / (st['green'] + st['swir16'] + 1e-6) > 0
    wet.append(w); print(y, len(S), '张', flush=True)
wet = np.stack(wet)

# 2. 与外海连通的水面才算海，内陆水库和河道不算
def sea(w):
    w = w | ~nd.binary_dilation(OUT, iterations=3); w = nd.binary_opening(w, iterations=2)
    l, _ = nd.label(w); return l == np.bincount(l[l > 0]).argmax()
b2 = np.array(Image.open(MAP / 'base2x.png').convert('RGB')).astype(int)
INL = nd.binary_opening(np.abs(b2 - [227, 232, 238]).max(2) < 4, iterations=2); INL = nd.binary_dilation(INL, iterations=3) & OUT   # 底图上的内陆水域
S = np.stack([sea(nd.median_filter(w.astype('uint8'), 3) > 0) for w in wet])

# 3. 每个像素拟合“第 K 期起变成陆地”，取与各期观测最吻合的 K（0=一直是陆地，n=至今还是海）
cost = np.stack([(~S[:k]).sum(0) + S[k:].sum(0) for k in range(n + 1)]); K = n - cost[::-1].argmin(0)
K = np.where(cost[0] <= cost.min(0), 0, K); K = nd.median_filter(K, 7); K[INL] = 0

px = (104.134036 - 103.554239) * 111.320 * np.cos(np.radians(1.315)) / W * (1.478123 - 1.152559) * 110.574 / H   # 每像素 km²
A = json.loads((DATA / 'area.json').read_text())['result']['records'][0]; last = max(k for k in A if k.isdigit()); base = None
for i, y in enumerate(Y):
    a = ((K <= i) & OUT).sum() * px; off = float(A.get(y, A[last])); base = base or (a, off)
    print(f'{y} 比 {Y[0]} 增加：卫星 {a - base[0]:.1f} km²，官方 {off - base[1]:.1f} km²')
(DATA / 'ana.pkl').write_bytes(pickle.dumps((Y, wet, OUT, rgb), 4)); (DATA / 'K.pkl').write_bytes(pickle.dumps((Y, K, OUT, INL), 4))
