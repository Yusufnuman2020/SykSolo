"""Planlanan rota ile gerceklesen iz karsilastirmasi (rota sapmasi, m)."""
from __future__ import annotations
import math
from dataclasses import dataclass

from shapely.geometry import LineString, Point

from ..geo.local import to_local_xy


@dataclass
class Deviation:
    max_m: float
    mean_m: float
    rms_m: float
    n: int


def route_deviation(planned: list[tuple[float, float]], actual: list[tuple[float, float]],
                    origin: tuple[float, float] | None = None) -> Deviation:
    """Gerceklesen her noktanin planlanan polyline'a en kisa mesafesi (cross-track). Girdi: (lat, lon)."""
    origin = origin or planned[0]
    line = LineString([to_local_xy(la, lo, *origin) for la, lo in planned])
    d = [line.distance(Point(*to_local_xy(la, lo, *origin))) for la, lo in actual]
    if not d:
        return Deviation(math.nan, math.nan, math.nan, 0)
    return Deviation(max(d), sum(d) / len(d), math.sqrt(sum(x * x for x in d) / len(d)), len(d))
