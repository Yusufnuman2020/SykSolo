import math, random
import pytest
from shapely.geometry import Polygon

from skymind.geo.local import to_local_xy
from skymind.geo.projection import pixel_to_gps, pixel_to_ned_offset
from skymind.vision.tracker import Detection, MultiTargetTracker
from skymind.vision.road_scoring import (RoadDamage, segment_centerline, score_segments, repair_list,
                                         to_geojson, label_from_score)
from skymind.swarm.allocator import (split_polygon_strips, assign_segments, reassign_on_failure,
                                     UavState, assign_altitude_layers)

W, H, HFOV = 4608, 2592, 66.0


def test_merkez_piksel_iha_altinda():
    n, e = pixel_to_ned_offset(W / 2, H / 2, W, H, HFOV, 20)
    assert abs(n) < 1e-6 and abs(e) < 1e-6


def test_goruntu_ustu_ileri_bakar():
    n, e = pixel_to_ned_offset(W / 2, 0, W, H, HFOV, 20, vfov_deg=41)
    assert n == pytest.approx(20 * math.tan(math.radians(20.5)), rel=1e-6) and abs(e) < 1e-6


def test_yaw_dogu_goruntu_ustu_doguya():
    n, e = pixel_to_ned_offset(W / 2, 0, W, H, HFOV, 20, yaw_deg=90, vfov_deg=41)
    assert e > 7 and abs(n) < 1e-6


def test_goruntu_sagi_iha_sagi():
    n, e = pixel_to_ned_offset(W, H / 2, W, H, HFOV, 20, yaw_deg=0)
    assert e == pytest.approx(20 * math.tan(math.radians(33)), rel=1e-6)


def test_pitch_burun_yukari_hedef_ileri_kayar():
    n, e = pixel_to_ned_offset(W / 2, H / 2, W, H, HFOV, 20, pitch_deg=10)
    assert n == pytest.approx(20 * math.tan(math.radians(10)), rel=1e-6)


def test_ufka_bakan_isin_none():
    assert pixel_to_ned_offset(W / 2, 0, W, H, HFOV, 20, cam_tilt_deg=85, vfov_deg=41) is None


def test_gps_geri_donusum():
    lat0, lon0 = 39.9, 32.85
    lat, lon = pixel_to_gps(W / 2, 0, W, H, HFOV, lat0, lon0, 20, vfov_deg=41)
    x, y = to_local_xy(lat, lon, lat0, lon0)
    assert y == pytest.approx(20 * math.tan(math.radians(20.5)), rel=1e-3) and abs(x) < 1e-3


def test_tekillestirme_uc_iha_ayni_hayvan():
    random.seed(1)
    tr = MultiTargetTracker(gate_m=3.0)
    for k, uav in enumerate(["A", "B", "C"]):
        dets = [Detection(10 + random.gauss(0, .8), 20 + random.gauss(0, .8), "koyun", t=k, source=uav),
                Detection(60 + random.gauss(0, .8), 5 + random.gauss(0, .8), "koyun", t=k, source=uav)]
        tr.update(dets)
    assert tr.counts() == {"koyun": 2}
    assert all(t.sources == {"A", "B", "C"} for t in tr.tracks)


def test_farkli_sinif_ayri_sayilir():
    tr = MultiTargetTracker()
    tr.update([Detection(5, 5, "koyun"), Detection(5, 5, "insan")])
    assert tr.counts() == {"koyun": 1, "insan": 1}


def test_kesimleme_ve_skor():
    segs = segment_centerline([(0, 0), (100, 0)], 10)
    assert len(segs) == 10 and all(abs(s.line.length - 10) < 1e-6 for s in segs)
    dmg = [RoadDamage(45, 1, "cukur", 0.30), RoadDamage(46, 0, "timsah_catlak", 1.5),
           RoadDamage(12, 0, "boyuna_catlak", 0.02)]
    score_segments(segs, dmg)
    assert segs[0].label == "iyi" and segs[1].label == "iyi"
    assert segs[4].label in ("onarim_onerilir", "acil_onarim")   # buyuk cukur kurali
    assert segs[4].score < 50
    rl = repair_list(segs)
    assert rl and rl[0].idx == 4


def test_esikler():
    assert [label_from_score(s) for s in (90, 60, 30, 5)] == ["iyi", "orta", "onarim_onerilir", "acil_onarim"]


def test_geojson():
    segs = score_segments(segment_centerline([(0, 0), (30, 0)]), [])
    gj = to_geojson(segs, (39.9, 32.85))
    assert len(gj["features"]) == 3 and gj["features"][0]["properties"]["class"] == "iyi"
    lon, lat = gj["features"][0]["geometry"]["coordinates"][0]
    assert 32.84 < lon < 32.86 and 39.89 < lat < 39.91


def test_serit_bolme_esit_alan():
    p = Polygon([(0, 0), (90, 0), (90, 60), (0, 60)])
    parts = split_polygon_strips(p, 3)
    assert all(abs(q.area - p.area / 3) < 1 for q in parts)


def test_kesim_dagitimi_ve_yeniden_atama():
    segs = [((i * 10, 0), (i * 10 + 10, 0)) for i in range(12)]
    uavs = [UavState("1", (0, 0), 120), UavState("2", (60, 0), 120), UavState("3", (110, 0), 120)]
    assert assign_segments(segs, uavs, 4.0) == []
    assert sorted(i for u in uavs for i in u.segments) == list(range(12))
    done = set(uavs[1].segments[:1])
    left = reassign_on_failure(segs, uavs, "2", done, 4.0)
    assert left == [] and uavs[1].failed
    assert sorted(i for u in uavs for i in u.segments) == list(range(12))


def test_batarya_yetmezse_atanamaz():
    segs = [((i * 100, 0), (i * 100 + 100, 0)) for i in range(5)]
    assert len(assign_segments(segs, [UavState("1", (0, 0), 30)], 4.0)) > 0


def test_irtifa_katmanlari():
    assert assign_altitude_layers(3, 15) == [15, 20, 25]
