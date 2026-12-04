"""Dashboard'u gercek (headless) Chromium'da acar. Playwright + tarayici yoksa atlanir."""
import functools, http.server, threading
from pathlib import Path
import pytest

pw = pytest.importorskip("playwright.sync_api")
STATIC = Path(__file__).resolve().parent.parent / "skymind" / "dashboard" / "static"


@pytest.fixture()
def server():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(STATIC))
    h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def test_yol_katmani_cizilir(server):
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:   # tarayici yuklu degil
            pytest.skip(f"chromium yok: {e}")
        page = b.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"{server}/?data=roads.geojson")
        page.wait_for_function("window.__loaded !== undefined", timeout=10000)
        n_geo = len(__import__("json").loads((STATIC / "roads.geojson").read_text())["features"])
        assert page.evaluate("window.__loaded") == n_geo
        assert page.locator("svg path.leaflet-interactive").count() == n_geo      # kesimler gercekten cizildi
        colors = set(page.eval_on_selector_all("svg path.leaflet-interactive", "els=>els.map(e=>e.getAttribute('stroke'))"))
        assert colors <= {"#2e7d32", "#f9a825", "#ef6c00", "#c62828"} and len(colors) >= 2
        assert not errors
        b.close()
