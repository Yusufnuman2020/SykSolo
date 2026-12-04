# Yazılım yol haritası

## Yazıldı (birim testli; gerçek ortamda doğrulanmadı)
- [x] Depo, paket iskeleti, `pip install -e .`
- [x] Görev şeması + kural motoru
- [x] Biçerdöver rota + süre tahmini
- [~] LLM katmanı (Ollama arka ucu, şema doğrulama, yeniden üretim, eksik bilgi sorusu) — *gerçek Ollama ile denenmedi*
- [~] Pipeline + CLI, QGC `.plan` çıktısı
- [x] Piksel → GPS, Kalman + Hungarian tekilleştirme
- [x] Yol kesimleme, PCI-benzeri skor, GeoJSON, temel dashboard
- [x] RDD2022 → YOLO dönüştürücü
- [x] Sürü: alan bölme, kesim dağıtımı, yeniden atama, irtifa katmanları

## Sıradaki (öncelik sırasıyla)
1. [ ] Gerçek Ollama ile LLM katmanını dene; 10–20 komutluk Türkçe değerlendirme seti (doğru plan / tehlikeli komut yakalama / doğru soru oranı)
2. [ ] SITL + Gazebo kur (`docs/SITL.md`), `executor.py`'yi çalıştır, planlanan/gerçekleşen rota sapmasını ölç
3. [ ] RDD2022 indir, YOLO eğit (GPU), mAP raporla; yol segmentasyon modeli (U-Net/SegFormer)
4. [ ] Yol maskesi → iskeletleştirme → merkez çizgisi → yol takip rotası
5. [ ] Skor ağırlıklarını elle etiketli örneklerle kalibre et
6. [ ] ORCA hız düzeltmesi (3 İHA SITL)
7. [ ] PostGIS + canlı dashboard (WebSocket), AI özet raporu (LLM)
8. [ ] OpenDroneMap/COLMAP hattı (açık örnek veriyle)
9. [ ] Donanım gelince: TensorRT, Pi Zero 2 W (GStreamer, mavlink-router, chrony), WiFi menzil testi
10. [ ] Rapor bölümleri: Literatür (2), Bulgular (4), Gelecek Çalışmalar (6)

## Altyapı notları (geliştirme ortamı)
- PostGIS testi: `SKYMIND_DB_URL=postgresql://kullanici:parola@localhost/skymind pytest` (yoksa atlanır)
- Dashboard tarayıcı testi: Playwright + Chromium gerekir (yoksa atlanır)
- ArduPilot SITL derlemesi 1 çekirdekte ~12 dk; `timeout` ile kesilirse waf önbelleği kaybolur, ayrı oturumda çalıştırın
