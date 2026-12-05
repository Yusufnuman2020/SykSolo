import pytest
from skymind.geo.local import to_latlon
from skymind.mission.analysis import route_deviation

O = (39.9, 32.85)


def ll(x, y):
    return to_latlon(x, y, *O)


def test_sapma_sifir_ve_bilinen():
    plan = [ll(0, 0), ll(100, 0)]
    assert route_deviation(plan, [ll(10, 0), ll(50, 0)], O).max_m == pytest.approx(0, abs=1e-6)
    d = route_deviation(plan, [ll(10, 2), ll(50, -4)], O)
    assert d.max_m == pytest.approx(4, abs=1e-3) and d.mean_m == pytest.approx(3, abs=1e-3) and d.n == 2


def test_bos_iz():
    import math
    assert math.isnan(route_deviation([ll(0, 0), ll(1, 0)], [], O).max_m)
