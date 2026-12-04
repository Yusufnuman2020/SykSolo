# SkyMind — Solo & Swarm

**Doğal dille komut verilen, yapay zekâsı yer istasyonunda çalışan akıllı keşif İHA sistemi.**
Ankara Üniversitesi Mühendislik Fakültesi · Yazılım Mühendisliği · Bitirme Projesi (YMH401, PROJE-08)

> Operatör "şu alanı haritala, sıcak cisimleri bul, yolların kalitesini kontrol et" der. Yazılım bunu güvenli bir uçuş planına
> çevirir, simülasyonda gösterir, onaydan sonra İHA(lar) alanı tarar; canlılar, yapı çatlakları ve yol hasarları canlı haritada görünür.

| | **SkyMind Solo** (Proje A) | **SkyMind Swarm** (Proje B) |
|---|---|---|
| İHA sayısı | 1 | 3 (1 lider + 2 görev İHA'sı) |
| Yapay zekâ bilgisayarı | 1 × Jetson Orin Nano (**yer istasyonunda**) | aynı, tek Jetson |
| İHA üstü bilgisayar | Raspberry Pi Zero 2 W | 3 × Raspberry Pi Zero 2 W |
| Fark | Tek İHA görevleri sırayla yapar | Alan/yol kesimleri 3 İHA'ya bölünür, paralel çalışır |
| Ekstra | Görevi batarya süresine sığdıran planlama | Alan bölüştürme, merkezi çarpışma önleme, tekilleştirme, yeniden atama |

İki proje **aynı yazılım çekirdeğini** kullanır; fark uçan platformların sayısıdır.

## Temel mimari karar: yapay zekâ yerde, İHA hafif

Jetson İHA'ya takılmaz, yer istasyonunda durur. İHA'lar hafif kalır (uçuş ≈ 12–18 dk, tahmini); görüntü ve telemetri yere akar,
kararlar yerde verilir, rota uçuş kontrolcüsüne **waypoint listesi** olarak yüklenir. Bağlantı kopsa bile ArduPilot failsafe (RTL veya görevi sürdür) devrededir.

```mermaid
flowchart LR
  subgraph UAV["İHA (×1 veya ×3)"]
    FC["Uçuş kontrolcüsü<br/>ArduPilot"] --- PI["Raspberry Pi Zero 2 W<br/>kamera akışı · geo-etiketli kayıt"]
  end
  subgraph GS["Yer istasyonu"]
    LLM["LLM + kural motoru<br/>(yer PC, GPU)"] --> SITL["SITL / Gazebo önizleme"]
    JET["Jetson Orin Nano<br/>TensorRT: tespit · segmentasyon"] --> DB[("PostGIS")] --> DASH["Dashboard<br/>Leaflet / Cesium"]
    PHOTO["OpenDroneMap / COLMAP<br/>3B harita"] --> DASH
  end
  PI -- "5 GHz WiFi: video + görüntü" --> JET
  FC <-- "SiK radyo: MAVLink komut, telemetri, acil durdurma" --> LLM
  LLM -- "waypoint listesi (MAVSDK)" --> FC
```

## Özellikler

1. **Doğal dil görev planlama** — Komut JSON şemasına çevrilir; eksik bilgide varsayım yapılmaz, soru sorulur.
2. **Kural motoru ("varsayılan reddet")** — İrtifa, hız, rüzgâr, batarya, geofence, yasak bölge; LLM çıktısına doğrudan güvenilmez.
3. **Biçerdöver (boustrophedon) kapsama rotası** — Kamera görüş alanı + örtüşmeden şerit aralığı ve süre tahmini.
4. **Pilotlu işaretle-incele** — FPV'de işaretlenen nokta piksel → GPS ile koordinata çevrilir; İHA otonom gidip inceler.
5. **Canlı tespit** — Termal + RGB, Kalman + Hungarian ile tekilleştirme (aynı hayvan iki kez sayılmaz).
6. **3B haritalama ve yapı denetimi** — Fotogrametri, çatlak segmentasyonu, 3B model üzerinde işaretleme.
7. **Otonom yol kalitesi kontrolü** — Yolları kendisi bulur, 10 m'lik kesimleri 0–100 skorlar; 4 sınıf: iyi / orta / onarım önerilir / acil onarım.
8. **Sürü (yalnızca B)** — Alan bölüştürme, yeniden atama, irtifa katmanlı merkezi çarpışma önleme.

## Proje durumu

Gerçek donanım henüz yok; yazılım simülasyon/PC üzerinde geliştiriliyor. Aşağıdaki "Test" sütunu **otomatik birim testiyle** doğrulanmış olmayı belirtir,
gerçek uçuşta doğrulanmış anlamına **gelmez**.

| Modül | Konum | Durum | Test |
|---|---|---|---|
| Görev şeması + eksik bilgi soruları | `skymind/schema.py` | ✅ | ✅ |
| Kural motoru | `skymind/rules/` | ✅ | ✅ |
| Biçerdöver rota + süre tahmini | `skymind/planner/` | ✅ | ✅ |
| LLM katmanı (şema doğrulama, yeniden üretim) | `skymind/llm/` | ✅ Ollama ile **denenmedi** | ✅ (sahte arka uçla) |
| Uçtan uca hat (komut → plan → kural) + CLI | `skymind/pipeline.py`, `cli.py` | ✅ | ✅ |
| QGC `.plan` / MAVLink görev çıktısı | `skymind/mission/export.py` | ✅ | ✅ |
| MAVSDK yükleyici | `skymind/mission/executor.py` | ⚠️ yazıldı, SITL'de **çalıştırılmadı** | ❌ |
| Piksel → GPS | `skymind/geo/projection.py` | ✅ düz zemin varsayımı | ✅ |
| Tekilleştirme (Kalman + Hungarian) | `skymind/vision/tracker.py` | ✅ | ✅ |
| Yol kesimleme + PCI-benzeri skor + GeoJSON | `skymind/vision/road_scoring.py` | ✅ ağırlıklar kalibre **edilmedi** | ✅ |
| RDD2022 → YOLO dönüştürücü | `skymind/vision/rdd2022.py` | ✅ | ✅ |
| Sürü: alan bölme, kesim dağıtımı, yeniden atama | `skymind/swarm/` | ✅ | ✅ |
| Dashboard (Leaflet, yol katmanı) | `skymind/dashboard/static/` | ✅ temel | elle |
| YOLO / segmentasyon **model eğitimi** | — | ⏳ GPU + veri seti gerekli | — |
| Yol maskesi → merkez çizgisi (iskeletleştirme) | — | ⏳ | — |
| Fotogrametri hattı (ODM/COLMAP) | — | ⏳ | — |
| TensorRT, Pi tarafı (GStreamer, mavlink-router, chrony) | — | ⏳ donanım gerekli | — |
| ORCA çarpışma önleme | — | ⏳ (şimdilik yalnızca irtifa katmanları) | — |

Ayrıntılı iş listesi: [`docs/ROADMAP.md`](docs/ROADMAP.md) · SITL kurulumu: [`docs/SITL.md`](docs/SITL.md)

## Hızlı başlangıç

```bash
git clone https://github.com/Yusufnuman2020/SykSolo.git && cd SykSolo
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                   # tüm birim testleri

python examples/demo_end_to_end.py       # Ollama'sız demo: plan + QGC .plan + yol skoru GeoJSON
```

**Komut satırı** (yerel Ollama gerekir: `ollama pull qwen2.5:7b`):
```bash
python -m skymind.cli "Şu alanı 20 metreden haritala" --home 39.9 32.85 --out gorev.plan
python -m skymind.cli "..." --json-file plan.json    # LLM yerine hazır JSON (Ollama'sız deneme)
```
Çıktı durumları: `ok` · `needs_info` (soru sorar) · `rejected` (kural ihlali) · `invalid` (LLM geçerli JSON üretemedi).

**Dashboard:**
```bash
cd skymind/dashboard/static && python -m http.server 8000
# http://localhost:8000/?data=roads.geojson
```

## Dizin yapısı

```
skymind/
  schema.py         görev JSON şeması
  rules/            deterministik kural motoru
  planner/          biçerdöver kapsama rotası
  llm/              Ollama / sahte arka uç, şema doğrulamalı ayrıştırıcı
  pipeline.py       komut → plan → kural hattı
  mission/          QGC/MAVLink çıktısı, MAVSDK yükleyici
  geo/              yerel düzlem dönüşümü, piksel → GPS
  vision/           tekilleştirme, yol skoru, RDD2022 dönüştürücü
  swarm/            alan bölme, kesim dağıtımı, yeniden atama
  dashboard/static/ Leaflet arayüzü
tests/  examples/  docs/
```

## Güvenlik ve yasal çerçeve

- Geofence, RC ile acil müdahale, düşük bataryada otomatik RTL, bağlantı kaybında failsafe.
- Test sırası: simülasyon → bench → kısa uçuş → tam görev. Swarm: simülasyonda 3 İHA → sahada 1 → 2 → 3 İHA.
- SHGM uçuş izni; testler kampüs veya izinli kapalı alanda.
- KVKK: insan/plaka görüntüleri saklanmaz veya bulanıklaştırılır; yalnızca sayım tutulur.
- Yol kontrolü **resmî muayene değil**, ön eleme aracıdır; çıktı elle etiketli kesimlerle karşılaştırılır. İnce kılcal çatlaklar bu çözünürlükte (0,4–0,6 cm/piksel) görünmez.

## Bilinen sınırlamalar

- Yer istasyonu tek arıza noktasıdır (arızada tüm İHA'lar RTL). Dağıtık lider seçimi **bilinçli olarak yoktur**.
- Piksel → GPS düz zemin varsayar; yükseklik modeli düzeltmesi ileri aşamadır.
- Kamera parametreleri (66° × 41° görüş alanı) varsayımdır; gerçek kamerayla güncellenmelidir.
- Yol skoru ağırlıkları ve eşikleri başlangıç değerleridir.

## Ekip

Taha Furkan Tosun · Yusuf Numan Esen · Mehmet Cem Çatalbaş

## Kaynaklar

1. D. Arya vd., "RDD2022: A multinational image dataset for automatic Road Damage Detection," *Geoscience Data Journal*, 2022.
2. ASTM International, "ASTM D6433-20: Standard Practice for Roads and Parking Lots Pavement Condition Index Surveys," 2020.
