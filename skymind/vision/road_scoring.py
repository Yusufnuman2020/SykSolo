"""Yol merkez cizgisi -> 10 m kesimler -> hasar eslestirme -> 0-100 skor -> 4 sinif -> GeoJSON.
Skor ASTM D6433 PCI mantigindan ESINLENEN basitlestirilmis bir yaklasimdir; resmi PCI DEGILDIR.
Agirliklar ve esikler baslangic degerleridir, elle etiketli kesimlerle kalibre edilmelidir."""
from __future__ import annotations
from dataclasses import dataclass, field

from shapely.geometry import LineString, Point

from ..geo.local import to_latlon

DAMAGE_WEIGHTS = {"cukur": 3.0, "timsah_catlak": 2.0, "enine_catlak": 1.0, "boyuna_catlak": 0.7}
SATURATION = 0.10        # agirlikli hasar alani orani bu degere ulasinca skor 0
BIG_POTHOLE_M2 = 0.15    # bu alan ustu cukur varsa sinif en az 'onarim_onerilir'
CLASS_COLORS = {"iyi": "#2e7d32", "orta": "#f9a825", "onarim_onerilir": "#ef6c00", "acil_onarim": "#c62828"}
_ORDER = ["iyi", "orta", "onarim_onerilir", "acil_onarim"]


@dataclass
class RoadDamage:
    x: float
    y: float
    cls: str
    area_m2: float


@dataclass
class Segment:
    idx: int
    line: LineString
    damages: list[RoadDamage] = field(default_factory=list)
    score: float = 100.0
    label: str = "iyi"


def segment_centerline(coords_xy: list[tuple[float, float]], seg_len: float = 10.0) -> list[Segment]:
    line = LineString(coords_xy)
    n = max(1, round(line.length / seg_len))
    step = line.length / n
    segs = []
    for i in range(n):
        a, b = line.interpolate(i * step), line.interpolate((i + 1) * step)
        mid = [line.interpolate(i * step + (step * k / 4)).coords[0] for k in range(5)]
        segs.append(Segment(i, LineString([a.coords[0], *mid[1:-1], b.coords[0]])))
    return segs


def label_from_score(score: float) -> str:
    return "iyi" if score >= 75 else "orta" if score >= 50 else "onarim_onerilir" if score >= 25 else "acil_onarim"


def score_segments(segs: list[Segment], damages: list[RoadDamage], road_width_m: float = 6.0,
                   max_match_m: float = 6.0) -> list[Segment]:
    for s in segs:
        s.damages = []
    for d in damages:
        p = Point(d.x, d.y)
        best = min(segs, key=lambda s: s.line.distance(p))
        if best.line.distance(p) <= max_match_m:
            best.damages.append(d)
    for s in segs:
        area = max(s.line.length * road_width_m, 1e-6)
        density = sum(DAMAGE_WEIGHTS.get(d.cls, 1.0) * d.area_m2 for d in s.damages) / area
        s.score = round(100.0 * (1 - min(1.0, density / SATURATION)), 1)
        s.label = label_from_score(s.score)
        if any(d.cls == "cukur" and d.area_m2 >= BIG_POTHOLE_M2 for d in s.damages):
            if _ORDER.index(s.label) < _ORDER.index("onarim_onerilir"):
                s.label = "onarim_onerilir"
    return segs


def repair_list(segs: list[Segment]) -> list[Segment]:
    """Onarim onceligine gore (en dusuk skor once)."""
    return sorted([s for s in segs if s.label in ("onarim_onerilir", "acil_onarim")], key=lambda s: s.score)


def to_geojson(segs: list[Segment], origin: tuple[float, float]) -> dict:
    feats = []
    for s in segs:
        coords = [list(reversed(to_latlon(x, y, *origin))) for x, y in s.line.coords]   # GeoJSON: [lon, lat]
        feats.append({"type": "Feature",
                      "geometry": {"type": "LineString", "coordinates": coords},
                      "properties": {"segment": s.idx, "score": s.score, "class": s.label,
                                     "color": CLASS_COLORS[s.label], "damage_count": len(s.damages)}})
    return {"type": "FeatureCollection", "features": feats}
