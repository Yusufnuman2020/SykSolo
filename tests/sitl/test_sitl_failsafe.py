"""Ucus kontrolcusu (ArduPilot) seviyesindeki emniyetlerin SITL'de dogrulanmasi.
Bu testler YAZILIM kurallarini (kural motoru) BILEREK devre disi birakir: plan, kural motorundan gecmeden dogrudan yuklenir;
amac, yazilim hatasi veya baglanti kaybi halinde son savunma hattinin (FC) calistigini gostermektir.
Calistirma: SKYMIND_SITL_DIR=/yol/ardupilot pytest tests/sitl -s"""
import asyncio, json, math, os, signal, time
import pytest

from test_sitl_mission import sitl, pytestmark, HOME, ALT, SPEED, PLAN   # noqa: F401  (sitl: fixture; pytestmark: SITL yoksa atla)
from skymind.geo.local import to_local_xy
from skymind.llm.backends import MockBackend
from skymind.mission import executor as ex
from skymind.pipeline import process_command
from skymind.rules.engine import RuleConfig

pytest.importorskip("mavsdk_grpc")


def _kill_mavsdk_servers():
    for pid in [int(x) for x in os.listdir("/proc") if x.isdigit()]:
        try:
            if b"mavsdk_server" in open(f"/proc/{pid}/cmdline", "rb").read() and pid != os.getpid():
                os.kill(pid, signal.SIGKILL)
        except OSError:
            pass


@pytest.fixture(autouse=True)
def _temiz_sunucu():
    """Onceki testten kalan MAVSDK sunucusu 50051 portunu ve SITL baglanti yuvasini tutar; her testte temizle."""
    _kill_mavsdk_servers()
    yield
    _kill_mavsdk_servers()


def _wps():
    r = process_command("x", MockBackend([json.dumps(PLAN)]), RuleConfig(geofence_center=HOME))
    assert r.status == "ok"
    return r.coverage.waypoints, r.coverage.trigger_distance_m


def _dist_home(lat, lon):
    return math.hypot(*to_local_xy(lat, lon, *HOME))


async def _set_param(drone, name, val):
    """ArduPilot parametre tipleri karisik (int8/float); once tamsayi, olmazsa float dene."""
    try:
        await drone.param.set_param_int(name, int(val))
    except Exception:
        await drone.param.set_param_float(name, float(val))


async def _start(drone, wps, trig, params):
    """Parametreleri ayarla, gorevi yukle (RTL-after KAPALI: RTL yalnizca failsafe'ten gelebilir), kalk, AUTO'ya gec."""
    for name, val in params.items():
        await _set_param(drone, name, val)
    await ex.upload_and_start(wps, ALT, SPEED, trig, rtl_after=False, drone=drone, start=False)
    await ex._arm_and_takeoff(drone, ALT, 120)
    async for p in drone.telemetry.position():
        if p.relative_altitude_m >= ALT * 0.9:
            break
    await drone.mission.start_mission()


async def _record(drone, track, texts):
    async def pos():
        t0 = time.time()
        async for p in drone.telemetry.position():
            track.append((time.time() - t0, p.latitude_deg, p.longitude_deg, p.relative_altitude_m))

    async def st():
        async for t in drone.telemetry.status_text():
            texts.append(t.text)
    return [asyncio.create_task(pos()), asyncio.create_task(st())]


async def _wait_disarm(drone, timeout):
    async def f():
        async for armed in drone.telemetry.armed():
            if not armed:
                return
    await asyncio.wait_for(f(), timeout)


def _summary(name, track, texts, extra=None):
    track = [s for s in track if abs(s[1]) > 1e-6 or abs(s[2]) > 1e-6]      # konum gecerli olmadan gelen (0,0) ornekleri at
    ds = [_dist_home(la, lo) for _, la, lo, _ in track]
    res = {"test": name, "max_dist_from_home_m": round(max(ds), 1), "end_dist_from_home_m": round(ds[-1], 1),
           "max_alt_m": round(max(a for *_, a in track), 1)}
    res.update(extra or {})
    print("\nSITL_FAILSAFE " + json.dumps(res))
    return res


def test_geofence_ihlali_rtl(sitl):
    wps, trig = _wps()                      # en uzak waypoint ~69 m; fence yaricapi 40 m
    track, texts = [], []

    async def run():
        d = await ex.connect("tcpout://127.0.0.1:5760", 60)
        tasks = await _record(d, track, texts)
        await _start(d, wps, trig, {"FENCE_ENABLE": 1, "FENCE_TYPE": 2, "FENCE_RADIUS": 40.0, "FENCE_ACTION": 1, "FENCE_MARGIN": 2.0})
        await _wait_disarm(d, 240)
        for t in tasks:
            t.cancel()
    asyncio.run(run())
    r = _summary("geofence", track, texts, {"fence_msgs": [t for t in texts if "ence" in t][:3]})
    assert any("ence" in t for t in texts), "fence ihlali mesaji yok"
    assert r["max_dist_from_home_m"] < 55, "fence'i cok asti (69 m'lik waypoint'e gitmemeliydi)"
    assert r["end_dist_from_home_m"] < 10, "RTL ile eve inmedi"


def test_baglanti_kaybi_rtl(sitl):
    wps, trig = _wps()
    track, texts = [], []

    async def run():
        d = await ex.connect("tcpout://127.0.0.1:5760", 60)
        await _start(d, wps, trig, {"FS_GCS_ENABLE": 1, "FS_GCS_TIMEOUT": 5.0})
        await asyncio.sleep(4)                                   # gorevin ortasi (toplam ~17 sn)
        _kill_mavsdk_servers()                                   # yer istasyonu baglantisini kes
        await asyncio.sleep(2)
        d2 = await ex.connect("tcpout://127.0.0.1:5760", 60, grpc_port=50071)   # yeniden baglan, yalniz gozlem
        tasks = await _record(d2, track, texts)
        modes = []
        async def mode_watch():
            async for m in d2.telemetry.flight_mode():
                modes.append(str(m))
        tasks.append(asyncio.create_task(mode_watch()))
        await _wait_disarm(d2, 240)
        for t in tasks:
            t.cancel()
        return modes
    modes = asyncio.run(run())
    r = _summary("link_loss", track, texts, {"modes": sorted(set(modes))})
    assert any("RETURN_TO_LAUNCH" in m for m in modes), f"RTL gozlenmedi: {set(modes)}"
    assert r["end_dist_from_home_m"] < 10


def test_dusuk_batarya_rtl(sitl):
    wps, trig = _wps()
    track, texts = [], []

    async def run():
        d = await ex.connect("tcpout://127.0.0.1:5760", 60)
        try:
            mon = await d.param.get_param_int("BATT_MONITOR")
        except Exception:
            mon = 0
        if not mon:
            pytest.skip("SITL'de batarya izleme kapali")
        tasks = await _record(d, track, texts)
        await _start(d, wps, trig, {"BATT_FS_LOW_ACT": 2, "BATT_LOW_TIMER": 1})
        await asyncio.sleep(4)
        await _set_param(d, "BATT_LOW_VOLT", 14.0)     # simdiki voltajin ustu: dusuk batarya sayilir
        await _wait_disarm(d, 240)
        for t in tasks:
            t.cancel()
    asyncio.run(run())
    r = _summary("low_battery", track, texts, {"batt_msgs": [t for t in texts if "atter" in t][:2]})
    assert any("atter" in t for t in texts)
    assert r["end_dist_from_home_m"] < 10
