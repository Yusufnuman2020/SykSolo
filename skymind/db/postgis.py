"""PostGIS katmani: gorev, yol kesimi, tespit kayitlari. Baglanti: SKYMIND_DB_URL ortam degiskeni
(ornek: postgresql://skymind:skymind@localhost:5432/skymind). Geometri EPSG:4326 (lon, lat)."""
from __future__ import annotations
import json
import os

import psycopg2
import psycopg2.extras

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE IF NOT EXISTS missions (
  id SERIAL PRIMARY KEY, created_at TIMESTAMPTZ DEFAULT now(),
  command TEXT, task_type TEXT, plan JSONB, status TEXT);
CREATE TABLE IF NOT EXISTS road_segments (
  id SERIAL PRIMARY KEY, mission_id INT REFERENCES missions(id) ON DELETE CASCADE,
  segment_idx INT, score REAL, class TEXT, damage_count INT,
  geom geometry(LineString, 4326));
CREATE INDEX IF NOT EXISTS road_segments_geom_idx ON road_segments USING GIST (geom);
CREATE TABLE IF NOT EXISTS detections (
  id SERIAL PRIMARY KEY, mission_id INT REFERENCES missions(id) ON DELETE CASCADE,
  cls TEXT, conf REAL, source TEXT, track_id INT, seen_at TIMESTAMPTZ DEFAULT now(),
  geom geometry(Point, 4326));
CREATE INDEX IF NOT EXISTS detections_geom_idx ON detections USING GIST (geom);
"""


def connect(url: str | None = None):
    return psycopg2.connect(url or os.environ["SKYMIND_DB_URL"])


def init_schema(conn) -> None:
    with conn, conn.cursor() as cur:
        cur.execute(SCHEMA)


def add_mission(conn, command: str, task_type: str, plan: dict, status: str = "planned") -> int:
    with conn, conn.cursor() as cur:
        cur.execute("INSERT INTO missions(command, task_type, plan, status) VALUES (%s,%s,%s,%s) RETURNING id",
                    (command, task_type, json.dumps(plan), status))
        return cur.fetchone()[0]


def save_road_geojson(conn, mission_id: int, geojson: dict) -> int:
    with conn, conn.cursor() as cur:
        for f in geojson["features"]:
            p = f["properties"]
            cur.execute("INSERT INTO road_segments(mission_id, segment_idx, score, class, damage_count, geom) "
                        "VALUES (%s,%s,%s,%s,%s, ST_SetSRID(ST_GeomFromGeoJSON(%s),4326))",
                        (mission_id, p["segment"], p["score"], p["class"], p["damage_count"], json.dumps(f["geometry"])))
    return len(geojson["features"])


def load_road_geojson(conn, mission_id: int) -> dict:
    colors = {"iyi": "#2e7d32", "orta": "#f9a825", "onarim_onerilir": "#ef6c00", "acil_onarim": "#c62828"}
    with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
        cur.execute("SELECT segment_idx, score, class, damage_count, ST_AsGeoJSON(geom) AS g "
                    "FROM road_segments WHERE mission_id=%s ORDER BY segment_idx", (mission_id,))
        rows = cur.fetchall()
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": json.loads(r["g"]),
         "properties": {"segment": r["segment_idx"], "score": r["score"], "class": r["class"],
                        "color": colors[r["class"]], "damage_count": r["damage_count"]}} for r in rows]}


def add_detection(conn, mission_id: int, cls: str, lat: float, lon: float, conf: float = 1.0,
                  source: str = "", track_id: int | None = None) -> None:
    with conn, conn.cursor() as cur:
        cur.execute("INSERT INTO detections(mission_id, cls, conf, source, track_id, geom) "
                    "VALUES (%s,%s,%s,%s,%s, ST_SetSRID(ST_MakePoint(%s,%s),4326))",
                    (mission_id, cls, conf, source, track_id, lon, lat))


def detections_within(conn, mission_id: int, lat: float, lon: float, radius_m: float) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute("SELECT cls, conf, ST_Y(geom), ST_X(geom) FROM detections WHERE mission_id=%s AND "
                    "ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography, %s)",
                    (mission_id, lon, lat, radius_m))
        return cur.fetchall()


def repair_list(conn, mission_id: int) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute("SELECT segment_idx, score, class FROM road_segments WHERE mission_id=%s AND "
                    "class IN ('onarim_onerilir','acil_onarim') ORDER BY score ASC", (mission_id,))
        return cur.fetchall()
