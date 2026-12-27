# 填海动图

用 Landsat 卫星影像做 1973–2026 年的新加坡填海动图，并推算每块地是哪一期填出来的。

先在上一级目录跑过 `./fetch.sh` 和 `./build.sh`（要用到今天的海岸线和底图），然后：

```bash
uv pip install --python ../.venv/bin/python rasterio
../.venv/bin/python sat.py      # 下载 58 张影像到 data/（约 900 MB、不到两分钟，不入库；中断了再跑一次会续传）
../.venv/bin/python analyze.py  # 去云、判断水陆，和官方面积对照
../.venv/bin/python render.py   # 出图到 out/
```

| 输出 | 内容 |
|---|---|
| `out/reclamation.gif` | 动图，默认 760 宽、96 色，小于 2 MB（博客的上传上限）。要大图：`render.py 900 160` |
| `out/compare.webp` | 首末两期对比 |
| `out/by-period.webp` | 按填海时期上色的地图 |

## 加一期新影像

1. `../.venv/bin/python sat.py 2028-01-01 2029-12-31` 列出这段时间云少的影像。
2. 挑 5–7 张，把 id 填进 `periods.json` 末尾，新的一期用年份作键。
3. 改 `render.py` 里 `by-period` 的分组、颜色和图例，再重跑上面三步。

## 注意

- 1973 年只有一张能用的影像，传感器也不同（MSS），水陆阈值是单独定的，换影像要重新定。
- 不用 Landsat 7 在 2003 年以后的影像，有条带缺失。
- 推算的填海面积和官方数字最多差约 6 km²，看趋势可以，别当精确值用。

数据来源：Landsat 影像由 USGS 提供（公有领域），经 Microsoft Planetary Computer 读取；历年陆地面积来自 data.gov.sg。
