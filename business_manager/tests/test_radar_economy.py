"""
LOOP22-43: RADAR kaynak verimliliği testleri — "çok az kaynak tüketen radar".

Canlı ölçüm bulguları bu paketi doğurdu:
1. Worker'lar kuyruk boşalınca thread'i TERK EDİYORDU (3/5 degradasyon) →
   radar açıkken idle-park: thread bekler, kuyruk dolunca kaldığı yerden devam.
2. Radar dalgalarında web_crawl → sentetik domain → garantili DNS-fail
   3'lü retry storm → web_crawl dalgalardan çıkarıldı.
3. Radar delay 1.2 sn → 6.0 sn (arka plan tempolu, ~5x az CPU/ağ).
4. Watchdog TÜM ölümü bekliyordu → per-country onarım.
"""
import json
import sqlite3
import threading
import time
import unittest.mock as mock

import pytest

import crawler_worker


class TestRadarEconomy:

    def test_radar_waves_exclude_web_crawl(self, isolated_db):
        """web_crawl çıkarıldı → retry storm yok."""
        con = sqlite3.connect(isolated_db)
        crawler_worker.radar_refill(con)
        rows = con.execute(
            "SELECT sources_json FROM crawler_jobs WHERE id LIKE 'radar-w1-%'"
        ).fetchall()
        con.close()
        assert rows, "dalga üretilmelidir"
        for (src_json,) in rows:
            sources = json.loads(src_json)
            assert "web_crawl" not in sources
            assert sources, "kaynak listesi tamamen boş KALMAMALI"

    def test_manual_seed_jobs_keep_web_crawl(self, isolated_db):
        """Sadece RADAR dalgaları ekonomik; manuel/seed görevleri eski hâlde."""
        con = sqlite3.connect(isolated_db)
        con.execute(
            "INSERT INTO crawler_jobs (id, country, city, industry, sources_json, "
            "status, target_count, crawled_count, new_count) "
            "VALUES ('job-manual', 'Türkiye', 'İstanbul', 'X', "
            "?, 'queued', 10, 0, 0)",
            (json.dumps(["ticaret_sicili", "web_crawl"]),),
        )
        con.commit()
        con.close()
        assert crawler_worker.radar_refill(isolated_db and sqlite3.connect(isolated_db)) == []
        con = sqlite3.connect(isolated_db)
        src = json.loads(con.execute(
            "SELECT sources_json FROM crawler_jobs WHERE id = 'job-manual'"
        ).fetchone()[0])
        con.close()
        assert "web_crawl" in src   # manuel görev dokunulmadı

    def test_enable_radar_uses_low_power_delay(self, isolated_db, monkeypatch):
        calls = {}
        monkeypatch.setattr(crawler_worker, "start_parallel_crawler",
                            lambda **kw: (calls.update(kw), {"ok": True})[1])
        monkeypatch.setattr(crawler_worker, "_start_radar_watchdog", lambda: None)
        crawler_worker.enable_radar()
        assert calls.get("delay_sec") == crawler_worker.RADAR_DELAY_SEC == 6.0
        assert crawler_worker.CRAWLER_STATE["radar_delay_sec"] == 6.0

    def test_boot_start_uses_low_power_delay(self, isolated_db, monkeypatch):
        crawler_worker._set_radar_setting(True)
        calls = {}
        monkeypatch.setattr(crawler_worker, "start_parallel_crawler",
                            lambda **kw: (calls.update(kw), {"ok": True})[1])
        monkeypatch.setattr(crawler_worker, "_start_radar_watchdog", lambda: None)
        crawler_worker.radar_boot_start()
        assert calls.get("delay_sec") == crawler_worker.RADAR_DELAY_SEC

    def test_worker_idle_parks_when_radar_on(self, isolated_db):
        """Radar açık + kuyruk boş → thread PARK: ölmez, kuyruk dolunca iş alır."""
        crawler_worker._set_radar_setting(True)
        t = threading.Thread(
            target=crawler_worker._country_worker_loop,
            args=("Türkiye", 0.05, 1), daemon=True,
        )
        t.start()
        time.sleep(1.0)          # ilk tur: kuyruk boş → park
        assert t.is_alive(), "Radar açıkken worker park etmeli, ÖLMEMELİ"

        # Kuyruğa GERÇEK akışa uygun bir iş bırak (kaynak + source_evidence) →
        # worker onu RUNNING'e çevirmeli
        con = sqlite3.connect(isolated_db)
        con.execute(
            "INSERT INTO crawler_jobs (id, country, city, industry, sources_json, "
            "status, target_count, crawled_count, new_count) "
            "VALUES ('job-park', 'Türkiye', 'İstanbul', 'Gemi İnşaatı', "
            "?, 'queued', 1, 0, 0)",
            (json.dumps(["ticaret_sicili"]),),
        )
        con.commit()
        con.close()

        deadline = time.time() + 15   # park poll'i (10 sn) + marj
        picked = False
        while time.time() < deadline and not picked:
            con = sqlite3.connect(isolated_db)
            picked = con.execute(
                "SELECT status FROM crawler_jobs WHERE id = 'job-park'"
            ).fetchone()[0] in ("running", "completed")
            con.close()
            time.sleep(0.2)
        crawler_worker._crawler_stop_event.set()
        t.join(timeout=5)
        crawler_worker._crawler_stop_event.clear()
        assert picked, "Parked worker kuyruk dolunca görevi devralmalıydı"

    def test_worker_exits_when_radar_off_and_queue_empty(self, isolated_db):
        """Radar kapalıyken eski davranış: kuyruk boş → thread temiz biter."""
        crawler_worker._set_radar_setting(False)
        t = threading.Thread(
            target=crawler_worker._country_worker_loop,
            args=("Türkiye", 0.05, 1), daemon=True,
        )
        t.start()
        t.join(timeout=5)
        assert not t.is_alive(), "Radar kapalı + boş kuyruk → normal çıkış"

    def test_effective_sources_strips_web_crawl_when_radar_on(self, isolated_db, monkeypatch):
        """Ekonomik mod: radar açıkken TÜM görevlerde (seed + radar dalga)
        web zenginleştirme atlanır — hem anahtar hem insan-okur etiket."""
        monkeypatch.setattr(crawler_worker, "is_radar_enabled", lambda: True)
        seed_labels = ["Ticaret Sicili Gazetesi & MERSİS", "Google Places POI", "Web Siteleri"]
        seed2 = ["Companies House", "Web Crawl"]
        radar_keys = ["ticaret_sicili", "web_crawl"]

        assert crawler_worker._effective_sources("job-001", seed_labels) == \
            ["Ticaret Sicili Gazetesi & MERSİS", "Google Places POI"]
        assert crawler_worker._effective_sources("job-101", seed2) == ["Companies House"]
        assert crawler_worker._effective_sources("radar-w1", radar_keys) == ["ticaret_sicili"]

        monkeypatch.setattr(crawler_worker, "is_radar_enabled", lambda: False)
        assert crawler_worker._effective_sources("job-001", seed_labels) == seed_labels
        assert crawler_worker._effective_sources("radar-w1", radar_keys) == radar_keys

    def test_effective_sources_never_returns_empty(self, monkeypatch):
        """Yalnızca web_crawl'lı radar görevi boş kaynağa dönüşEMEZ —
        boş kaynak akışı source_evidence'ı kırar (LOOP9-29 invariant)."""
        monkeypatch.setattr(crawler_worker, "is_radar_enabled", lambda: True)
        out = crawler_worker._effective_sources("radar-w1-tr", ["web_crawl"])
        assert out == ["web_crawl"]               # fallback: orijinal korunur

    def test_watchdog_repairs_dead_country_individually(self, isolated_db, monkeypatch):
        """Bir ülke ölünce SADECE o yeniden başlatılır (3/5 degradasyon fix'i)."""
        spawned = []
        monkeypatch.setattr(crawler_worker, "_spawn_country_worker",
                            lambda c, d: spawned.append(c) or threading.Thread())
        # 3 ülke canlı (Event ile bloklanmış canlı thread), 2 ülke ölümüş
        stop_ev = threading.Event()
        threads = {}
        try:
            for c in crawler_worker.PARALLEL_COUNTRIES[:3]:
                fake = threading.Thread(target=stop_ev.wait, daemon=True)
                fake.start()
                threads[c] = fake
            crawler_worker._parallel_threads = threads

            revived = crawler_worker._ensure_country_workers()
            assert set(revived) == set(crawler_worker.PARALLEL_COUNTRIES[3:])
            assert len(spawned) == 2
        finally:
            stop_ev.set()
