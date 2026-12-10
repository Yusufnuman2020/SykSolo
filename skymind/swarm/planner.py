"""Suru kapsama planlayicisi: alani esit alanli seritlere bol, her IHA'ya bir serit + kendi irtifa katmani ver,
serit basina biçerdover rotasi uret. Kapsama suresi (1 vs N IHA) metrigi icin tahmin dondurur."""
from __future__ import annotations
from dataclasses import dataclass

from shapely.geometry import Polygon

from ..geo.local import to_latlon, to_local_xy
from ..planner.coverage import Camera, CoveragePlan, plan_coverage
from ..schema import Area, LatLon
from .allocator import assign_altitude_layers, split_polygon_strips


@dataclass
class UavPlan:
    uav: int
    altitude_m: float
    coverage: CoveragePlan | None      # serit bos/cok kucukse None


@dataclass
class SwarmPlan:
    uavs: list[UavPlan]
    time_one_uav_s: float
    time_swarm_s: float                # en uzun IHA suresi (paralel)

    @property
    def speedup(self) -> float:
        return self.time_one_uav_s / self.time_swarm_s if self.time_swarm_s else float("nan")


def plan_swarm(area: Area, n_uav: int, base_alt_m: float, overlap_front: float, overlap_side: float,
               speed_mps: float, layer_sep_m: float = 5.0, camera: Camera | None = None) -> SwarmPlan:
    if not area.polygon:
        raise ValueError("Suru planlayici simdilik cokgen alan ister")
    origin = (area.polygon[0].lat, area.polygon[0].lon)
    poly = Polygon([to_local_xy(p.lat, p.lon, *origin) for p in area.polygon])
    alts = assign_altitude_layers(n_uav, base_alt_m, layer_sep_m)

    one = plan_coverage(area, base_alt_m, overlap_front, overlap_side, speed_mps, camera, origin=origin)
    plans: list[UavPlan] = []
    for i, strip in enumerate(split_polygon_strips(poly, n_uav)):
        if strip.is_empty or strip.geom_type != "Polygon" or strip.area < 1.0:
            plans.append(UavPlan(i, alts[i], None)); continue
        ring = [LatLon(lat=la, lon=lo) for la, lo in (to_latlon(x, y, *origin) for x, y in list(strip.exterior.coords)[:-1])]
        cov = plan_coverage(Area(polygon=ring), alts[i], overlap_front, overlap_side, speed_mps, camera, origin=origin)
        plans.append(UavPlan(i, alts[i], cov))
    t_swarm = max((p.coverage.est_time_s for p in plans if p.coverage), default=0.0)
    return SwarmPlan(plans, one.est_time_s, t_swarm)
