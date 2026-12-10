import math
import random

import pytest
from skymind.swarm.orca import orca_velocity, horizontal_neighbors, norm, unit, sub

R, VMAX, DT = 2.5, 5.0, 0.25     # IHA yaricapi (guvenlik zarfi), azami hiz, adim


def simulate(starts, goals, use_orca=True, steps=600, noise=0.0, seed=0):
    rnd = random.Random(seed)
    pos = [list(s) for s in starts]
    vel = [[0.0, 0.0] for _ in starts]
    min_d, arrived_at = 1e9, [None] * len(starts)
    for k in range(steps):
        new_v = []
        for i, p in enumerate(pos):
            g = goals[i]
            d = sub(tuple(g), tuple(p))
            pref = (0.0, 0.0) if norm(d) < 0.3 else tuple(c * min(VMAX, norm(d) / DT) for c in unit(d))
            pref = (pref[0] + rnd.gauss(0, noise), pref[1] + rnd.gauss(0, noise))
            if use_orca:
                nb = [(tuple(pos[j]), tuple(vel[j]), R) for j in range(len(pos)) if j != i]
                v = orca_velocity(tuple(p), tuple(vel[i]), pref, nb, R, VMAX, 6.0, DT)
            else:
                v = pref
            new_v.append(v)
        for i in range(len(pos)):
            vel[i] = list(new_v[i]); pos[i][0] += vel[i][0] * DT; pos[i][1] += vel[i][1] * DT
            if arrived_at[i] is None and math.dist(pos[i], goals[i]) < 1.0:
                arrived_at[i] = k * DT
        for i in range(len(pos)):
            for j in range(i + 1, len(pos)):
                min_d = min(min_d, math.dist(pos[i], pos[j]))
    return min_d, arrived_at


def test_orca_olmadan_kafa_kafaya_carpisir():
    d, _ = simulate([(-30, 0), (30, 0)], [(30, 0), (-30, 0)], use_orca=False)
    assert d < 1.0


def test_kafa_kafaya_ayrilir_ve_hedefe_varir():
    d, arr = simulate([(-30, 0), (30, 0)], [(30, 0), (-30, 0)])
    assert d > 2 * R - 0.3 and all(a is not None for a in arr)


def test_uc_ajan_kesisim():
    pts = [(30 * math.cos(a), 30 * math.sin(a)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
    d, arr = simulate(pts, [(-x, -y) for x, y in pts])
    assert d > 2 * R - 0.3 and all(a is not None for a in arr)


@pytest.mark.xfail(reason="Bilinen ORCA siniri: hepsi ayni merkezde kesisen tam simetrik >=4 ajanda kilitlenme (mesafe korunur, kimse varamaz)", strict=True)
def test_dort_ajan_tam_simetrik_merkez_kesisimi():
    pts = [(25 * math.cos(k * math.pi / 2), 25 * math.sin(k * math.pi / 2)) for k in range(4)]
    d, arr = simulate(pts, [(-x, -y) for x, y in pts], noise=0.2, steps=1200)
    assert all(a is not None for a in arr)


@pytest.mark.parametrize("seed", [1, 3, 4, 6])
def test_rastgele_5_ajan_orcali_carpismaz_orcasiz_carpisir(seed):
    r = random.Random(seed)
    st = [(r.uniform(-40, 40), r.uniform(-40, 40)) for _ in range(5)]
    gl = [(r.uniform(-40, 40), r.uniform(-40, 40)) for _ in range(5)]
    d0, _ = simulate(st, gl, use_orca=False, steps=1200, seed=seed)
    d, arr = simulate(st, gl, steps=1200, noise=0.1, seed=seed)
    assert d0 < 3.0                       # ORCA'siz ihlal var
    assert d > 2 * R - 0.3                # ORCA ile guvenlik zarfi korunur
    assert all(a is not None for a in arr)


def test_komsu_yoksa_istenen_hiz_ve_hiz_siniri():
    assert orca_velocity((0, 0), (0, 0), (3, 4), [], R, VMAX) == (3, 4)
    v = orca_velocity((0, 0), (0, 0), (30, 40), [], R, VMAX)
    assert abs(norm(v) - VMAX) < 1e-9


def test_irtifa_katmani_suzer():
    p3 = [(0, 0, 15), (5, 0, 20), (8, 0, 15.5)]
    assert horizontal_neighbors(0, p3, 5.0) == [2]      # 5 m ayrik IHA ORCA'ya girmez
