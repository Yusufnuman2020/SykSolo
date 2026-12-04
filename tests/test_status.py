import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("status", Path(__file__).resolve().parent.parent / "tools" / "status.py")
status = importlib.util.module_from_spec(spec); spec.loader.exec_module(status)


def test_agirliklar_100_ve_yuzde_aralikta():
    assert sum(w for _, w, _ in status.PACKAGES) == 100
    assert 0 <= status.overall() <= 100


def test_dogrulanmamis_isler_tam_puan_almaz():
    c = status.counts()
    assert c["partial"] > 0 and status.pct([("x", "partial", "")]) == 50
