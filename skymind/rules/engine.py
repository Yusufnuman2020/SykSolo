"""Deterministik kural motoru. Ilke: 'varsayilan reddet'. LLM ciktisina dogrudan guvenilmez."""
from __future__ import annotations
from dataclasses import dataclass, field
from shapely.geometry import Point, Polygon
from ..schema import MissionPlan, QUESTIONS_TR, missing_fields, Area
from ..geo.local import to_local_xy


@dataclass
class RuleConfig:
    legal_max_alt_m: float = 120.0       # yasal ust sinir
    test_max_alt_m: float = 30.0         # test donemi sinirimiz (yasaldan cok dusuk)
    max_speed_mps: float = 8.0
    max_wind_mps: float = 8.0
    battery_flight_s: float = 12 * 60    # F450 + yuk, tahmini 12-18 dk (alt sinir)
    battery_reserve: float = 0.25        # RTL icin yedek
    geofence_center: tuple[float, float] | None = None  # (lat, lon)
    geofence_radius_m: float = 150.0
    no_fly_zones: list[tuple[float, float, float]] = field(default_factory=list)  # (lat, lon, r_m)


@dataclass
class FlightContext:
    wind_mps: float = 0.0
    home: tuple[float, float] | None = None
    est_flight_s: float | None = None    # planlayicidan gelir


@dataclass
class RuleResult:
    ok: bool
    violations: list[str]
    questions: list[str]


def _points(area: Area) -> list[tuple[float, float]]:
    if area.polygon:
        return [(p.lat, p.lon) for p in area.polygon]
    return [(area.center.lat, area.center.lon)]


def validate(plan: MissionPlan, cfg: RuleConfig, ctx: FlightContext | None = None) -> RuleResult:
    ctx = ctx or FlightContext()
    questions = [QUESTIONS_TR[f] for f in missing_fields(plan)]
    v: list[str] = []

    max_alt = min(cfg.legal_max_alt_m, cfg.test_max_alt_m)
    if plan.altitude_m is not None and plan.altitude_m > max_alt:
        v.append(f"Irtifa {plan.altitude_m:.0f} m > izinli {max_alt:.0f} m")
    if plan.speed_mps is not None and plan.speed_mps > cfg.max_speed_mps:
        v.append(f"Hiz {plan.speed_mps:.1f} m/s > izinli {cfg.max_speed_mps:.1f} m/s")
    if ctx.wind_mps > cfg.max_wind_mps:
        v.append(f"Ruzgar {ctx.wind_mps:.1f} m/s > sinir {cfg.max_wind_mps:.1f} m/s")

    if ctx.est_flight_s is not None:
        usable = cfg.battery_flight_s * (1 - cfg.battery_reserve)
        if ctx.est_flight_s > usable:
            v.append(f"Tahmini sure {ctx.est_flight_s:.0f} s > kullanilabilir batarya {usable:.0f} s (gorev bolunmeli)")

    if cfg.geofence_center is None:
        v.append("Geofence tanimli degil (varsayilan reddet)")
    elif plan.area is not None or plan.target is not None:
        pts = _points(plan.area) if plan.area else [(plan.target.lat, plan.target.lon)]
        o = cfg.geofence_center
        for lat, lon in pts:
            x, y = to_local_xy(lat, lon, o[0], o[1])
            if (x * x + y * y) ** 0.5 > cfg.geofence_radius_m:
                v.append(f"Nokta ({lat:.5f},{lon:.5f}) geofence disinda")
                break
        if plan.area and plan.area.center and plan.area.radius_m:
            x, y = to_local_xy(plan.area.center.lat, plan.area.center.lon, o[0], o[1])
            if (x * x + y * y) ** 0.5 + plan.area.radius_m > cfg.geofence_radius_m:
                v.append("Daire alan geofence disina tasiyor")
        if plan.area and plan.area.polygon:
            poly = Polygon([to_local_xy(p.lat, p.lon, o[0], o[1]) for p in plan.area.polygon])
            for nlat, nlon, nr in cfg.no_fly_zones:
                nx, ny = to_local_xy(nlat, nlon, o[0], o[1])
                if poly.intersects(Point(nx, ny).buffer(nr)):
                    v.append(f"Alan yasak bolge ({nlat:.5f},{nlon:.5f}) ile kesisiyor")

    return RuleResult(ok=not v and not questions, violations=v, questions=questions)
