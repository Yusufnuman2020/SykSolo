# Proje durumu (madde madde)

Bu dosya `python tools/status.py` ile üretilir; maddeleri `tools/status.py` içinde güncelleyin.

**Puanlama:** ✅ tamamlandı ve doğrulandı = 1 · 🟡 kod yazıldı, gerçek ortamda doğrulanmadı = 0,5 · ⬜ yapılmadı = 0.
*Doğrulandı* = ilgili gerçek ortamda çalıştırıldı (Ollama, SITL, gerçek veri seti, donanım) veya saf matematik/mantık modüllerinde birim testle doğrulandı.

**Genel ilerleme: ≈ %25**

## Doğal dil görev planlama — %50 (ağırlık %8)

| | Madde | Not |
|---|---|---|
| ✅ | Görev JSON şeması |  |
| ✅ | Kural motoru (irtifa, hız, rüzgâr, batarya, geofence, yasak bölge) | birim testli |
| 🟡 | LLM ayrıştırıcı: şema doğrulama, yeniden üretim, soru sorma | yalnızca sahte arka uçla; gerçek Ollama yok |
| ⬜ | Türkçe değerlendirme seti + metrikler (doğru plan, tehlikeli komut yakalama) |  |
| ⬜ | Operatör onayı + simülasyon önizleme |  |

## Rota ve uçuş yürütme — %62 (ağırlık %10)

| | Madde | Not |
|---|---|---|
| ✅ | Biçerdöver rota + süre tahmini | kamera parametreleri varsayım |
| 🟡 | QGC .plan / MAVLink görev çıktısı | QGC'de açılıp denenmedi |
| ✅ | MAVSDK ile görevi uçuş kontrolcüsüne/SITL'e yükleme | SITL'de uçtan uca (komut→plan→kural→yükleme→uçuş→RTL); gerçek donanımda denenmedi |
| ✅ | ArduPilot SITL kurulumu (Copter-4.5.7) | derlendi ve çalıştırıldı: docs/SITL.md |
| ⬜ | Gazebo görsel simülasyon ortamı | kurulmadı |
| ✅ | SITL'de failsafe / RTL / geofence doğrulaması | geofence, bağlantı kaybı, düşük batarya, görev sonu RTL; tek koşu, SITL; gerçek donanımda denenmedi |
| 🟡 | Planlanan / gerçekleşen rota sapması ölçümü | tek küçük görev (6 wp, 122 m), rüzgârsız SITL: maks 1,5 m, ort. 0,13 m |
| ⬜ | Duraklat / iptal / acil komut akışı |  |

## Piksel → GPS ve işaretle-incele — %17 (ağırlık %7)

| | Madde | Not |
|---|---|---|
| ✅ | Piksel → GPS dönüşümü (düz zemin) | birim testli; gerçek kamerayla denenmedi |
| ⬜ | Kamera kalibrasyonu + gerçek veriyle hata (m) ölçümü |  |
| ⬜ | Video–telemetri zaman senkronu (chrony) |  |
| ⬜ | İşaretleme arayüzü (FPV görüntüsünde tıklama) |  |
| ⬜ | GUIDED modda hedefe gidip 360° inceleme akışı |  |
| ⬜ | Yükseklik modeli düzeltmesi (bonus) |  |

## Canlı tespit + tekilleştirme — %12 (ağırlık %10)

| | Madde | Not |
|---|---|---|
| ✅ | Tekilleştirme (Kalman + Hungarian) | yalnızca sentetik verilerle |
| ⬜ | Tespit modeli eğitimi (insan / hayvan / araç) | GPU + veri gerekli |
| ⬜ | Termal aday bölge + RGB sınıflandırma |  |
| ⬜ | Termal–RGB hizalama (homografi) |  |
| ⬜ | Video akışı alımı (Pi → Jetson) |  |
| ⬜ | TensorRT dönüşümü + akış başına fps ölçümü | Jetson gerekli |
| ⬜ | LLM ile özet rapor |  |
| ⬜ | Precision / recall / mAP metrikleri |  |

## Otonom yol kalitesi kontrolü — %22 (ağırlık %14)

| | Madde | Not |
|---|---|---|
| ✅ | Yol merkez çizgisini 10 m kesimlere bölme | birim testli |
| 🟡 | Hasar → kesim eşleme, 0–100 skor, 4 sınıf, GeoJSON | sentetik hasar; ağırlıklar kalibre edilmedi |
| 🟡 | RDD2022 → YOLO dönüştürücü | yalnızca 1 sentetik XML ile; gerçek veri denenmedi |
| ⬜ | RDD2022 indirme + YOLO eğitimi + mAP | GPU gerekli |
| ⬜ | Yol segmentasyon modeli (U-Net / SegFormer) |  |
| ⬜ | Maske → iskeletleştirme → merkez çizgisi |  |
| ⬜ | Merkez çizgisi → yol takip rotası |  |
| ⬜ | Keşif uçuşu + alçak irtifa uçuş akışı |  |
| ⬜ | Skor kalibrasyonu (elle etiketli kesimler) + doğruluk |  |

## 3B harita + yapı denetimi — %0 (ağırlık %10)

| | Madde | Not |
|---|---|---|
| ⬜ | Geoetiketli görüntü kaydı (Pi) |  |
| ⬜ | OpenDroneMap / COLMAP hattı |  |
| ⬜ | GCP ile RMSE ölçümü |  |
| ⬜ | Çatlak segmentasyon modeli |  |
| ⬜ | Çatlakları 3B modele işleme |  |

## Dashboard + veri — %33 (ağırlık %6)

| | Madde | Not |
|---|---|---|
| ✅ | Leaflet yol katmanı sayfası | headless Chromium testi geçti; örnek veriyle, yerel Leaflet; OSM fayansı internet ister |
| ✅ | PostGIS veri tabanı (şema, yol/tespit kaydı, mekânsal sorgu) | gerçek PostgreSQL 16 + PostGIS 3.4 ile 2 test; canlı akışa bağlı değil |
| ⬜ | Canlı konum / tespit akışı |  |
| ⬜ | 3B model görüntüleyici (Cesium) |  |
| ⬜ | Görev durumu paneli |  |
| ⬜ | AI özet raporunun gösterimi |  |

## Donanım entegrasyonu — %0 (ağırlık %15)

| | Madde | Not |
|---|---|---|
| ⬜ | Donanımın temini | bildiğim kadarıyla henüz yok |
| ⬜ | İHA montajı + ArduPilot kurulumu + ilk uçuş |  |
| ⬜ | Pi Zero 2 W: GStreamer akışı, mavlink-router, chrony |  |
| ⬜ | 5 GHz WiFi menzil / bant genişliği testi |  |
| ⬜ | Jetson: JetPack + TensorRT |  |
| ⬜ | SiK telemetri + acil durdurma testi |  |
| ⬜ | Termal kamera (Lepton) entegrasyonu |  |
| ⬜ | FPV zinciri (goggles, yakalama kartı) |  |

## Sürü (yalnızca Proje B) — %50 (ağırlık %8)

| | Madde | Not |
|---|---|---|
| ✅ | Alan bölme (eşit alanlı şeritler) | birim testli |
| ✅ | Sürü kapsama planlayıcı (şerit + irtifa katmanı) | birim testli; tahmini süreler, uçuşta ölçülmedi |
| 🟡 | Kesim dağıtımı + batarya bütçesi | basit sezgisel; yalnızca oyuncak örnekler |
| 🟡 | Arıza / batarya sonrası yeniden atama | basit sezgisel; yalnızca oyuncak örnekler |
| ✅ | ORCA çarpışma önleme | birim testli + 2 SITL İHA'sıyla kafa kafaya (0,06 m → 8,0 m); simetrik ≥4 ajanda kilitlenir: docs/SWARM.md |
| ⬜ | 3 İHA ile SITL |  |
| ⬜ | Bağlantı kaybı davranış doğrulaması |  |
| ⬜ | Adaptif yeniden planlama (bonus) |  |
| 🟡 | Sürü metrikleri (1 vs 3 İHA kapsama süresi) | planlayıcı tahmini: 3 İHA ile ×2,55 (638→251 s); SITL/uçuşta ölçülmedi |

## Test ve doğrulama — %20 (ağırlık %7)

| | Madde | Not |
|---|---|---|
| ✅ | Birim testleri | çoğu ortam gerektirmez; PostGIS/Chromium/SITL testleri ilgili ortamla |
| ⬜ | CI (otomatik test çalıştırma) |  |
| ⬜ | Metrik ölçümleri (rapor Çizelge 3.4 ve 3.9) |  |
| ⬜ | Kademeli saha testleri |  |
| ⬜ | SHGM izni + test alanı |  |

## Rapor (ekip tarafından yazılıyor) — %30 (ağırlık %5)

| | Madde | Not |
|---|---|---|
| ✅ | Öneri raporu: giriş, yöntem, ekipman, riskler | Versiyon 1.1 |
| ⬜ | Literatür taraması | şablonda yer tutucu |
| ⬜ | Bulgular | deney yapılınca |
| ⬜ | Çalışma takvimi | Versiyon 1.1'de belgeden çıkarılmış |
| 🟡 | Sonuç / gelecek çalışmalar (nihai) | taslak |
