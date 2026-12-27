"""出图到 out/：动图 reclamation.gif、首末两期对比 compare.webp、按时期上色 by-period.webp。用法：python render.py [GIF 宽度 颜色数]"""
import json, pickle, sys, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
HERE = Path(__file__).parent; DATA = HERE / 'data'; OUTDIR = HERE / 'out'; OUTDIR.mkdir(exist_ok=True)
F = lambda s: ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', s, index=1)   # macOS 自带

def tag(im, xy, t, s):   # 半透明底的文字标签
    o = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o); b = d.textbbox(xy, t, font=F(s)); p = s * .4
    d.rounded_rectangle((b[0] - p, b[1] - p, b[2] + p, b[3] + p), s * .35, fill=(0, 0, 0, 170)); d.text(xy, t, font=F(s), fill='white')
    return Image.alpha_composite(im.convert('RGBA'), o).convert('RGB')

Y, wet, OUT, rgb = pickle.loads((DATA / 'ana.pkl').read_bytes()); first, final = Y[0], Y[-1]
core = nd.binary_erosion(~wet[1] & ~wet[-1] & OUT, iterations=4); water = wet[1] & ~OUT; fr = {}
mix = lambda s: np.dstack([s['red'], s['green'] * .86 + s['nir08'] * .14, s['green'] * .8 + s['red'] * .12])   # 1973 年没有蓝波段，统一用能凑出来的近似真彩色
ref = mix(rgb[Y[1]]); lo = np.percentile(ref[water], 3, axis=0) * .45; hi = np.percentile(ref[core], 99.3, axis=0) * 1.12
t0 = np.percentile(ref[water], 30, axis=0); t1 = np.percentile(ref[core], 96, axis=0)
for y in Y:   # 各期海面与陆地的亮度对齐，减少闪烁
    a = mix(rgb[y]); mss = y == first; s = np.percentile(a[water], 12 if mss else 30, axis=0); top = np.percentile(a[core], 90 if mss else 96, axis=0)
    a = (a - s) / (top - s) * (t1 - t0) + t0; fr[y] = Image.fromarray((np.clip((a - lo) / (hi - lo), 0, 1) ** .72 * 255).astype('uint8'))

# 动图：全部帧共用一个调色板，否则颜色会跳。默认 760 宽 96 色，小于 2 MB（博客的上传上限）
w, c = map(int, sys.argv[1:3]) if len(sys.argv) > 2 else (760, 96); k = w / 900; h = round(505 * k); G = []
A = json.loads((DATA / 'area.json').read_text())['result']['records'][0]; last = max(k for k in A if k.isdigit())
for y, im in fr.items():
    im = tag(im.resize((w, h), Image.LANCZOS), (round(20 * k), round(440 * k)), y, round(40 * k))
    G.append(tag(im, (round(150 * k), round(452 * k)), f'官方陆地面积 {A.get(y) or A[last]} 平方公里' + ('' if y in A else f'（{last} 年底）'), round(22 * k)))
pal = Image.new('RGB', (w, h * 3)); [pal.paste(G[i], (0, h * j)) for j, i in enumerate((0, 3, -1))]; pal = pal.quantize(c, method=Image.Quantize.MEDIANCUT)
Q = [g.quantize(palette=pal, dither=Image.Dither.NONE) for g in G]; f = OUTDIR / 'reclamation.gif'
Q[0].save(f, save_all=True, append_images=Q[1:], duration=[1800] + [900] * (len(Q) - 2) + [3000], loop=0, optimize=True); print(f.name, f.stat().st_size, '字节')

p = Image.new('RGB', (1400, 1590), 'white')
for i, y in enumerate((first, final)): p.paste(tag(fr[y].resize((1400, 786), Image.LANCZOS), (30, 30), y, 54), (0, i * 804))
p.save(OUTDIR / 'compare.webp', quality=86)

# 按变成陆地的时期上色，叠在底图上。C 的后几格与 L 对应；加了新时期要一起改这里的分组
Y, K, OUT, INL = pickle.loads((DATA / 'K.pkl').read_bytes()); assert len(Y) == 10, '时期数变了，先调整下面的分组和图例'
g = np.select([K == 0, K == 1, K <= 3, K <= 5, K <= 7, K <= 9], [0, 1, 2, 3, 4, 5], 6)
C = np.array([[255, 255, 255], [253, 212, 120], [250, 150, 70], [226, 74, 51], [165, 30, 100], [72, 30, 120], [176, 180, 186]], 'uint8')
L = ['1973 年已有的陆地', '1973–1990', '1990–2000', '2000–2009', '2009–2018', '2018–2026', '地图已画出，卫星上还是水']
b = np.array(Image.open(HERE.parent / 'data/base2x.png').convert('RGB')).astype(float); t = np.full(b.shape, 255.); t[OUT & ~INL] = C[g][OUT & ~INL]
im = Image.fromarray((b * t / 255).astype('uint8')); d = ImageDraw.Draw(im)
for x, y, s in ((60, 520, '大士'), (330, 770, '裕廊岛'), (905, 655, '滨海湾'), (1300, 505, '樟宜机场'), (1580, 250, '德光岛'), (938, 98, '实里达'), (985, 225, '榜鹅'), (560, 665, '巴西班让港'), (600, 875, '实马高岛'), (1040, 560, '东海岸')): d.text((x, y), s, font=F(27), fill='#333')
for i, s in enumerate(L):
    y = 640 + i * 42; d.rectangle((1230, y, 1264, y + 26), fill=tuple(int(v) for v in C[i]), outline='#888'); d.text((1280, y - 1), s, font=F(25), fill='#333')
im.save(OUTDIR / 'by-period.webp', quality=90)
