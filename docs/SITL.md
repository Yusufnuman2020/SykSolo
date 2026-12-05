# SITL / Gazebo ortami (henuz kurulmadi, kurulum rehberi)

Gelistirme makinesi: Ubuntu 22.04/24.04 (WSL2 de calisir).

1. ArduPilot SITL: `git clone --recurse-submodules https://github.com/ArduPilot/ardupilot && cd ardupilot && Tools/environment_install/install-prereqs-ubuntu.sh -y`
2. Kopter simulasyonu: `cd ArduCopter && ../Tools/autotest/sim_vehicle.py -v ArduCopter --console --map --out=udp:127.0.0.1:14540`
3. Python: `pip install mavsdk`
4. Gorev yukleme: `asyncio.run(upload_and_start(cov.waypoints, alt, speed, cov.trigger_distance_m))` (`skymind/mission/executor.py`)
5. Alternatif/gorsel dogrulama: uretilen `.plan` dosyasini QGroundControl'de ac.

Dogrulanacaklar: failsafe (RTL), geofence, batarya limiti, planlanan/gerceklesen rota sapmasi.

---
# Doğrulanmış SITL sonuçları (ArduPilot Copter-4.5.7, `--model +`, rüzgârsız, 5x hız)

`SKYMIND_SITL_DIR=/yol/ardupilot pytest tests/sitl -s` → komut (sahte LLM) → plan → kural motoru → biçerdöver rota → MAVSDK ile yükleme → arm/kalkış → AUTO görev → RTL → iniş.

| Ölçüm | Değer |
|---|---|
| Görev | 6 waypoint, 122 m, 15 m irtifa, 5 m/s |
| Tüm uçuşta rota sapması (kalkış + tarama + RTL, planlanan çizgiye) | maks **1,54 m**, ort. 0,13 m, RMS 0,22 m |
| Tarama bölümü sapması (ikincil metrik) | maks 3,47 m, ort. 0,30 m — bitiş penceresi RTL'nin ilk metrelerini içerdiği için şişkin |
| Azami irtifa | 15,0 m |
| RTL sonrası eve uzaklık | 0,0 m |

**Sınırlar:** tek ve küçük görev; rüzgâr, GPS gürültüsü ve gerçek donanım yok; ölçüm SITL fiziği içindir, gerçek uçuş değeri değildir.

## Bu süreçte bulunan hatalar / tuzaklar
1. **ArduPilot görev sırasındaki 0. yuvayı "home" sayıp atlar**, ilk waypoint kayboluyordu (SITL'de görüldü: doğrudan 2. waypoint'e uçuldu, sapma 9 m çıktı). `executor.py` başa kopya ekleyerek çözer (`ardupilot_slot0`).
2. `mavsdk` PyPI paketi 4.x'te yerel bağlamaya dönüştü; bu projenin kullandığı gRPC API'si `mavsdk-grpc` paketindedir (`import mavsdk_grpc`).
3. ArduPilot telemetriyi istenmedikçe yaymıyor; `set_rate_*` çağrıları gerekir. MAVSDK `health` bayrakları SITL'de güvenilir değil; arm/kalkış kabul edilene kadar yeniden denenir.
4. `mission_progress` akışı SITL'de veri vermiyor; görev bitişi RTL sonrası disarm ile tespit edilir.
5. SITL yalnızca ilk TCP bağlantısını kabul eder; portu yoklamak SITL'i bozar. Arkada kalan MAVSDK sunucu süreci bağlantı yuvasını tutar.
6. waf derlemesi `timeout` (SIGTERM) ile kesilirse önbellek kaybolur; 1 çekirdekte tam derleme ~12 dk, ayrı oturumda (`setsid`) çalıştırın.
