# Gerçek uçuş kontrolcüsü ön ayar kontrol listesi (ArduPilot Copter)

SITL'de bulunan ve doğrulanan ayarlar; gerçek F405 + ArduPilot'ta **aynı şekilde ayarlanıp yine denenmelidir** (bench → kısa uçuş).

| Parametre | Değer | Neden |
|---|---|---|
| `SYSID_MYGCS` | 255 (veya mavsdk `sysid`'i buna eşitle) | Aksi halde GCS failsafe hiç tetiklenmez |
| `FS_GCS_ENABLE` / `FS_GCS_TIMEOUT` | 1 (RTL) / 5 s | Bağlantı kaybında RTL (veya görevi sürdür: 2) |
| `FENCE_ENABLE`, `FENCE_TYPE`, `FENCE_RADIUS`, `FENCE_ACTION` | 1, 2 (daire) veya 3 (+irtifa), test alanına göre, 1 (RTL) | Yazılım hatasına karşı son savunma |
| `FENCE_ALT_MAX` | test sınırı (örn. 30 m) | Yasal sınırın çok altında |
| `BATT_MONITOR`, `BATT_LOW_VOLT`, `BATT_CRT_VOLT`, `BATT_FS_LOW_ACT`, `BATT_FS_CRT_ACT` | gerçek hücre sayısına göre | Düşük bataryada otomatik RTL/Land |
| `RTL_ALT` | görev irtifasının üstü | Dönüşte engel/çarpışma payı |
| `ARMING_CHECK` | **varsayılan (açık) bırak** | SITL'deki arm reddi gerçek uçuşta koruma sağlar |
| MAVLink akış hızları (`SRx_*`) veya MAVSDK `set_rate_*` | istenen hızlar | Aksi halde konum/sağlık verisi gelmez |
| Görev yükleme | sıra 0 = home: ilk waypoint'i kopyala (`ardupilot_slot0`) | Aksi halde ilk waypoint atlanır |
