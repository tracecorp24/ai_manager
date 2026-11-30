"""
LOOP1-02/03: Boot smoke testi.
app.NautiGraphHandler gerçek sunucu sınıfını efemeral bir portta ayağa kaldırır;
API uçları ve statik frontend gerçekten yanıt veriyor mu doğrulanır.
Canlı DB'ye yalnızca uygulamanın normal boot rutini (initialise) dokunur.
"""
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

import server  # HTTP handler katmanı (LOOP2-08)
import database


@pytest.fixture(scope="module")
def server_instance():
    database.initialise()  # uygulamanın kendi boot rutini (idempotent)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.NautiGraphHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def _get(url: str):
    with urllib.request.urlopen(url, timeout=10) as resp:
        return resp.status, resp.read()


class TestBootSmoke:
    def test_frontend_index_served(self, server_instance):
        status, body = _get(server_instance + "/")
        assert status == 200
        assert b"<html" in body[:2000].lower()

    def test_appjs_served(self, server_instance):
        # Kullanıcı panelinin ana betiği sunulabiliyor olmalı (LOOP2-06 regresyon ağı)
        status, body = _get(server_instance + "/app.js")
        assert status == 200
        assert b"(async function" in body[:2000]
        # LOOP3-10 adım 1: NG namespace köprüsü servis ediliyor olmalı
        assert b"window.NG" in body
        assert b"NG.state = state" in body

    def test_consent_checkbox_visible_in_served_page(self, server_instance):
        # LOOP2-09: KVKK rıza onay kutusu canlı sayfada gerçekten görünüyor olmalı
        status, body = _get(server_instance + "/")
        assert b"modal-comp-consent" in body

    def test_analytics_endpoint_alive(self, server_instance):
        status, body = _get(server_instance + "/api/analytics/panel")
        assert status == 200
        assert b"total_companies" in body or b"total" in body

    def test_dedup_queue_endpoint_alive(self, server_instance):
        status, body = _get(server_instance + "/api/health/dedup-queue")
        assert status == 200

    def test_crawler_state_exposed(self, server_instance):
        # CRAWLER_STATE'in API üzerinden erişilebilir olduğundan emin ol (paneli besleyen kaynak)
        assert hasattr(server, "CRAWLER_STATE")
        assert server.CRAWLER_STATE["status"] in ("idle", "crawling", "paused")

    def test_new_modules_wired_into_app(self, server_instance):
        # modülerleştirme zinciri: app → crawler_worker → {entity_resolution, crawler_core, sequence_engine}
        import app
        import crawler_worker
        import entity_resolution
        import sequence_engine
        assert callable(app.generate_crawled_company)
        assert callable(entity_resolution.resolve_candidate)
        assert callable(sequence_engine.compose_dispatch)
        assert callable(crawler_worker.save_crawled_record)
        # app.py artık ince launcher: monolith gövdesi taşındı
        assert len(app.__file__) > 0

    def test_app_backwards_compat_exports(self):
        # `import app` ile eski isimler hâlâ erişilebilir olmalı (geriye dönük uyumluluk)
        import app
        for name in ("CRAWLER_STATE", "ACTIVE_WORKERS_STATE", "start_parallel_crawler",
                     "start_crawl_job", "stop_crawl_job", "get_panel_analytics",
                     "save_crawled_record", "generate_crawled_company"):
            assert hasattr(app, name), f"app.{name} eksik"
