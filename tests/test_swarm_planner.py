from skymind.schema import Area, LatLon
from skymind.swarm.planner import plan_swarm

AREA = Area(polygon=[LatLon(lat=39.9000, lon=32.8500), LatLon(lat=39.9000, lon=32.8520),
                     LatLon(lat=39.9012, lon=32.8520), LatLon(lat=39.9012, lon=32.8500)])   # ~170 x 135 m


def test_uc_iha_kapsama_suresi_belirgin_kisalir():
    sp = plan_swarm(AREA, 3, 15, 0.7, 0.6, 5.0)
    assert len(sp.uavs) == 3 and all(u.coverage for u in sp.uavs)
    assert sp.speedup > 2.0                              # ideal 3; donus/seritlerin tamsayi olmasi payi
    assert [u.altitude_m for u in sp.uavs] == [15, 20, 25]


def test_bir_iha_hizlanma_1():
    sp = plan_swarm(AREA, 1, 15, 0.7, 0.6, 5.0)
    assert abs(sp.speedup - 1.0) < 1e-6


def test_seritler_ayri_alanlar():
    sp = plan_swarm(AREA, 3, 15, 0.7, 0.6, 5.0)
    xs = [(min(lon for _, lon in u.coverage.waypoints), max(lon for _, lon in u.coverage.waypoints)) for u in sp.uavs]
    xs.sort()
    assert xs[0][1] <= xs[1][0] + 2e-5 and xs[1][1] <= xs[2][0] + 2e-5   # serit sinirlarinda ~1-2 m ortusme payi
