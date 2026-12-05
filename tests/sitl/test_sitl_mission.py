"""Gercek ArduPilot SITL'e karsi uctan uca test: komut -> plan -> kural -> waypoint -> MAVSDK -> ucus -> RTL.
Calistirma: SKYMIND_SITL_DIR=/yol/ardupilot pytest tests/sitl -s     (ArduCopter SITL derlenmis olmali, docs/SITL.md)"""
import asyncio, json, math, os, socket, subprocess, tempfile, time
from pathlib import Path
import pytest

SITL = os.environ.get("SKYMIND_SITL_DIR")
pytestmark = pytest.mark.skipif(not SITL or not Path(SITL, "build/sitl/bin/arducopter").exists(),
                                reason="SKYMIND_SITL_DIR / derlenmis arducopter yok")
pytest.importorskip("mavsdk_grpc")

from skymind.geo.local import to_local_xy
from skymind.llm.backends import MockBackend
from skymind.mission import executor
from skymind.mission.analysis import route_deviation
from skymind.pipeline import process_command
from skymind.rules.engine import RuleConfig

HOME = (39.9000, 32.8500)
ALT, SPEED = 15.0, 5.0
PLAN = {"task_type": "harita_cikar", "altitude_m": ALT, "overlap_front": 0.6, "overlap_side": 0.5,
        "speed_mps": SPEED, "end_behavior": "rtl",
        "area": {"polygon": [{"lat": 39.9002, "lon": 32.8502}, {"lat": 39.9002, "lon": 32.8506},
                             {"lat": 39.9005, "lon": 32.8506}, {"lat": 39.9005, "lon": 32.8502}]}}


@pytest.fixture()
def sitl():
    wd = tempfile.mkdtemp()
    log = open(Path(wd, "sitl.log"), "w")
    p = subprocess.Popen([f"{SITL}/build/sitl/bin/arducopter", "--model", "+", "--speedup", os.environ.get("SPEEDUP", "5"),
                          "--home", f"{HOME[0]},{HOME[1]},800,0", "--defaults", f"{SITL}/Tools/autotest/default_params/copter.parm",
                          "-I0"], cwd=wd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    # NOT: SITL yalnizca ILK TCP baglantisini kabul eder; portu baglanip yoklamak SITL'i bozar.
    # Bu yuzden baglanmak yerine gunlukte dinleme satirini bekleriz.
    for _ in range(60):
        if "Waiting for connection" in Path(wd, "sitl.log").read_text():
            break
        time.sleep(0.5)
    yield p
    p.terminate(); p.wait(10)


def test_gorev_ucus_rtl(sitl):
    r = process_command("haritala", MockBackend([json.dumps(PLAN)]), RuleConfig(geofence_center=HOME))
    assert r.status == "ok", (r.violations, r.questions)
    wps = r.coverage.waypoints
    track = []

    async def run():
        drone = await executor.connect("tcpout://127.0.0.1:5760", timeout_s=60)
        await executor.upload_and_start(wps, ALT, SPEED, r.coverage.trigger_distance_m, rtl_after=True,
                                        start=True, drone=drone, track=track, timeout_s=300)
    asyncio.run(run())

    pts = [(la, lo) for _, la, lo, _ in track]
    if os.environ.get("SKYMIND_SITL_OUT"):
        Path(os.environ["SKYMIND_SITL_OUT"]).write_text(json.dumps({"home": HOME, "waypoints": wps, "track": track}))
    dev = route_deviation([HOME] + wps + [HOME], pts, HOME)             # tum ucus: kalkis + tarama + RTL
    # Tarama bolumu: ilk waypoint'e varistan son waypoint'e varisa kadar (kalkis/RTL gecisleri haric)
    near = lambda i, wp: math.hypot(*to_local_xy(track[i][1], track[i][2], *wp)) < 4.0
    i0 = next(i for i in range(len(track)) if near(i, wps[0]))
    i1 = max(i for i in range(len(track)) if near(i, wps[-1]))
    dev_s = route_deviation(wps, [(la, lo) for _, la, lo, _ in track[i0:i1 + 1]], HOME)
    end_x, end_y = to_local_xy(track[-1][1], track[-1][2], *HOME)
    end_dist = math.hypot(end_x, end_y)
    max_alt = max(a for *_, a in track)
    res = {"waypoints": len(wps), "planned_length_m": round(r.coverage.length_m, 1), "est_time_s": round(r.coverage.est_time_s, 1),
           "wall_time_s": round(track[-1][0], 1), "speedup": float(os.environ.get("SPEEDUP", "5")), "route_dev_max_m": round(dev.max_m, 2), "route_dev_mean_m": round(dev.mean_m, 2),
           "route_dev_rms_m": round(dev.rms_m, 2), "survey_dev_max_m": round(dev_s.max_m, 2), "survey_dev_mean_m": round(dev_s.mean_m, 2), "survey_samples": dev_s.n, "max_alt_m": round(max_alt, 1), "landing_dist_from_home_m": round(end_dist, 1), "samples": dev.n}
    if os.environ.get("SKYMIND_SITL_DUMP"):
        json.dump({"home": HOME, "waypoints": wps, "track": track}, open(os.environ["SKYMIND_SITL_DUMP"], "w"))
    print("\nSITL_RESULT " + json.dumps(res))
    assert end_dist < 10, "RTL sonrasi eve inmedi"
    assert ALT * 0.8 < max_alt < ALT * 1.4
    assert dev_s.max_m < 6, 'tarama bolumu rota sapmasi'
