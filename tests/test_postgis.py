"""Gercek PostGIS gerektirir. SKYMIND_DB_URL yoksa atlanir."""
import os
import pytest

pytest.importorskip("psycopg2")
URL = os.environ.get("SKYMIND_DB_URL")
pytestmark = pytest.mark.skipif(not URL, reason="SKYMIND_DB_URL tanimli degil")

from skymind.db import postgis as db
from skymind.vision.road_scoring import RoadDamage, score_segments, segment_centerline, to_geojson


@pytest.fixture()
def conn():
    c = db.connect(URL)
    db.init_schema(c)
    yield c
    with c, c.cursor() as cur:
        cur.execute("TRUNCATE missions CASCADE")
    c.close()


def test_yol_katmani_gidis_donus(conn):
    segs = segment_centerline([(0, 0), (60, 0)], 10)
    score_segments(segs, [RoadDamage(25, 1, "cukur", 0.5), RoadDamage(26, 0, "timsah_catlak", 3.0)])
    gj = to_geojson(segs, (39.9, 32.85))
    mid = db.add_mission(conn, "yollari kontrol et", "yol_kontrol", {"altitude_m": 20})
    assert db.save_road_geojson(conn, mid, gj) == 6
    back = db.load_road_geojson(conn, mid)
    assert [f["properties"]["class"] for f in back["features"]] == [f["properties"]["class"] for f in gj["features"]]
    rl = db.repair_list(conn, mid)
    assert rl and rl[0][1] <= rl[-1][1]


def test_mekansal_sorgu(conn):
    mid = db.add_mission(conn, "ara", "canli_ara", {})
    db.add_detection(conn, mid, "koyun", 39.9000, 32.8500)
    db.add_detection(conn, mid, "koyun", 39.9001, 32.8500)    # ~11 m
    db.add_detection(conn, mid, "insan", 39.9100, 32.8500)    # ~1.1 km
    near = db.detections_within(conn, mid, 39.9000, 32.8500, 50)
    assert len(near) == 2 and {r[0] for r in near} == {"koyun"}
