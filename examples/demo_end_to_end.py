"""Ollama'siz uctan uca demo: hazir 'LLM ciktisi' ile plan + yol skoru + GeoJSON + QGC plani uretir."""
import json
import random
from pathlib import Path

from skymind.llm.backends import MockBackend
from skymind.mission.export import build_items, to_qgc_plan
from skymind.pipeline import process_command
from skymind.rules.engine import RuleConfig
from skymind.vision.road_scoring import RoadDamage, repair_list, score_segments, segment_centerline, to_geojson

HOME = (39.9000, 32.8500)
out = Path("demo_out"); out.mkdir(exist_ok=True)

plan_json = json.dumps({"task_type": "harita_cikar", "altitude_m": 20, "overlap_front": 0.75, "overlap_side": 0.65,
                        "speed_mps": 4, "end_behavior": "rtl",
                        "area": {"polygon": [{"lat": 39.9000, "lon": 32.8500}, {"lat": 39.9000, "lon": 32.8510},
                                             {"lat": 39.9009, "lon": 32.8510}, {"lat": 39.9009, "lon": 32.8500}]}})
r = process_command("Su alani haritala", MockBackend([plan_json]), RuleConfig(geofence_center=HOME))
print("plan durumu:", r.status, f"| {len(r.coverage.waypoints)} waypoint, ~{r.coverage.est_time_s:.0f} s")
items = build_items(r.coverage.waypoints, r.plan.altitude_m, r.plan.speed_mps, r.coverage.trigger_distance_m)
(out / "mission.plan").write_text(json.dumps(to_qgc_plan(items, HOME), indent=2))

random.seed(7)
segs = segment_centerline([(0, 0), (60, 0), (60, 60), (120, 60)], 10)
dmg = [RoadDamage(random.uniform(0, 120), random.choice([0, 60]) + random.uniform(-2, 2),
                  random.choice(["cukur", "enine_catlak", "boyuna_catlak", "timsah_catlak"]),
                  random.uniform(0.05, 2.5)) for _ in range(16)]
score_segments(segs, dmg)
(out / "roads.geojson").write_text(json.dumps(to_geojson(segs, HOME)))
print("onarim listesi (en acil once):", [(s.idx, s.score, s.label) for s in repair_list(segs)])
print("yazildi:", out / "mission.plan", out / "roads.geojson")
