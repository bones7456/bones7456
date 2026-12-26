#!/bin/bash
# 用 data/ 里的数据重新生成 ../*.svg 和 ../base.png（需要 uv；导出 PNG 需要 node 和 macOS 上的 Chrome）
set -euo pipefail
cd "$(dirname "$0")"
[ -d .venv ] || { uv venv -q --python 3.12 .venv; uv pip install -q --python .venv/bin/python numpy scipy pillow shapely; }
py=.venv/bin/python
$py base.py
$py mrt.py
$py overlays.py
# 小组件用的 PNG：2 倍分辨率，减到 48 色
node render.mjs data/base2x.png 853 479 2 ../base.svg
$py -c "from PIL import Image; Image.open('data/base2x.png').convert('RGB').quantize(48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save('../base.png', optimize=True)"
ls -l ../*.svg ../base.png
