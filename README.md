# SkyMind (Solo + Swarm)

Ankara Universitesi Yazilim Muhendisligi bitirme projesi. Dogal dil komutunu guvenli ucus planina ceviren,
yapay zekayi **yer istasyonunda** (Jetson Orin Nano + yer PC) calistiran, IHA'lari hafif tutan yazilim cekirdegi.

## Yapi
| Klasor | Icerik |
|---|---|
| `skymind/schema.py` | Gorev JSON semasi, zorunlu alanlar, eksik bilgi sorulari |
| `skymind/rules/` | Deterministik kural motoru (varsayilan reddet) |
| `skymind/planner/` | Bicerdover kapsama rotasi, ucus suresi tahmini |
| `skymind/geo/` | Koordinat donusumleri (piksel -> GPS buraya eklenecek) |
| `skymind/vision/` | RDD2022 hatti, YOLO/segmentasyon, tekillestirme |
| `skymind/dashboard/` | Leaflet/Cesium + PostGIS |
| `skymind/sim/` | SITL/Gazebo + MAVSDK |

## Calistirma
```
pip install -e ".[dev]"
pytest
```

## Durum
Bkz. `docs/ROADMAP.md`.
