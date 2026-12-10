"""2 ayri ArduPilot SITL ornegiyle merkezi ORCA: ayni irtifada kafa kafaya yer degistirme (ORCA'li ve ORCA'siz).
Calistirma: SKYMIND_SITL_DIR=/yol/ardupilot SPEEDUP=2 pytest tests/sitl/test_sitl_swarm_orca.py -s"""
import asyncio, json, math, os, subprocess, tempfile, time
from pathlib import Path
import pytest

from test_sitl_mission import pytestmark, ALT                                     # noqa: F401  (SITL yoksa atla)
from test_sitl_failsafe import _kill_mavsdk_servers, _temiz_sunucu                # noqa: F401
from skymind.geo.local import to_local_xy
from skymind.mission import executor as ex
from skymind.swarm.orca import orca_velocity

SITL = os.environ.get("SKYMIND_SITL_DIR")
HOME_A, HOME_B = (39.9000, 32.8500), (39.9000, 32.8505)      # ~43 m arayla
SPEEDUP = float(os.environ.get("SPEEDUP", "2"))
WALL_DT = 0.25
R_SAFE, VPREF, VMAX = 4.0, 4.0, 5.0


def _start(instance, home, wd):
    log = open(Path(wd, "sitl.log"), "w")
    p = subprocess.Popen([f"{SITL}/build/sitl/bin/arducopter", "--model", "+", "--speedup", str(SPEEDUP),
                          "--home", f"{home[0]},{home[1]},800,0", "--defaults", f"{SITL}/Tools/autotest/default_params/copter.parm",
                          f"-I{instance}"], cwd=wd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    for _ in range(80):
        if "Waiting for connection" in Path(wd, "sitl.log").read_text():
            return p
        time.sleep(0.5)
    raise RuntimeError("SITL baslamadi")


async def _run_pair(use_orca):
    VNY = __import__("importlib").import_module(ex._mav()[0].__name__ + ".offboard").VelocityNedYaw
    procs = [_start(0, HOME_A, tempfile.mkdtemp()), _start(1, HOME_B, tempfile.mkdtemp())]
    try:
        da = await ex.connect("tcpout://127.0.0.1:5760", 90, grpc_port=50051)
        db = await ex.connect("tcpout://127.0.0.1:5770", 90, grpc_port=50052)
        await asyncio.gather(ex._arm_and_takeoff(da, ALT, 150), ex._arm_and_takeoff(db, ALT, 150))
        xy, seps, active = {}, [], [False]

        async def watch(name, d):
            async for p in d.telemetry.position():
                if p.latitude_deg:
                    xy[name] = to_local_xy(p.latitude_deg, p.longitude_deg, *HOME_A) + (p.relative_altitude_m,)
                    if active[0] and len(xy) == 2:
                        seps.append(math.dist(xy["a"][:2], xy["b"][:2]))
        tasks = [asyncio.create_task(watch("a", da)), asyncio.create_task(watch("b", db))]
        for _ in range(240):                                    # ikisi de irtifaya ciksin
            if len(xy) == 2 and min(v[2] for v in xy.values()) > ALT * 0.9:
                break
            await asyncio.sleep(0.25)
        goal = {"a": to_local_xy(*HOME_B, *HOME_A), "b": (0.0, 0.0)}
        vel = {"a": (0.0, 0.0), "b": (0.0, 0.0)}
        for d in (da, db):
            await d.offboard.set_velocity_ned(VNY(0, 0, 0, 0))
            await d.offboard.start()
        active[0] = True
        t0, arrived = time.time(), False
        sim_dt = WALL_DT * SPEEDUP
        while time.time() - t0 < 180:
            cmds = {}
            for me, other in (("a", "b"), ("b", "a")):
                pm, po = xy[me][:2], xy[other][:2]
                d = (goal[me][0] - pm[0], goal[me][1] - pm[1]); n = math.hypot(*d)
                pref = (0.0, 0.0) if n < 2.0 else (d[0] / n * min(VPREF, n / sim_dt), d[1] / n * min(VPREF, n / sim_dt))
                cmds[me] = orca_velocity(pm, vel[me], pref, [(po, vel[other], R_SAFE)], R_SAFE, VMAX, 8.0, sim_dt) if use_orca else pref
            vel = cmds
            for name, d in (("a", da), ("b", db)):                  # x=dogu, y=kuzey -> NED (kuzey, dogu)
                await d.offboard.set_velocity_ned(VNY(vel[name][1], vel[name][0], 0.0, 0.0))
            if all(math.dist(xy[k][:2], goal[k]) < 3.0 for k in ("a", "b")):
                arrived = True
                break
            await asyncio.sleep(WALL_DT)
        for t in tasks:
            t.cancel()
        return {"orca": use_orca, "min_sep_m": round(min(seps), 2), "arrived": arrived, "samples": len(seps),
                "wall_s": round(time.time() - t0, 1), "speedup": SPEEDUP}
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(10)
            except Exception:
                p.kill()
        _kill_mavsdk_servers()


def test_orca_ayni_irtifada_kafa_kafaya():
    base = asyncio.run(_run_pair(False))
    print("\nSITL_SWARM " + json.dumps(base))
    orca = asyncio.run(_run_pair(True))
    print("SITL_SWARM " + json.dumps(orca))
    assert base["min_sep_m"] < 3.0, "ORCA'siz senaryo carpisma durumu uretmedi (test gecersiz)"
    assert orca["arrived"], "ORCA'li ucuslar hedefe varamadi"
    assert orca["min_sep_m"] > 4.0, "ORCA ile ayrim yetersiz"
