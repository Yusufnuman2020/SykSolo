"""ORCA (Optimal Reciprocal Collision Avoidance), 2B. van den Berg vd. 2011; yapi RVO2 kutuphanesindeki
dogrusal programlama cozumunu izler (ajan-ajan; engel yok). Yer istasyonunda MERKEZI hiz duzeltmesi olarak kullanilir:
her IHA icin istenen hiz (hedefe) verilir, carpismayan en yakin hiz dondurulur.
Birimler: metre, saniye. Yatay duzlem; dikey ayrim icin `horizontal_neighbors` ile irtifa katmani suzulur."""
from __future__ import annotations
import math
from dataclasses import dataclass

EPS = 1e-5
Vec = tuple[float, float]


def dot(a: Vec, b: Vec) -> float: return a[0] * b[0] + a[1] * b[1]
def det(a: Vec, b: Vec) -> float: return a[0] * b[1] - a[1] * b[0]
def add(a: Vec, b: Vec) -> Vec: return (a[0] + b[0], a[1] + b[1])
def sub(a: Vec, b: Vec) -> Vec: return (a[0] - b[0], a[1] - b[1])
def mul(a: Vec, s: float) -> Vec: return (a[0] * s, a[1] * s)
def norm(a: Vec) -> float: return math.hypot(a[0], a[1])
def unit(a: Vec) -> Vec:
    n = norm(a)
    return (a[0] / n, a[1] / n) if n > 0 else (0.0, 0.0)


@dataclass
class Line:
    point: Vec
    direction: Vec


def _lp1(lines, line_no, radius, opt, direction_opt):
    ln = lines[line_no]
    dp = dot(ln.point, ln.direction)
    disc = dp * dp + radius * radius - dot(ln.point, ln.point)
    if disc < 0:
        return False, None
    sq = math.sqrt(disc)
    t_left, t_right = -dp - sq, -dp + sq
    for i in range(line_no):
        denom = det(ln.direction, lines[i].direction)
        numer = det(lines[i].direction, sub(ln.point, lines[i].point))
        if abs(denom) <= EPS:
            if numer < 0:
                return False, None
            continue
        t = numer / denom
        if denom >= 0:
            t_right = min(t_right, t)
        else:
            t_left = max(t_left, t)
        if t_left > t_right:
            return False, None
    if direction_opt:
        t = t_right if dot(opt, ln.direction) > 0 else t_left
    else:
        t = max(t_left, min(t_right, dot(ln.direction, sub(opt, ln.point))))
    return True, add(ln.point, mul(ln.direction, t))


def _lp2(lines, radius, opt, direction_opt):
    if direction_opt:
        result = mul(opt, radius)
    elif norm(opt) > radius:
        result = mul(unit(opt), radius)
    else:
        result = opt
    for i, ln in enumerate(lines):
        if det(ln.direction, sub(ln.point, result)) > 0:     # i. kisit ihlal ediliyor
            ok, new = _lp1(lines, i, radius, opt, direction_opt)
            if not ok:
                return i, result
            result = new
    return len(lines), result


def _lp3(lines, begin, radius, result):
    """Kisitlar birlikte saglanamiyorsa: en kucuk ihlali (penetrasyonu) azalt."""
    distance = 0.0
    for i in range(begin, len(lines)):
        if det(lines[i].direction, sub(lines[i].point, result)) > distance:
            proj = []
            for j in range(i):
                d = det(lines[i].direction, lines[j].direction)
                if abs(d) <= EPS:
                    if dot(lines[i].direction, lines[j].direction) > 0:
                        continue
                    point = mul(add(lines[i].point, lines[j].point), 0.5)
                else:
                    s = det(lines[j].direction, sub(lines[i].point, lines[j].point)) / d
                    point = add(lines[i].point, mul(lines[i].direction, s))
                proj.append(Line(point, unit(sub(lines[j].direction, lines[i].direction))))
            fail, new = _lp2(proj, radius, (-lines[i].direction[1], lines[i].direction[0]), True)
            if fail == len(proj):
                result = new
            distance = det(lines[i].direction, sub(lines[i].point, result))
    return result


def orca_line(pos: Vec, vel: Vec, radius: float, npos: Vec, nvel: Vec, nradius: float,
              time_horizon: float, time_step: float) -> Line:
    rel_p, rel_v = sub(npos, pos), sub(vel, nvel)
    dist_sq = dot(rel_p, rel_p)
    cr = radius + nradius
    cr_sq = cr * cr
    inv_th = 1.0 / time_horizon
    if dist_sq > cr_sq:
        w = sub(rel_v, mul(rel_p, inv_th))
        w_sq = dot(w, w)
        d1 = dot(w, rel_p)
        if d1 < 0 and d1 * d1 > cr_sq * w_sq:               # kesik dairenin uzerine izdusum
            wl = math.sqrt(w_sq)
            uw = (w[0] / wl, w[1] / wl)
            direction = (uw[1], -uw[0])
            u = mul(uw, cr * inv_th - wl)
        else:                                                # koninin bacagina izdusum
            leg = math.sqrt(dist_sq - cr_sq)
            if det(rel_p, w) > 0:
                direction = ((rel_p[0] * leg - rel_p[1] * cr) / dist_sq, (rel_p[0] * cr + rel_p[1] * leg) / dist_sq)
            else:
                direction = (-(rel_p[0] * leg + rel_p[1] * cr) / dist_sq, -(-rel_p[0] * cr + rel_p[1] * leg) / dist_sq)
            u = sub(mul(direction, dot(rel_v, direction)), rel_v)
    else:                                                    # zaten cakisma: bir adimda ayir
        inv_ts = 1.0 / time_step
        w = sub(rel_v, mul(rel_p, inv_ts))
        wl = norm(w)
        uw = (w[0] / wl, w[1] / wl) if wl > 0 else (1.0, 0.0)
        direction = (uw[1], -uw[0])
        u = mul(uw, cr * inv_ts - wl)
    return Line(add(vel, mul(u, 0.5)), direction)           # karsilikli sorumluluk: yarisi bu ajanda


def orca_velocity(pos: Vec, vel: Vec, pref_vel: Vec, neighbors: list[tuple[Vec, Vec, float]], radius: float,
                  max_speed: float, time_horizon: float = 6.0, time_step: float = 0.25, bias_deg: float = 5.0) -> Vec:
    """neighbors: [(konum, hiz, yaricap), ...]. Donus: kisitlari saglayan, pref_vel'e en yakin hiz.

    bias_deg: komsu varken istenen hizi saga dondurur ("sagdan gec"). Tam simetrik karsilasmada (kafa kafaya) saf ORCA
    iki ajani yuz yuze durdurur (bilinen kilitlenme); RVO2 ornekleri bunu rastgele tedirginlikle kirar, burada deterministik."""
    if neighbors and bias_deg:
        a = math.radians(-bias_deg)                      # NED/yerel eksende saat yonu
        pref_vel = (pref_vel[0] * math.cos(a) - pref_vel[1] * math.sin(a), pref_vel[0] * math.sin(a) + pref_vel[1] * math.cos(a))
    lines = [orca_line(pos, vel, radius, p, v, r, time_horizon, time_step) for p, v, r in neighbors]
    fail, result = _lp2(lines, max_speed, pref_vel, False)
    if fail < len(lines):
        result = _lp3(lines, fail, max_speed, result)
    return result


def horizontal_neighbors(i: int, positions3d: list[tuple[float, float, float]], vertical_sep_m: float) -> list[int]:
    """Yalnizca dikey ayrimi yetersiz (< vertical_sep_m) olan IHA'lar ORCA'ya girer; irtifa katmani ayrimi zaten saglar."""
    return [j for j in range(len(positions3d)) if j != i and abs(positions3d[j][2] - positions3d[i][2]) < vertical_sep_m]
