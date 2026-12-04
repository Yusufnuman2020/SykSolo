"""Rota -> MAVLink gorev ogeleri ve QGroundControl .plan dosyasi."""
from __future__ import annotations

CMD_WAYPOINT, CMD_RTL, CMD_LAND = 16, 20, 21
CMD_CHANGE_SPEED, CMD_CAM_TRIGG_DIST = 178, 206
FRAME_REL_ALT, FRAME_MISSION = 3, 2


def build_items(waypoints: list[tuple[float, float]], alt_m: float, speed_mps: float,
                trigger_distance_m: float | None = None, end_behavior: str = "rtl") -> list[dict]:
    items: list[dict] = [{"command": CMD_CHANGE_SPEED, "frame": FRAME_MISSION,
                          "params": [1, speed_mps, -1, 0, 0, 0, 0]}]
    if trigger_distance_m:
        items.append({"command": CMD_CAM_TRIGG_DIST, "frame": FRAME_MISSION,
                      "params": [trigger_distance_m, 0, 1, 0, 0, 0, 0]})
    for lat, lon in waypoints:
        items.append({"command": CMD_WAYPOINT, "frame": FRAME_REL_ALT,
                      "params": [0, 0, 0, None, lat, lon, alt_m]})
    if trigger_distance_m:
        items.append({"command": CMD_CAM_TRIGG_DIST, "frame": FRAME_MISSION,
                      "params": [0, 0, 1, 0, 0, 0, 0]})
    if end_behavior == "rtl":
        items.append({"command": CMD_RTL, "frame": FRAME_MISSION, "params": [0] * 7})
    elif end_behavior == "land":
        items.append({"command": CMD_LAND, "frame": FRAME_REL_ALT, "params": [0, 0, 0, None, 0, 0, 0]})
    return items


def to_qgc_plan(items: list[dict], home: tuple[float, float], cruise_speed: float = 5.0) -> dict:
    out = []
    for i, it in enumerate(items, 1):
        out.append({"type": "SimpleItem", "command": it["command"], "doJumpId": i, "frame": it["frame"],
                    "params": it["params"], "autoContinue": True})
    return {
        "fileType": "Plan", "version": 1, "groundStation": "SkyMind",
        "geoFence": {"circles": [], "polygons": [], "version": 2},
        "rallyPoints": {"points": [], "version": 2},
        "mission": {"version": 2, "firmwareType": 3, "vehicleType": 2, "cruiseSpeed": cruise_speed,
                    "hoverSpeed": 5, "plannedHomePosition": [home[0], home[1], 0], "items": out},
    }
