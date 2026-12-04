"""Yer merkezli suru: alan bolme, yol kesimi dagitimi, yeniden atama, irtifa katmanlari.
Dagitik lider secimi YOKTUR (rapordaki bilincli sinirlama)."""
from __future__ import annotations
import math
from dataclasses import dataclass, field

from shapely.geometry import Polygon, box


def split_polygon_strips(poly: Polygon, n: int) -> list[Polygon]:
    """Alani x ekseninde esit ALANLI n seride boler (ikili aramayla)."""
    minx, miny, maxx, maxy = poly.bounds
    total, cuts, lo = poly.area, [minx], minx
    for k in range(1, n):
        a, b = lo, maxx
        for _ in range(40):
            m = (a + b) / 2
            if poly.intersection(box(minx - 1, miny - 1, m, maxy + 1)).area < total * k / n:
                a = m
            else:
                b = m
        cuts.append((a + b) / 2)
    cuts.append(maxx)
    return [poly.intersection(box(cuts[i], miny - 1, cuts[i + 1], maxy + 1)) for i in range(n)]


def assign_altitude_layers(n: int, base_m: float, sep_m: float = 5.0) -> list[float]:
    return [base_m + i * sep_m for i in range(n)]


@dataclass
class UavState:
    id: str
    pos: tuple[float, float]
    budget_s: float                 # kalan kullanilabilir ucus suresi
    segments: list[int] = field(default_factory=list)
    failed: bool = False


def _seg_time(seg_xy: tuple[tuple[float, float], tuple[float, float]], pos, speed: float) -> float:
    a, b = seg_xy
    return (math.dist(pos, a) + math.dist(a, b)) / speed


def assign_segments(segs_xy: list[tuple[tuple[float, float], tuple[float, float]]], uavs: list[UavState],
                    speed_mps: float, only: set[int] | None = None) -> list[int]:
    """En yakin komsu sezgisi: her tur en fazla is kalan IHA siradaki en yakin kesimi alir.
    Batarya yetmeyen kesimler atanamaz; atanamayanlarin indeksi dondurulur."""
    todo = set(range(len(segs_xy))) if only is None else set(only)
    active = [u for u in uavs if not u.failed]
    progress = True
    while todo and progress:
        progress = False
        for u in sorted(active, key=lambda u: len(u.segments)):
            cur = u.pos if not u.segments else segs_xy[u.segments[-1]][1]
            best = min(todo, key=lambda i: math.dist(cur, segs_xy[i][0]), default=None)
            if best is None:
                break
            t = _seg_time(segs_xy[best], cur, speed_mps)
            if t <= u.budget_s:
                u.segments.append(best)
                u.budget_s -= t
                todo.discard(best)
                progress = True
    return sorted(todo)


def reassign_on_failure(segs_xy, uavs: list[UavState], failed_id: str, done: set[int],
                        speed_mps: float) -> list[int]:
    """Arizali/bataryasi biten IHA'nin tamamlanmamis kesimlerini digerlerine devreder."""
    failed = next(u for u in uavs if u.id == failed_id)
    failed.failed = True
    orphan = {i for i in failed.segments if i not in done}
    failed.segments = [i for i in failed.segments if i in done]
    return assign_segments(segs_xy, uavs, speed_mps, only=orphan)
