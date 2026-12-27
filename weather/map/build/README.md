# 地图素材生成脚本

生成 `../` 下的 5 个 SVG 和小组件用的 `base.png`。

```bash
./fetch.sh   # 下载 OSM 和 URA 的原始数据到 data/（不入库，约 11 MB）
./build.sh   # 重新生成，几秒钟
```

`git diff` 只比得出文件变没变，改完要看图：

```bash
node render.mjs /tmp/mrt.png 853 479 2 ../base.svg ../mrt.svg
CLIP=380,200,120,90 node render.mjs /tmp/city.png 900 675 1 ../base.svg ../mrt.svg   # 只看市中心
```

| 文件 | 作用 |
|---|---|
| `geo.py` | 画布的经纬度范围、投影、SVG 路径 |
| `base.py` | 底图 |
| `mrt.py` | 整理地铁线路和车站 |
| `overlays.py` | 地铁、高速、地标、市镇 4 个叠加层，标注位置都在这里 |
| `fit.py` | 反推底图的经纬度范围，平时不用跑 |
| `render.mjs` | 用 Chrome 把 SVG 叠起来截图 |
| `reclamation/` | 博客里的填海动图，单独一套，见里面的 README |

注意：

- 改了 `geo.py` 的范围，`index.html` 的 `mapBounds` 和 `SG-Weather-Widget.js` 的 `MAP` 要一起改。
- OSM 会提前画出没开通的车站和没填完的陆地，更新后和 LTA 公告核对一下。
- 署名不能去掉：地图数据 © OpenStreetMap contributors（ODbL），规划区边界来自 URA / data.gov.sg。
