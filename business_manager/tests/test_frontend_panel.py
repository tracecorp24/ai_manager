"""
LOOP4-13: Panel frontend modüllerinin GERÇEK TARAYICI birim testleri.
Playwright + efemeral porttaki gerçek NautiGraphHandler kullanılır; testler
panel.js modül ağacının (seed/core/features/dashboard/crawler) global
fonksiyonlarını canlı DOM üzerinde çağırır.

Chromium kurulu değilse testler SKIP olur (CI'da playwright install adımı var).
Canlı DB'ye dokunmaz — optout_server testindeki gibi izole DB boot edilir.
"""
import json
import sqlite3
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
import tempfile

import pytest

import database
import server

pw = pytest.importorskip("playwright.sync_api", reason="playwright kurulu değil")


def _chromium_available() -> bool:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            b.close()
        return True
    except Exception:
        return False


CHROMIUM_OK = _chromium_available()


@pytest.fixture(scope="module")
def panel_server():
    db_dir = Path(tempfile.mkdtemp(prefix="nautigraph_fe_"))
    db_file = db_dir / "test_fe.db"
    old_path = database.DB_PATH
    database.DB_PATH = db_file
    database.initialise()

    # seed: panelin REST yolunu gerçek veriyle görmesi için 1 firma
    con = sqlite3.connect(db_file)
    con.execute(
        "INSERT INTO companies (id, legal_name, short_name, normalized_name, nace_code, province, vkn) "
        "VALUES ('cmp-fe', 'Frontend Test A.Ş.', 'FeTest', 'frontend test', '30.12', 'İstanbul', '1000036109')"
    )
    con.commit()
    con.close()

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.NautiGraphHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    yield base
    httpd.shutdown()
    httpd.server_close()
    database.DB_PATH = old_path


@pytest.fixture(scope="module")
def panel_page(panel_server):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(panel_server + "/", wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(1200)
        yield page, errors
        browser.close()


@pytest.mark.skipif(not CHROMIUM_OK, reason="Playwright chromium kurulu değil")
class TestPanelModules:
    def test_all_module_functions_defined(self, panel_page):
        """5 modülün global API'si tarayıcıya ulaşmış olmalı."""
        page, errors = panel_page
        probes = {
            "loadLocalSeedFallback": "panel.seed.js",
            "loadAllData": "panel.js (core)",
            "switchTab": "panel.features.js",
            "applyFilters": "panel.features.js",
            "renderTable": "panel.features.js",
            "renderPanelDashboard": "panel.dashboard.js",
            "pollCrawlerStatus": "panel.crawler.js",
            "renderMasterQueueTable": "panel.crawler.js",
        }
        missing = [
            f"{fn} ({mod})" for fn, mod in probes.items()
            if page.evaluate(f"typeof {fn}") != "function"
        ]
        assert not missing, f"Modül fonksiyonları eksik: {missing}"

    def test_switchtab_changes_dom_and_state(self, panel_page):
        page, errors = panel_page
        page.evaluate("switchTab('lists')")
        active = page.evaluate("activeTab")
        assert active == "lists"
        # aktif görünüm DOM'da görünür, panel görünümü gizli olmalı
        assert page.evaluate(
            "!document.getElementById('view-lists').classList.contains('hidden')"
        )
        assert page.evaluate(
            "document.getElementById('view-panel').classList.contains('hidden')"
        )
        page.evaluate("switchTab('panel')")
        assert page.evaluate("activeTab") == "panel"

    def test_jsonstringify_helper(self, panel_page):
        page, errors = panel_page
        out = page.evaluate("jsonStringify({a: 1, b: 'x'})")
        assert json.loads(out) == {"a": 1, "b": "x"}

    def test_applyfilters_runs_on_backend_data(self, panel_page):
        """REST API'den gelen gerçek veriyle filtre motoru çalıp sonuç üretmeli."""
        page, errors = panel_page
        page.evaluate("applyFilters()")
        filtered = page.evaluate("currentFilteredCompanies.length")
        assert filtered >= 1  # seed'deki cmp-fe görünmeli

    def test_country_flags_constant_loaded(self, panel_page):
        page, errors = panel_page
        keys = page.evaluate("Object.keys(COUNTRY_FLAGS)")
        assert len(keys) >= 5  # 5 ülke x kuyruk motoru

    def test_no_page_errors_after_boot(self, panel_page):
        page, errors = panel_page
        assert errors == [], f"Sayfa JS hataları: {errors}"


@pytest.mark.skipif(not CHROMIUM_OK, reason="Playwright chromium kurulu değil")
class TestPanelUiFlows:
    """LOOP5-15: kullanıcı etkileşim akışları — drawer & crawler modal."""

    def test_open_drawer_populates_fields_from_rest_data(self, panel_page):
        page, errors = panel_page
        page.evaluate("openDrawer('cmp-fe')")
        assert page.evaluate(
            "!document.getElementById('company-drawer').classList.contains('hidden')"
        )
        name = page.evaluate("document.getElementById('drawer-legal-name').textContent")
        badge = page.evaluate("document.getElementById('drawer-nace-badge').textContent")
        assert "Frontend Test A.Ş." in name
        assert "NACE 30.12" in badge
        page.evaluate("closeDrawer()")
        assert page.evaluate(
            "document.getElementById('company-drawer').classList.contains('hidden')"
        )

    def test_open_drawer_unknown_company_is_noop(self, panel_page):
        """Bilinmeyen id: çökmemeli, drawer kapalı kalmalı (kullanıcı deneyimi)."""
        page, errors = panel_page
        page.evaluate("openDrawer('cmp-yok')")
        assert page.evaluate(
            "document.getElementById('company-drawer').classList.contains('hidden')"
        )
        assert errors == []

    def test_crawler_modal_open_close(self, panel_page):
        page, errors = panel_page
        page.evaluate("openCrawlerModal()")
        assert page.evaluate(
            "!document.getElementById('crawler-modal').classList.contains('hidden')"
        )
        page.evaluate("closeCrawlerModal()")
        assert page.evaluate(
            "document.getElementById('crawler-modal').classList.contains('hidden')"
        )
        assert errors == []


@pytest.mark.skipif(not CHROMIUM_OK, reason="Playwright chromium kurulu değil")
class TestPanelCrawlerDeep:
    """LOOP6-20: crawler modal derin akışları — GERÇEK ağ isteği ATILMADAN."""

    def test_submit_crawl_task_payload_and_toast(self, panel_page):
        """submitCrawlTask'ın POST'u route interception ile yakalanır — gerçek
        crawler TETİKLENMEZ (testler asla canlı site taramamalı)."""
        page, errors = panel_page
        captured = {}

        def _capture(route):
            try:
                captured["payload"] = route.request.post_data
            finally:
                # Handler hata bile verse isteği mutlaka sonlandır (test askerisini önle)
                route.fulfill(
                    status=200, content_type="application/json",
                    body=json.dumps({"ok": True, "job_id": "j-mock", "message": "mock"}),
                )

        page.route("**/api/crawler/start", _capture)
        page.evaluate("openCrawlerModal()")
        page.evaluate("submitCrawlTask()")
        page.wait_for_timeout(500)
        assert captured, "POST /api/crawler/start hiç yapılmadı"
        payload = json.loads(captured["payload"])
        assert "country" in payload and "sources" in payload
        assert payload["target_count"] >= 1
        # toast başarı bildirimi görünür olmalı
        toast_text = page.evaluate(
            "document.getElementById('toast-container')?.textContent || ''"
        )
        assert "tarama kuyruğu başlatıldı" in toast_text

    def test_load_master_queue_populates_from_api(self, panel_page):
        """İzole DB'nin kuyruğu REST'ten gelip tabloya basılmalı (LOOP6-21 sonrası
        default 'Tümü' filtresi artık gerçek 'Tümü' — bozuk literal filtresiz)."""
        page, errors = panel_page
        page.evaluate("openCrawlerModal()")
        page.evaluate("loadMasterQueue()")
        page.wait_for_timeout(600)
        jobs = page.evaluate("ALL_QUEUE_JOBS.length")
        assert jobs > 0, "Kuyruk modalı boş — default filtre yine bozuk olabilir"
        rows = page.evaluate("document.querySelectorAll('#modal-jobs-tbody tr').length")
        assert rows > 0

    def test_filter_queue_by_country(self, panel_page):
        page, errors = panel_page
        page.evaluate("openCrawlerModal()")
        # select'in ilk gerçek ülke seçeneğini al ('Tümü' olmayan ilk değer)
        chosen = page.evaluate(
            "Array.from(document.getElementById('queue-filter-country').options)"
            ".map(o => o.value).find(v => v !== 'Tümü')"
        )
        assert chosen, "Ülke seçeneği bulunamadı"
        page.evaluate(f"loadMasterQueue({json.dumps(chosen)})")
        page.wait_for_timeout(600)
        countries = set(page.evaluate("ALL_QUEUE_JOBS.map(j => j.country)"))
        assert countries == {chosen}

    def test_render_parallel_workers_ui_custom(self, panel_page):
        page, errors = panel_page
        page.evaluate(
            "renderParallelWorkersUI([{worker_id: 1, country: 'Türkiye', city: 'İstanbul',"
            " industry: 'Yat', status: 'crawling', crawled: 42, target: 100, progress_pct: 42}])"
        )
        html = page.evaluate(
            "document.getElementById('parallel-workers-container').innerHTML"
        )
        assert "Türkiye" in html
        assert "42" in html
        assert "animate-pulse" in html  # crawling durum göstergesi
        assert errors == []
