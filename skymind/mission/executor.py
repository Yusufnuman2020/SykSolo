"""MAVSDK ile gorevi ucus kontrolcusune (SITL veya gercek) yukler, ucurur ve izi kaydeder. mavsdk istege bagli bagimliliktir.
SITL'de (ArduPilot Copter-4.5.7) calistirilarak test edilmistir: tests/sitl/. Gercek donanimda DENENMEDI."""
from __future__ import annotations
import asyncio
import importlib
import time


def _mav():
    """gRPC tabanli MAVSDK-Python: yeni adi 'mavsdk_grpc' (mavsdk>=4 yerel baglama, API farkli). Eski 'mavsdk<4' de calisir."""
    for name in ("mavsdk_grpc", "mavsdk"):
        try:
            m = importlib.import_module(name)
            if hasattr(m, "System") and not hasattr(m, "Mavsdk"):
                return m, importlib.import_module(f"{name}.mission")
        except ImportError:
            continue
    raise ImportError("mavsdk-grpc (veya mavsdk<4) kurulu degil")


def _items(waypoints, alt_m, speed_mps, trigger_distance_m):
    MissionItem = _mav()[1].MissionItem
    nan = float("nan")
    return [MissionItem(lat, lon, alt_m, speed_mps, True, nan, nan, MissionItem.CameraAction.NONE, nan, nan, nan, nan,
                        trigger_distance_m if trigger_distance_m else nan, MissionItem.VehicleAction.NONE)
            for lat, lon in waypoints]


async def connect(system_address: str = "udp://:14540", timeout_s: float = 60.0, grpc_port: int | None = None,
                  sysid: int = 255):
    """sysid=255: ArduPilot yalniz SYSID_MYGCS (varsayilan 255) kimligindeki heartbeat'i yer istasyonu sayar; MAVSDK'nin
    varsayilani 245'te 'yer baglantisi kaybi' failsafe'i hic tetiklenmez (SITL'de gozlendi). Gercek FC'de de gecerlidir."""
    kw = {"sysid": sysid}
    if grpc_port:
        kw["port"] = grpc_port
    drone = _mav()[0].System(**kw)
    await drone.connect(system_address=system_address)

    async def wait():
        async for state in drone.core.connection_state():
            if state.is_connected:
                return
    await asyncio.wait_for(wait(), timeout_s)
    await _request_rates(drone)
    return drone


async def _request_rates(drone) -> None:
    """ArduPilot, telemetri mesajlarini istemci istemedikce (SET_MESSAGE_INTERVAL) gondermeyebilir; konum/saglik akmaz.
    PX4'te zararsizdir. Basarisiz olan istek (desteklenmiyor) sessizce atlanir."""
    for name, hz in (("set_rate_position", 5.0), ("set_rate_position_velocity_ned", 5.0), ("set_rate_home", 1.0),
                     ("set_rate_gps_info", 1.0), ("set_rate_in_air", 2.0), ("set_rate_attitude_quaternion", 5.0)):
        try:
            await getattr(drone.telemetry, name)(hz)
        except Exception:
            pass


async def _arm_and_takeoff(drone, alt_m: float, timeout_s: float = 120.0) -> None:
    """ArduPilot, EKF konumu hazir olana kadar arm/kalkisi reddeder (MAVSDK'nin saglik bayragi SITL'de guvenilir degil).
    Bu yuzden arm + kalkis, kabul edilene kadar aralikla yeniden denenir."""
    await drone.action.set_takeoff_altitude(alt_m)
    deadline = time.time() + timeout_s
    last = None
    while time.time() < deadline:
        try:
            await drone.action.arm()
        except Exception as e:      # zaten armed olabilir ya da on-kontrol reddetti
            last = e
        try:
            await drone.action.takeoff()
            return
        except Exception as e:
            last = e
        await asyncio.sleep(3)
    raise TimeoutError(f"arm/kalkis kabul edilmedi: {last}")


async def upload_and_start(waypoints, alt_m: float, speed_mps: float, trigger_distance_m: float | None = None,
                           rtl_after: bool = True, system_address: str = "udp://:14540", start: bool = False,
                           drone=None, track: list | None = None, timeout_s: float = 900.0,
                           ardupilot_slot0: bool = True):
    """Gorevi yukler. start=True: arm -> kalkis -> AUTO gorev -> bitene kadar iz kaydi (track listesine
    (t, lat, lon, rel_alt_m) eklenir). Gorev ucus kontrolcusunde saklanir: yer baglantisi kopsa da surer."""
    MissionPlan = _mav()[1].MissionPlan
    drone = drone or await connect(system_address)
    await drone.mission.set_return_to_launch_after_mission(rtl_after)
    # ArduPilot, gorev sirasindaki 0. yuvayi 'home' sayip atlar: ilk waypoint kaybolmasin diye basa bir kopyasi eklenir
    # (SITL'de bu hata gozlendi: 1. waypoint atlanip dogrudan 2.'ye uculdu).
    wps = ([waypoints[0]] + list(waypoints)) if ardupilot_slot0 and waypoints else list(waypoints)
    await drone.mission.upload_mission(MissionPlan(_items(wps, alt_m, speed_mps, trigger_distance_m)))
    if not start:
        return drone

    await _arm_and_takeoff(drone, alt_m, timeout_s=120.0)
    async for p in drone.telemetry.position():
        if p.relative_altitude_m >= alt_m * 0.9:
            break
    await drone.mission.start_mission()

    t0 = time.time()

    async def record():
        async for p in drone.telemetry.position():
            if track is not None:
                track.append((time.time() - t0, p.latitude_deg, p.longitude_deg, p.relative_altitude_m))

    rec = asyncio.create_task(record())
    try:
        # NOT: ArduPilot SITL'de mission_progress akisi veri vermiyor (MISSION_CURRENT hizi); bitis disarm ile tespit edilir.
        if rtl_after:   # gorev -> RTL -> inis -> disarm
            async def landed():
                async for armed in drone.telemetry.armed():
                    if not armed:
                        return
            await asyncio.wait_for(landed(), timeout_s)
        else:
            async def finish():
                async for pr in drone.mission.mission_progress():
                    if pr.total and pr.current >= pr.total:
                        return
            await asyncio.wait_for(finish(), timeout_s)
    finally:
        rec.cancel()
    return drone
