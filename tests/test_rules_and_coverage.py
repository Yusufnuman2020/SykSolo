from skymind.schema import MissionPlan, Area, LatLon, TaskType, missing_fields
from skymind.rules.engine import RuleConfig, FlightContext, validate
from skymind.planner.coverage import plan_coverage

HOME = (39.9000, 32.8500)
SQ = [LatLon(lat=39.9000, lon=32.8500), LatLon(lat=39.9000, lon=32.8510),
      LatLon(lat=39.9009, lon=32.8510), LatLon(lat=39.9009, lon=32.8500)]  # ~85m x 100m


def cfg(**kw):
    return RuleConfig(geofence_center=HOME, **kw)


def full_plan(**kw):
    d = dict(task_type=TaskType.harita_cikar, area=Area(polygon=SQ), altitude_m=20,
             overlap_front=0.75, overlap_side=0.65, speed_mps=4, end_behavior="rtl")
    d.update(kw)
    return MissionPlan(**d)


def test_gecerli_plan_kabul():
    assert validate(full_plan(), cfg()).ok


def test_eksik_bilgi_soru_sorar_varsayim_yapmaz():
    p = MissionPlan(task_type=TaskType.harita_cikar, area=Area(polygon=SQ))
    r = validate(p, cfg())
    assert not r.ok and any("irtifa" in q.lower() for q in r.questions)
    assert "altitude_m" in missing_fields(p)


def test_irtifa_asimi_reddedilir():
    r = validate(full_plan(altitude_m=100), cfg())
    assert not r.ok and any("Irtifa" in v for v in r.violations)


def test_geofence_tanimsizsa_reddet():
    r = validate(full_plan(), RuleConfig())
    assert not r.ok


def test_geofence_disi_alan():
    far = [LatLon(lat=40.0, lon=33.0)] * 3
    r = validate(full_plan(area=Area(polygon=far)), cfg())
    assert not r.ok and any("geofence" in v for v in r.violations)


def test_yasak_bolge():
    r = validate(full_plan(), cfg(no_fly_zones=[(39.90045, 32.8505, 10)]))
    assert not r.ok and any("yasak" in v for v in r.violations)


def test_ruzgar_ve_batarya():
    r = validate(full_plan(), cfg(), FlightContext(wind_mps=12, est_flight_s=900))
    assert len(r.violations) == 2


def test_bicerdover_kapsama():
    plan = full_plan()
    cp = plan_coverage(plan.area, 20, 0.75, 0.65, 4)
    assert len(cp.waypoints) >= 4 and len(cp.waypoints) % 2 == 0
    assert 8 < cp.lane_spacing_m < 14      # 20 m'de ~26 m izdusum * 0.35
    assert cp.est_time_s > cp.length_m / 4  # donus cezasi eklenmis


def test_plan_batarya_kontrolune_baglanir():
    cp = plan_coverage(full_plan().area, 20, 0.75, 0.65, 4)
    r = validate(full_plan(), cfg(), FlightContext(est_flight_s=cp.est_time_s))
    assert r.ok, r.violations
