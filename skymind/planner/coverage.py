"""Bicerdover (boustrophedon) kapsama rotasi + ucus suresi tahmini."""
from __future__ import annotations
import math
from dataclasses import dataclass
from shapely.geometry import LineString, Point, Polygon
from ..geo.local import to_local_xy, to_latlon
from ..schema import Area


@dataclass
class Camera:
    """Pi Camera Module 3 sinifi 12 MP, sabit nadir montaj (varsayim; olcumle guncellenecek)."""
    hfov_deg: float = 66.0
    vfov_deg: float = 41.0


@dataclass
class CoveragePlan:
    waypoints: list[tuple[float, float]]   # (lat, lon)
    lane_spacing_m: float
    trigger_distance_m: float
    length_m: float
    est_time_s: float


def footprint(alt_m: float, cam: Camera) -> tuple[float, float]:
    w = 2 * alt_m * math.tan(math.radians(cam.hfov_deg / 2))
    h = 2 * alt_m * math.tan(math.radians(cam.vfov_deg / 2))
    return w, h


def _area_polygon(area: Area, origin: tuple[float, float]) -> Polygon:
    lat0, lon0 = origin
    if area.polygon:
        return Polygon([to_local_xy(p.lat, p.lon, lat0, lon0) for p in area.polygon])
    cx, cy = to_local_xy(area.center.lat, area.center.lon, lat0, lon0)
    return Point(cx, cy).buffer(area.radius_m, 32)


def plan_coverage(area: Area, alt_m: float, overlap_front: float, overlap_side: float,
                  speed_mps: float, cam: Camera | None = None,
                  origin: tuple[float, float] | None = None, turn_penalty_s: float = 2.0) -> CoveragePlan:
    cam = cam or Camera()
    if origin is None:
        origin = (area.polygon[0].lat, area.polygon[0].lon) if area.polygon else (area.center.lat, area.center.lon)
    poly = _area_polygon(area, origin)
    fw, fh = footprint(alt_m, cam)
    spacing = fw * (1 - overlap_side)
    trigger = fh * (1 - overlap_front)

    minx, miny, maxx, maxy = poly.bounds
    pts: list[tuple[float, float]] = []
    y = miny + spacing / 2
    lane = n_lanes = 0
    while y <= maxy:
        seg = poly.intersection(LineString([(minx - 1, y), (maxx + 1, y)]))
        geoms = [seg] if seg.geom_type == "LineString" else list(getattr(seg, "geoms", []))
        added = False
        for g in geoms:
            if g.is_empty or g.geom_type != "LineString":
                continue
            c = list(g.coords)
            a, b = (c[0], c[-1]) if c[0][0] <= c[-1][0] else (c[-1], c[0])
            pts.extend([a, b] if lane % 2 == 0 else [b, a])
            added = True
        if added:
            lane += 1
            n_lanes += 1
        y += spacing
    length = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) if len(pts) > 1 else 0.0
    est = length / speed_mps + max(n_lanes - 1, 0) * turn_penalty_s
    return CoveragePlan([to_latlon(x, yy, *origin) for x, yy in pts], spacing, trigger, length, est)
