"""从 Microsoft Planetary Computer 读取 Landsat 影像，裁成和地图相同的经纬度范围，存到 data/<影像 id>.npz

用法：python sat.py            下载 periods.json 里的全部影像（约 900 MB，已有的跳过）
      python sat.py 2026-07-01 2028-01-31   列出这段时间云量少的影像，挑几张把 id 填进 periods.json
"""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_bounds
from rasterio.vrt import WarpedVRT

HERE = Path(__file__).parent; DATA = HERE / 'data'
L, R, T, B = 103.554239, 104.134036, 1.478123, 1.152559  # 同 ../geo.py，取 6 位小数
W, H = 1706, 958
API = 'https://planetarycomputer.microsoft.com/api/'
AREA = 'https://data.gov.sg/api/action/datastore_search?resource_id=d_0b2c034da121ef8efc71949af1694b4d&limit=20'  # 官方历年陆地面积
BANDS = ['blue', 'green', 'red', 'nir08', 'nir09', 'swir16', 'qa_pixel']  # nir09 只有 1973 年的 MSS 有

def get(url, body=None):
    req = urllib.request.Request(url, body and json.dumps(body).encode(), {'User-Agent': 'sg-map-research/1.0', 'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=40))

def band(href, token, nearest):
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY=3, GDAL_HTTP_TIMEOUT=30):
        with rasterio.open(f'{href}?{token}') as s, WarpedVRT(s, crs='EPSG:4326', transform=from_bounds(L, B, R, T, W, H), width=W, height=H, resampling=Resampling.nearest if nearest else Resampling.bilinear) as v:
            return v.read(1)

def fetch(id):
    f = DATA / f'{id}.npz'
    if f.exists(): return
    c = 'landsat-c2-l1' if id.startswith('LM') else 'landsat-c2-l2'
    assets = get(f'{API}stac/v1/collections/{c}/items/{id}')['assets']; token = get(f'{API}sas/v1/token/{c}')['token']
    ks = [k for k in BANDS if k in assets]
    with ThreadPoolExecutor(5) as ex: d = dict(zip(ks, ex.map(lambda k: band(assets[k]['href'], token, k.startswith('qa')), ks)))
    tmp = f.with_suffix('.tmp.npz'); np.savez_compressed(tmp, **d); os.replace(tmp, f); print('ok', id, flush=True)

def search(start, end):
    items = get(API + 'stac/v1/search', {'collections': ['landsat-c2-l2'], 'intersects': {'type': 'Point', 'coordinates': [103.82, 1.33]}, 'datetime': f'{start}T00:00:00Z/{end}T23:59:59Z', 'limit': 100,
        'query': {'eo:cloud_cover': {'lt': 40}, 'platform': {'in': ['landsat-5', 'landsat-8', 'landsat-9']}},  # 不用 landsat-7：2003 年后有条带缺失
        'sortby': [{'field': 'eo:cloud_cover', 'direction': 'asc'}]})['features']
    for i in items:
        if '_125059_' in i['id']: print(i['id'], '云量 %.0f%%' % i['properties']['eo:cloud_cover'])  # 125/059 这一景覆盖整个新加坡

if __name__ == '__main__':
    if len(sys.argv) == 3: sys.exit(search(*sys.argv[1:]))
    DATA.mkdir(exist_ok=True)
    (DATA / 'area.json').write_text(json.dumps(get(AREA)))
    ids = [i for v in json.loads((HERE / 'periods.json').read_text()).values() for i in v]; bad = 0
    with ThreadPoolExecutor(4) as ex:
        for i, f in [(i, ex.submit(fetch, i)) for i in ids]:
            if e := f.exception(): bad += 1; print('失败', i, str(e)[:120], file=sys.stderr)
    print(f'共 {len(ids)} 张，失败 {bad} 张' + ('，再运行一次即可续传' if bad else '')); sys.exit(bool(bad))
