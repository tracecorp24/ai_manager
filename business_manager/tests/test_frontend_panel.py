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


@pytest.mark.skipif(not CHROMIUM_OK, reason="Playwright chromium kurulu değil")
class TestPanelDashboard:
    """LOOP7-22: dashboard modülü (panel.dashboard.js) test kapsamı."""

    def test_generate_fallback_panel_data_from_rest_companies(self, panel_page):
        """REST'ten gelen gerçek COMPANIES listesinden fallback analytics türetmeli."""
        page, errors = panel_page
        page.evaluate("generateFallbackPanelData()")
        active = page.evaluate("PANEL_ANALYTICS_DATA.kpis.active_in_pool")
        total = page.evaluate("PANEL_ANALYTICS_DATA.kpis.total_companies")
        assert active >= 1          # seed firması sayıldı
        assert total > 0
        assert page.evaluate(
            "PANEL_ANALYTICS_DATA.country_distribution.length"
        ) >= 5

    def test_render_panel_dashboard_populates_kpi_cards(self, panel_page):
        page, errors = panel_page
        page.evaluate("generateFallbackPanelData(); renderPanelDashboard(PANEL_ANALYTICS_DATA)")
        total_txt = page.evaluate(
            "document.getElementById('card-total-companies').textContent"
        )
        assert total_txt.strip() != ""
        updated = page.evaluate(
            "document.getElementById('panel-updated-time').textContent"
        )
        assert ":" in updated  # saat formatı
        assert errors == []

    def test_render_daily_histogram_bars_and_table(self, panel_page):
        page, errors = panel_page
        flow = [
            {"date": "D1", "new_companies": 100, "total_fetched": 300},
            {"date": "D2", "new_companies": 250, "total_fetched": 900},
            {"date": "D3", "new_companies": 500, "total_fetched": 1500},
        ]
        page.evaluate(f"renderDailyHistogram({json.dumps(flow, ensure_ascii=False)})")
        bars = page.evaluate(
            "document.querySelectorAll('#daily-histogram-container > div').length"
        )
        rows = page.evaluate(
            "document.querySelectorAll('#daily-table-tbody tr').length"
        )
        assert bars == 3
        assert rows == 3

    def test_render_country_donut_legend_and_center(self, panel_page):
        page, errors = panel_page
        countries = [
            {"country": "Türkiye", "count": 10, "percent": 66.6, "color": "#06b6d4"},
            {"country": "Almanya", "count": 5, "percent": 33.4, "color": "#ec4899"},
        ]
        page.evaluate(
            f"renderCountryDonut({json.dumps(countries, ensure_ascii=False)}, 15)"
        )
        center = page.evaluate(
            "document.getElementById('donut-center-total').textContent"
        )
        assert center.replace(".", "") == "15"
        legend_items = page.evaluate(
            "document.querySelectorAll('#country-legend-container > div, "
            "#country-legend-container > span').length"
        )
        assert legend_items >= 2
        assert errors == []


@pytest.mark.skipif(not CHROMIUM_OK, reason="Playwright chromium kurulu değil")
class TestPanelSeedFallback:
    """LOOP7-23: onarılan seed verisi panelde GERÇEKTEN render ediliyor mu?"""

    def test_offline_fallback_renders_repaired_seed_data(self, panel_page):
        """Backend'e /api/dashboard erişimi engellenir → panel.js yerel seed'e
        düşer → demo verisi tabloya basılır. LOOP6-21 öncesi bu metinler
        cp857-mojibake idi; artık düzgün Türkçe görünmeli."""
        page, errors = panel_page

        def _abort(route):
            route.abort()

        page.route("**/api/dashboard", _abort)
        try:
            page.evaluate("loadAllData()")
            page.wait_for_timeout(400)
            count = page.evaluate("COMPANIES.length")
            # panel.seed.js fallback: 10 demo firma (onarılmış Türkçe isimlerle)
            assert count == 10, f"Seed fallback yüklenmedi (COMPANIES={count})"
            page.evaluate("switchTab('discovery'); applyFilters()")
            page.wait_for_timeout(300)
            table_text = page.evaluate(
                "document.getElementById('view-discovery').innerText"
            )
            # Mojibake kalıntısı kullanıcıya GÖRÜNMEMELİ
            for marker in ("├", "─", "┼", "Ã", "Â"):
                assert marker not in table_text, f"DOM'da mojibake marker kaldı: {marker}"
            # Onarılan örnek firma adı gerçekten görünmeli
            assert "MÜHENDİSLİK" in table_text or "AEGEAN" in table_text
        finally:
            page.unroute("**/api/dashboard")
        assert errors == []


@pytest.mark.skipif(not CHROMIUM_OK, reason="Playwright chromium kurulu değil")
class TestCrmKanban:
    """LOOP11-31 + LOOP14-34: CRM kanban akışı — select ile aşama değişimi
    (gerçek PATCH). LOOP14-34 sonrası id'ler slug'lı (col-count-yeni vs.);
    boşluklu/egik çizgili id'ler YOK — CSS seçicileri her aşamada güvenli."""

    def test_kanban_columns_and_seed_counts(self, panel_page):
        page, errors = panel_page
        page.evaluate("switchTab('crm')")
        page.evaluate("renderCRMDeals()")
        yeni_count = page.evaluate("document.getElementById('col-count-yeni').textContent")
        assert int(yeni_count) >= 1  # seed: deal-01 'Yeni' aşamasında
        cards = page.evaluate(
            "document.querySelectorAll('#col-cards-yeni .glass-panel').length"
        )
        assert cards >= 1

    def test_kanban_stage_ids_are_slugged(self, panel_page):
        """LOOP14-34: aşama → slug dönüşümü + DOM'da boşluklu/egik id kalmamalı."""
        page, errors = panel_page
        cases = page.evaluate(
            "[['Yeni','yeni'],['İletişim Kuruldu','iletisim-kuruldu'],"
            "['Demo/Keşif','demo-kesif'],['Teklif Verildi','teklif-verildi'],"
            "['Kazanıldı','kazanildi']].map(([s, want]) => "
            "[kanbanStageId(s), want])"
        )
        for got, want in cases:
            assert got == want, f"slug uyusmadi: {got!r} != {want!r}"
        bad = page.evaluate(
            "Array.from(document.querySelectorAll('[id^=\"col-\"]'))"
            ".map(e => e.id).filter(id => /[ /]/.test(id))"
        )
        assert bad == []

    def test_stage_change_via_select_moves_card(self, panel_page):
        """Kullanıcı kartın aşama select'ini değiştirir → PATCH /api/crm/deals →
        kart sütun değişir (gerçek REST döngüsü, izole DB)."""
        page, errors = panel_page
        page.evaluate("switchTab('crm')")
        page.evaluate("renderCRMDeals()")
        before = page.evaluate("document.getElementById('col-count-yeni').textContent")
        # 'Yeni' sütunundaki ilk kartın select'ini değiştir
        page.select_option("#col-cards-yeni select >> nth=0", "İletişim Kuruldu")
        page.wait_for_timeout(800)  # PATCH + refetch + rerender otuşu
        after = page.evaluate("document.getElementById('col-count-yeni').textContent")
        moved = page.evaluate(
            "document.getElementById('col-count-iletisim-kuruldu').textContent"
        )
        assert int(after) == int(before) - 1
        assert int(moved) >= 1

    def test_move_back_to_yeni(self, panel_page):
        """Geri taşıma da aynı akışla çalışmalı (yeniden yüklendikten sonra).
        LOOP14-34: slug'lı id sayesinde artık düz CSS seçici yeterli."""
        page, errors = panel_page
        page.evaluate("loadAllData(); switchTab('crm'); renderCRMDeals()")
        page.wait_for_timeout(600)
        page.select_option("#col-cards-iletisim-kuruldu select >> nth=0", "Yeni")
        page.wait_for_timeout(800)
        yeni = page.evaluate("document.getElementById('col-count-yeni').textContent")
        assert int(yeni) >= 1
        assert errors == []


@pytest.mark.skipif(not CHROMIUM_OK, reason="Playwright chromium kurulu değil")
class TestDedupHealthUi:
    """LOOP17-37: health sekmesinde dedup merge/reject akışının kullanıcı
    görünürü kanıtı — LOOP15-35 (gerçek merge) + LOOP16-36 (id'li besleme)
    zincirinin UI halkası. State doğrudan set edilir (loadAllData belirsizliği
    yok); tek ağ etkileşimi POST interception — canlı DB'ye ASLA yazılmaz."""

    _PENDING_ROW = {
        "id": "dq-ui-1",
        "similarity": 0.93,
        "reason": "VKN Kesin Eşleşme",
        "status": "pending",
        "left": {"name": "Deniz Açı Denizcilik A.Ş.", "source": "Ticaret Sicili", "address": "Tuzla/İstanbul"},
        "right": {"name": "Deniz Açı Deniz. A.Ş.", "source": "Web", "address": ""},
    }

    def _render_with(self, page, rows):
        """DEDUP_QUEUE'ı doğrudan set edip health sekmesini render eder.
        Önceki test sınıflarının açık bıraktığı modal/drawer kapatılır —
        overlay aksi halde click'i bloklar (dosya-geneli koşum bulgusu)."""
        page.evaluate(
            "if (typeof closeCrawlerModal === 'function') closeCrawlerModal(); "
            "if (typeof closeDrawer === 'function') closeDrawer();"
        )
        page.evaluate(
            f"switchTab('health'); DEDUP_QUEUE = {json.dumps(rows, ensure_ascii=False)}; "
            f"renderDedupQueue()"
        )

    def test_health_tab_renders_pending_card(self, panel_page):
        page, errors = panel_page
        self._render_with(page, [self._PENDING_ROW])
        count = page.evaluate("document.getElementById('health-queue-count').textContent")
        badge = page.evaluate("document.getElementById('nav-queue-badge').textContent")
        card_html = page.evaluate(
            "document.getElementById('dedup-queue-container').innerHTML"
        )
        assert "çift" in count.lower()
        assert badge == "1"
        assert "Deniz Açı Denizcilik A.Ş." in card_html   # sol taraf
        assert "Deniz Açı Deniz. A.Ş." in card_html       # sağ taraf
        assert "%93" in card_html                          # benzerlik rozeti
        assert "VKN Kesin Eşleşme" in card_html            # insan-okur kural
        assert errors == []

    def test_merge_button_posts_and_clears_card(self, panel_page):
        page, errors = panel_page
        posts = []

        def _fake_action(route):
            posts.append(route.request.post_data)
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps({"ok": True, "merged_companies": 1}))

        self._render_with(page, [self._PENDING_ROW])
        page.route("**/api/health/dedup-action", _fake_action)
        try:
            # Kullanıcı 'Birleştir' butonuna tıklıyor
            page.click("#dedup-queue-container button:has-text('Birleştir')")
            page.wait_for_timeout(500)
            assert len(posts) == 1
            payload = json.loads(posts[0])
            assert payload == {"id": "dq-ui-1", "action": "merge"}
            badge = page.evaluate("document.getElementById('nav-queue-badge').textContent")
            assert badge == "0"                                # kart listeden düştü
            toast_text = page.evaluate(
                "document.getElementById('toast-container').innerText"
            )
            assert "Birleştirildi" in toast_text
        finally:
            page.unroute("**/api/health/dedup-action")
        assert errors == []

    def test_reject_button_posts_reject_action(self, panel_page):
        page, errors = panel_page
        posts = []

        def _fake_action(route):
            posts.append(route.request.post_data)
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps({"ok": True, "merged_companies": 0}))

        self._render_with(page, [self._PENDING_ROW])
        page.route("**/api/health/dedup-action", _fake_action)
        try:
            page.click("#dedup-queue-container button:has-text('Ayrı Firma')")
            page.wait_for_timeout(500)
            payload = json.loads(posts[0])
            assert payload == {"id": "dq-ui-1", "action": "reject"}
            toast_text = page.evaluate(
                "document.getElementById('toast-container').innerText"
            )
            assert "Reddedildi" in toast_text
        finally:
            page.unroute("**/api/health/dedup-action")
        assert errors == []

    def test_empty_queue_shows_clean_state(self, panel_page):
        page, errors = panel_page
        self._render_with(page, [])
        text = page.evaluate(
            "document.getElementById('dedup-queue-container').innerText"
        )
        assert "tekilleştirildi" in text.lower()
        assert errors == []
