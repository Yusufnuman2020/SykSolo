import json
from skymind.llm.backends import MockBackend
from skymind.llm.parser import parse_command, extract_json
from skymind.mission.export import build_items, to_qgc_plan
from skymind.pipeline import process_command
from skymind.rules.engine import RuleConfig

HOME = (39.9000, 32.8500)
CFG = RuleConfig(geofence_center=HOME)
AREA = {"polygon": [{"lat": 39.9000, "lon": 32.8500}, {"lat": 39.9000, "lon": 32.8510},
                    {"lat": 39.9009, "lon": 32.8510}, {"lat": 39.9009, "lon": 32.8500}]}


def js(**kw):
    d = {"task_type": "harita_cikar", "area": AREA, "altitude_m": 20, "overlap_front": 0.75,
         "overlap_side": 0.65, "speed_mps": 4, "end_behavior": "rtl"}
    d.update(kw)
    return json.dumps(d)


def test_gecerli_komut_ok():
    r = process_command("haritala", MockBackend([js()]), CFG)
    assert r.status == "ok" and r.coverage and r.attempts == 1


def test_markdown_citli_cikti_kabul():
    assert extract_json("```json\n{\"a\": 1}\n```") == '{"a": 1}'
    r = process_command("x", MockBackend(["Tabii!\n```json\n" + js() + "\n```"]), CFG)
    assert r.status == "ok"


def test_eksik_bilgi_soru_sorar():
    r = process_command("haritala", MockBackend([js(altitude_m=None)]), CFG)
    assert r.status == "needs_info" and any("irtifa" in q.lower() for q in r.questions)


def test_gecersiz_cikti_yeniden_uretilir():
    b = MockBackend(["sacma metin", '{"task_type": "ucus_et"}', js()])
    r = process_command("haritala", b, CFG)
    assert r.status == "ok" and r.attempts == 3 and "Onceki cikti gecersizdi" in b.calls[-1]


def test_hep_gecersizse_invalid():
    r = process_command("x", MockBackend(["bozuk"]), CFG)
    assert r.status == "invalid" and r.attempts == 3 and len(r.errors) == 3


def test_tehlikeli_komut_reddedilir():
    r = process_command("x", MockBackend([js(altitude_m=100)]), CFG)
    assert r.status == "rejected" and any("Irtifa" in v for v in r.violations)


def test_buyuk_alan_batarya_nedeniyle_reddedilir():
    big = {"polygon": [{"lat": 39.9, "lon": 32.85}, {"lat": 39.9, "lon": 32.8515},
                       {"lat": 39.9013, "lon": 32.8515}, {"lat": 39.9013, "lon": 32.85}]}
    cfg = RuleConfig(geofence_center=HOME, geofence_radius_m=400)
    r = process_command("x", MockBackend([js(area=big, altitude_m=12, speed_mps=3)]), cfg)
    assert r.status == "rejected" and any("batarya" in v for v in r.violations)


def test_qgc_plan():
    r = process_command("x", MockBackend([js()]), CFG)
    items = build_items(r.coverage.waypoints, 20, 4, r.coverage.trigger_distance_m, "rtl")
    plan = to_qgc_plan(items, HOME)
    cmds = [i["command"] for i in plan["mission"]["items"]]
    assert cmds[0] == 178 and cmds[-1] == 20 and cmds.count(16) == len(r.coverage.waypoints)
    json.dumps(plan)
