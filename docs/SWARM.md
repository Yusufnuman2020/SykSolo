# Sürü bileşenleri: sonuçlar ve sınırlar

Yer merkezli koordinasyon; İHA'lar birbiriyle konuşmaz, dağıtık lider seçimi **yoktur** (bilinçli sınırlama).

## 1) Kapsama planlayıcı (`skymind/swarm/planner.py`)
Alanı eşit alanlı şeritlere böler, her İHA'ya bir şerit + kendi irtifa katmanını (15/20/25 m) verir, şerit başına biçerdöver rota üretir.
Örnek alan ~170 × 135 m, 5 m/s, örtüşme %70/%60 (planlayıcı **tahmini**, uçuş ölçümü değil):

| İHA sayısı | Tahmini kapsama süresi | Hızlanma |
|---|---|---|
| 1 | 638 s | ×1,00 |
| 2 | 347 s | ×1,84 |
| 3 | 251 s | ×2,55 (ideal 3; şerit/dönüş payı, şeritler dengesiz: 251/197/155 s) |

Not: tek İHA'nın 638 s'lik görevi kullanılabilir batarya süresini (~540 s) **aşar**, sürüde her İHA sığar.
Dikkat: farklı irtifa katmanları farklı yer çözünürlüğü (GSD) demektir; fotogrametri/hasar skoru karşılaştırması için aynı irtifa + yatay ayrım tercih edilmelidir.

## 2) ORCA (`skymind/swarm/orca.py`)
RVO2 yapısında 2B ORCA (doğrusal programlama), yer istasyonunda **merkezi** hız düzeltmesi. Dikey ayrımı yeterli IHA'lar (`horizontal_neighbors`) ORCA'ya girmez.

**Kinematik simülasyon (birim testler):**
- Kafa kafaya, 3 ajan kesişimi, rastgele 5 ajan (4 seed): güvenlik zarfı korundu (≥ 5 m), hepsi hedefe vardı. ORCA'sız aynı senaryolar < 3 m'ye düştü.
- **Bilinen sınır:** hepsi aynı merkezde kesişen tam simetrik ≥ 4 ajanda kilitlenme (mesafe korunur ama kimse varamaz). Testte `xfail(strict)` olarak duruyor.
- Tam simetrik kafa kafaya durumda saf ORCA yüz yüze durur; deterministik **"sağdan geç" önyargısı** (5°) eklenerek çözüldü.

**ArduPilot SITL, 2 ayrı örnek (`tests/sitl/test_sitl_swarm_orca.py`):** aynı irtifada (15 m), ~43 m arayla kafa kafaya yer değiştirme, güvenlik yarıçapı 4 m/İHA, hız 4 m/s, 2x hız:

| | En yakın mesafe | Hedefe vardı |
|---|---|---|
| ORCA'sız | **0,06 m** (fiilen çarpışma) | evet |
| ORCA'lı | **8,0 m** | evet |

**Sınırlar:** yalnızca **2** İHA ve tek senaryo (3 İHA SITL'de denenmedi); SITL'de gecikme/gürültü/rüzgâr gerçekçi değil; komut döngüsü
SITL'in hızlandırılmış saatine bağlı; gerçek radyo gecikmesi ve konum gürültüsünde ORCA payı (yarıçap) artırılmalı.
