# SITL / Gazebo ortami (henuz kurulmadi, kurulum rehberi)

Gelistirme makinesi: Ubuntu 22.04/24.04 (WSL2 de calisir).

1. ArduPilot SITL: `git clone --recurse-submodules https://github.com/ArduPilot/ardupilot && cd ardupilot && Tools/environment_install/install-prereqs-ubuntu.sh -y`
2. Kopter simulasyonu: `cd ArduCopter && ../Tools/autotest/sim_vehicle.py -v ArduCopter --console --map --out=udp:127.0.0.1:14540`
3. Python: `pip install mavsdk`
4. Gorev yukleme: `asyncio.run(upload_and_start(cov.waypoints, alt, speed, cov.trigger_distance_m))` (`skymind/mission/executor.py`)
5. Alternatif/gorsel dogrulama: uretilen `.plan` dosyasini QGroundControl'de ac.

Dogrulanacaklar: failsafe (RTL), geofence, batarya limiti, planlanan/gerceklesen rota sapmasi.
