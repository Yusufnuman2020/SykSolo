"""Proje ilerleme tablosu. Maddeleri asagida guncelleyip `python tools/status.py` calistirin;
docs/STATUS.md ve README.md icindeki durum blogu yeniden uretilir.

Puanlama:  done = 1,0 (tamamlandi ve dogrulandi)   partial = 0,5 (kod yazildi, gercek ortamda DOGRULANMADI)   todo = 0
'Dogrulandi' = ilgili gercek ortamda calistirildi (Ollama, SITL, gercek veri seti, donanim) ya da, saf matematik/mantik
modullerinde, birim testle dogrulandi. Agirliklar tahmini emek payidir (toplam 100) ve ekip tarafindan degistirilebilir."""
from __future__ import annotations
import re
from pathlib import Path

SCORE = {"done": 1.0, "partial": 0.5, "todo": 0.0}
ICON = {"done": "✅", "partial": "🟡", "todo": "⬜"}

PACKAGES = [
    ("Doğal dil görev planlama", 8, [
        ("Görev JSON şeması", "done", ""),
        ("Kural motoru (irtifa, hız, rüzgâr, batarya, geofence, yasak bölge)", "done", "birim testli"),
        ("LLM ayrıştırıcı: şema doğrulama, yeniden üretim, soru sorma", "partial", "yalnızca sahte arka uçla; gerçek Ollama yok"),
        ("Türkçe değerlendirme seti + metrikler (doğru plan, tehlikeli komut yakalama)", "todo", ""),
        ("Operatör onayı + simülasyon önizleme", "todo", ""),
    ]),
    ("Rota ve uçuş yürütme", 10, [
        ("Biçerdöver rota + süre tahmini", "done", "kamera parametreleri varsayım"),
        ("QGC .plan / MAVLink görev çıktısı", "partial", "QGC'de açılıp denenmedi"),
        ("MAVSDK ile görevi uçuş kontrolcüsüne/SITL'e yükleme", "done", "SITL'de uçtan uca (komut→plan→kural→yükleme→uçuş→RTL); gerçek donanımda denenmedi"),
        ("ArduPilot SITL kurulumu (Copter-4.5.7)", "done", "derlendi ve çalıştırıldı: docs/SITL.md"),
        ("Gazebo görsel simülasyon ortamı", "todo", "kurulmadı"),
        ("SITL'de failsafe / RTL / geofence doğrulaması", "done", "geofence, bağlantı kaybı, düşük batarya, görev sonu RTL; tek koşu, SITL; gerçek donanımda denenmedi"),
        ("Planlanan / gerçekleşen rota sapması ölçümü", "partial", "tek küçük görev (6 wp, 122 m), rüzgârsız SITL: maks 1,5 m, ort. 0,13 m"),
        ("Duraklat / iptal / acil komut akışı", "todo", ""),
    ]),
    ("Piksel → GPS ve işaretle-incele", 7, [
        ("Piksel → GPS dönüşümü (düz zemin)", "done", "birim testli; gerçek kamerayla denenmedi"),
        ("Kamera kalibrasyonu + gerçek veriyle hata (m) ölçümü", "todo", ""),
        ("Video–telemetri zaman senkronu (chrony)", "todo", ""),
        ("İşaretleme arayüzü (FPV görüntüsünde tıklama)", "todo", ""),
        ("GUIDED modda hedefe gidip 360° inceleme akışı", "todo", ""),
        ("Yükseklik modeli düzeltmesi (bonus)", "todo", ""),
    ]),
    ("Canlı tespit + tekilleştirme", 10, [
        ("Tekilleştirme (Kalman + Hungarian)", "done", "yalnızca sentetik verilerle"),
        ("Tespit modeli eğitimi (insan / hayvan / araç)", "todo", "GPU + veri gerekli"),
        ("Termal aday bölge + RGB sınıflandırma", "todo", ""),
        ("Termal–RGB hizalama (homografi)", "todo", ""),
        ("Video akışı alımı (Pi → Jetson)", "todo", ""),
        ("TensorRT dönüşümü + akış başına fps ölçümü", "todo", "Jetson gerekli"),
        ("LLM ile özet rapor", "todo", ""),
        ("Precision / recall / mAP metrikleri", "todo", ""),
    ]),
    ("Otonom yol kalitesi kontrolü", 14, [
        ("Yol merkez çizgisini 10 m kesimlere bölme", "done", "birim testli"),
        ("Hasar → kesim eşleme, 0–100 skor, 4 sınıf, GeoJSON", "partial", "sentetik hasar; ağırlıklar kalibre edilmedi"),
        ("RDD2022 → YOLO dönüştürücü", "partial", "yalnızca 1 sentetik XML ile; gerçek veri denenmedi"),
        ("RDD2022 indirme + YOLO eğitimi + mAP", "todo", "GPU gerekli"),
        ("Yol segmentasyon modeli (U-Net / SegFormer)", "todo", ""),
        ("Maske → iskeletleştirme → merkez çizgisi", "todo", ""),
        ("Merkez çizgisi → yol takip rotası", "todo", ""),
        ("Keşif uçuşu + alçak irtifa uçuş akışı", "todo", ""),
        ("Skor kalibrasyonu (elle etiketli kesimler) + doğruluk", "todo", ""),
    ]),
    ("3B harita + yapı denetimi", 10, [
        ("Geoetiketli görüntü kaydı (Pi)", "todo", ""),
        ("OpenDroneMap / COLMAP hattı", "todo", ""),
        ("GCP ile RMSE ölçümü", "todo", ""),
        ("Çatlak segmentasyon modeli", "todo", ""),
        ("Çatlakları 3B modele işleme", "todo", ""),
    ]),
    ("Dashboard + veri", 6, [
        ("Leaflet yol katmanı sayfası", "done", "headless Chromium testi geçti; örnek veriyle, yerel Leaflet; OSM fayansı internet ister"),
        ("PostGIS veri tabanı (şema, yol/tespit kaydı, mekânsal sorgu)", "done", "gerçek PostgreSQL 16 + PostGIS 3.4 ile 2 test; canlı akışa bağlı değil"),
        ("Canlı konum / tespit akışı", "todo", ""),
        ("3B model görüntüleyici (Cesium)", "todo", ""),
        ("Görev durumu paneli", "todo", ""),
        ("AI özet raporunun gösterimi", "todo", ""),
    ]),
    ("Donanım entegrasyonu", 15, [
        ("Donanımın temini", "todo", "bildiğim kadarıyla henüz yok"),
        ("İHA montajı + ArduPilot kurulumu + ilk uçuş", "todo", ""),
        ("Pi Zero 2 W: GStreamer akışı, mavlink-router, chrony", "todo", ""),
        ("5 GHz WiFi menzil / bant genişliği testi", "todo", ""),
        ("Jetson: JetPack + TensorRT", "todo", ""),
        ("SiK telemetri + acil durdurma testi", "todo", ""),
        ("Termal kamera (Lepton) entegrasyonu", "todo", ""),
        ("FPV zinciri (goggles, yakalama kartı)", "todo", ""),
    ]),
    ("Sürü (yalnızca Proje B)", 8, [
        ("Alan bölme (eşit alanlı şeritler)", "done", "birim testli"),
        ("Sürü kapsama planlayıcı (şerit + irtifa katmanı)", "done", "birim testli; tahmini süreler, uçuşta ölçülmedi"),
        ("Kesim dağıtımı + batarya bütçesi", "partial", "basit sezgisel; yalnızca oyuncak örnekler"),
        ("Arıza / batarya sonrası yeniden atama", "partial", "basit sezgisel; yalnızca oyuncak örnekler"),
        ("ORCA çarpışma önleme", "done", "birim testli + 2 SITL İHA'sıyla kafa kafaya (0,06 m → 8,0 m); simetrik ≥4 ajanda kilitlenir: docs/SWARM.md"),
        ("3 İHA ile SITL", "todo", ""),
        ("Bağlantı kaybı davranış doğrulaması", "todo", ""),
        ("Adaptif yeniden planlama (bonus)", "todo", ""),
        ("Sürü metrikleri (1 vs 3 İHA kapsama süresi)", "partial", "planlayıcı tahmini: 3 İHA ile ×2,55 (638→251 s); SITL/uçuşta ölçülmedi"),
    ]),
    ("Test ve doğrulama", 7, [
        ("Birim testleri", "done", "çoğu ortam gerektirmez; PostGIS/Chromium/SITL testleri ilgili ortamla"),
        ("CI (otomatik test çalıştırma)", "todo", ""),
        ("Metrik ölçümleri (rapor Çizelge 3.4 ve 3.9)", "todo", ""),
        ("Kademeli saha testleri", "todo", ""),
        ("SHGM izni + test alanı", "todo", ""),
    ]),
    ("Rapor (ekip tarafından yazılıyor)", 5, [
        ("Öneri raporu: giriş, yöntem, ekipman, riskler", "done", "Versiyon 1.1"),
        ("Literatür taraması", "todo", "şablonda yer tutucu"),
        ("Bulgular", "todo", "deney yapılınca"),
        ("Çalışma takvimi", "todo", "Versiyon 1.1'de belgeden çıkarılmış"),
        ("Sonuç / gelecek çalışmalar (nihai)", "partial", "taslak"),
    ]),
]

assert sum(w for _, w, _ in PACKAGES) == 100


def pct(items) -> float:
    return 100 * sum(SCORE[s] for _, s, _ in items) / len(items)


def overall() -> float:
    return sum(w * pct(items) / 100 for _, w, items in PACKAGES)


def counts() -> dict[str, int]:
    c = {"done": 0, "partial": 0, "todo": 0}
    for _, _, items in PACKAGES:
        for _, s, _ in items:
            c[s] += 1
    return c


def bar(p: float, n: int = 10) -> str:
    k = round(p / 100 * n)
    return "█" * k + "░" * (n - k)


def summary_block() -> str:
    c, tot = counts(), sum(counts().values())
    L = [
        "## ⚠️ Gerçek durum (erken aşama)",
        "",
        f"**Genel ilerleme: ≈ %{overall():.0f}** (ağırlıklı tahmin). **Gerçek donanımda, gerçek LLM ile veya eğitilmiş modelle doğrulanmış madde sayısı: 0.**",
        "",
        "Depoda şu an: PC'de çalışan, birim testli yazılım çekirdeği; **ArduPilot SITL'de uçtan uca uçuşu doğrulanmış** görev hattı "
        "(komut → plan → kural → MAVSDK → uçuş → RTL, geofence / bağlantı kaybı / düşük batarya emniyetleri); gerçek PostGIS ve gerçek tarayıcı testleri. "
        "**Yok:** gerçek uçuş, gerçek LLM (Ollama) denemesi, model eğitimi, donanım entegrasyonu.",
        "",
        "✅ yalnızca *tamamlanıp doğrulanmış* işleri gösterir; doğrulama birim testle veya **simülasyonda (SITL)** yapılmıştır, gerçek uçuşta değil.",
        "",
        f"✅ tamamlandı: **{c['done']}** · 🟡 yazıldı ama gerçek ortamda doğrulanmadı: **{c['partial']}** · ⬜ yapılmadı: **{c['todo']}** (toplam {tot} madde)",
        "",
        "| İş paketi | Ağırlık | İlerleme | |",
        "|---|---:|---:|---|",
    ]
    for name, w, items in PACKAGES:
        p = pct(items)
        L.append(f"| {name} | %{w} | %{p:.0f} | `{bar(p)}` |")
    L += ["", f"Madde madde liste, notlar ve puanlama kuralı: [`docs/STATUS.md`](docs/STATUS.md). "
          "Yüzdeler `tools/status.py` ile üretilir; ağırlıklar tahmini emek payıdır ve ekip tarafından değiştirilebilir.", ""]
    return "\n".join(L)


def status_md() -> str:
    L = ["# Proje durumu (madde madde)", "",
         "Bu dosya `python tools/status.py` ile üretilir; maddeleri `tools/status.py` içinde güncelleyin.", "",
         "**Puanlama:** ✅ tamamlandı ve doğrulandı = 1 · 🟡 kod yazıldı, gerçek ortamda doğrulanmadı = 0,5 · ⬜ yapılmadı = 0.",
         "*Doğrulandı* = ilgili gerçek ortamda çalıştırıldı (Ollama, SITL, gerçek veri seti, donanım) veya saf matematik/mantık modüllerinde birim testle doğrulandı.", "",
         f"**Genel ilerleme: ≈ %{overall():.0f}**", ""]
    for name, w, items in PACKAGES:
        L += [f"## {name} — %{pct(items):.0f} (ağırlık %{w})", "", "| | Madde | Not |", "|---|---|---|"]
        L += [f"| {ICON[s]} | {t} | {n} |" for t, s, n in items]
        L.append("")
    return "\n".join(L)


START, END = "<!-- STATUS:START -->", "<!-- STATUS:END -->"


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    (root / "docs" / "STATUS.md").write_text(status_md(), encoding="utf-8")
    rd = root / "README.md"
    txt = rd.read_text(encoding="utf-8")
    block = f"{START}\n{summary_block()}\n{END}"
    if START in txt:
        txt = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: block, txt, flags=re.S)
    else:
        txt = re.sub(r"## Proje durumu.*?(?=## Hızlı başlangıç)", lambda m: block + "\n\n", txt, flags=re.S)
    rd.write_text(txt, encoding="utf-8")
    c = counts()
    print(f"Genel ilerleme: %{overall():.1f} | ✅{c['done']} 🟡{c['partial']} ⬜{c['todo']}")
    for name, w, items in PACKAGES:
        print(f"  {name:38s} ağırlık %{w:<3d} ilerleme %{pct(items):5.1f}")


if __name__ == "__main__":
    main()
