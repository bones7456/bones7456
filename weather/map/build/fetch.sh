#!/bin/bash
# 下载生成地图所需的原始数据到 data/
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p data

osm() { # 文件名 查询语句；公共服务器有限流，失败时等一会儿再试
    local i
    for i in 1 2 3 4; do
        if curl -sf -m 60 -A 'sg-map-research/1.0' --data-urlencode "data=$2" -o "data/$1.tmp" https://overpass-api.de/api/interpreter; then
            mv "data/$1.tmp" "data/$1"; echo "ok  $1"; return
        fi
        sleep 10
    done
    echo "失败 $1" >&2; return 1
}

SG='[bbox:1.15,103.55,1.48,104.14]'
osm coast.json   '[out:json][timeout:50][bbox:1.13,103.53,1.50,104.16];way[natural=coastline];out geom;'
osm water.json   "[out:json][timeout:50]$SG;(way[natural=water];relation[natural=water];way[waterway=riverbank];);out geom;"
osm border.json  '[out:json][timeout:50];relation(536780);out geom;' # 新加坡国界
osm rail.json    "[out:json][timeout:50]$SG;(relation[route=subway];relation[route=light_rail];);out geom;"
osm stn.json     "[out:json][timeout:50]$SG;(nwr[railway=station];nwr[railway=construction][construction=station];nwr[\"construction:railway\"=station];);out center tags;"
osm railnew.json '[out:json][timeout:35][bbox:1.305,103.935,1.345,103.975];(way[railway=subway];way[railway=construction];);out geom;' # TEL5 / DTL3e
osm moto.json    '[out:json][timeout:50][bbox:1.20,103.60,1.48,104.05];way[highway=motorway];out geom;'

# 市镇：URA 2025 总规的规划区边界（不含海域）
url=$(curl -sf -m 20 https://api-open.data.gov.sg/v1/public/api/datasets/d_2cc750190544007400b2cfd5d7f53209/poll-download | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["url"])')
curl -sf -m 60 -o data/planning-area.geojson "$url"; echo 'ok  planning-area.geojson'
