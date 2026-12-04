"""Komut satiri: python -m skymind.cli "komut" [--model qwen2.5:7b] [--json-file plan.json]"""
from __future__ import annotations
import argparse
import json
import sys

from .llm.backends import MockBackend, OllamaBackend
from .mission.export import build_items, to_qgc_plan
from .pipeline import process_command
from .rules.engine import RuleConfig


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="skymind")
    ap.add_argument("command", help="Dogal dil gorev komutu")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--json-file", help="LLM yerine hazir plan JSON'u kullan (Ollama'siz deneme)")
    ap.add_argument("--home", nargs=2, type=float, default=[39.9000, 32.8500], metavar=("LAT", "LON"))
    ap.add_argument("--geofence-m", type=float, default=150.0)
    ap.add_argument("--out", help="QGroundControl .plan dosyasi yolu")
    a = ap.parse_args(argv)

    backend = MockBackend([open(a.json_file, encoding="utf-8").read()]) if a.json_file else OllamaBackend(a.model)
    cfg = RuleConfig(geofence_center=tuple(a.home), geofence_radius_m=a.geofence_m)
    r = process_command(a.command, backend, cfg)
    print("durum:", r.status)
    for q in r.questions:
        print("SORU:", q)
    for v in r.violations:
        print("RED :", v)
    if r.errors:
        print("LLM hatalari:", r.errors)
    if r.status == "ok" and r.coverage:
        print(f"{len(r.coverage.waypoints)} waypoint, {r.coverage.length_m:.0f} m, ~{r.coverage.est_time_s:.0f} s")
        if a.out:
            items = build_items(r.coverage.waypoints, r.plan.altitude_m, r.plan.speed_mps,
                                r.coverage.trigger_distance_m, r.plan.end_behavior.value)
            json.dump(to_qgc_plan(items, tuple(a.home)), open(a.out, "w"), indent=2)
            print("yazildi:", a.out)
    return 0 if r.status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
