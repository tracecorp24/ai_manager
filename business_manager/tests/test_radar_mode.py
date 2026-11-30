"""
LOOP21-42: RADAR MODU — sürekli tarama motoru testleri.

Kapsam:
- radar_refill: boş kuyruğa dalga üretimi, çift-doldurma koruması, dalga rotasyonu
- Ayar kalıcılığı (system_settings.radar_mode)
- HTTP toggle uçları (worker başlatma mock'lu — gerçek tarama ASLA başlatılmaz)
- Boot entegrasyonu (radar_boot_start: on/off/hata senaryoları)
- İnsan önceliği: stop_crawl_job → radar kapanır
- Watchdog: boş kuyrukta refill + radar kapatınca temiz çıkış (hızlandırılmış interval)
"""
import json
import sqlite3
import tempfile
import threading
import time
import unittest.mock as mock
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

import crawler_worker
import database
import server


@pytest.fixture
def radar_db(isolated_db):
    """isolated_db + crawler_jobs tablosu garanti (schema script'te var)."""
    return isolated_db


def _refill(db_file):
    con = sqlite3.connect(db_file)
    created = crawler_worker.radar_refill(con)
    con.close()
    return created


class TestRadarRefill:
    """radar_refill — saf DB mantığı (worker YOK, ağ YOK)."""

    def test_empty_queue_creates_one_job_per_country(self, radar_db):
        created = _refill(radar_db)
        assert len(created) == len(crawler_worker.PARALLEL_COUNTRIES)
        assert all(j.startswith("radar-w1-") for j in created)

        con = sqlite3.connect(radar_db)
        rows = con.execute(
            "SELECT country, status, target_count FROM crawler_jobs "
            "WHERE id LIKE 'radar-w1-%'"
        ).fetchall()
        con.close()
        assert all(r[1] == "queued" for r in rows)
        assert all(r[2] == crawler_worker.RADAR_WAVE_TARGET for r in rows)
        assert {r[0] for r in rows} == set(crawler_worker.PARALLEL_COUNTRIES)

    def test_no_refill_while_queue_has_work(self, radar_db):
        con = sqlite3.connect(radar_db)
        con.execute(
            "INSERT INTO crawler_jobs (id, country, city, industry, sources_json, "
            "status, target_count, crawled_count, new_count) "
            "VALUES ('job-x', 'Türkiye', 'İstanbul', 'X', '[]', 'queued', 10, 0, 0)"
        )
        con.commit()
        con.close()
        assert _refill(radar_db) == []          # kuyrukta iş var → dokunma

    def test_wave_rotation_advances_after_completion(self, radar_db):
        _refill(radar_db)
        # 1. dalgayı tamamlandı işaretle → kuyruk boşalır
        con = sqlite3.connect(radar_db)
        con.execute("UPDATE crawler_jobs SET status = 'completed' WHERE id LIKE 'radar-w1-%'")
        con.commit()
        wave1_titles = [r[0] for r in con.execute(
            "SELECT industry FROM crawler_jobs WHERE id LIKE 'radar-w1-%' ORDER BY id"
        ).fetchall()]
        con.close()

        created2 = _refill(radar_db)
        assert all(j.startswith("radar-w2-") for j in created2)

        con = sqlite3.connect(radar_db)
        wave2_titles = [r[0] for r in con.execute(
            "SELECT industry FROM crawler_jobs WHERE id LIKE 'radar-w2-%' ORDER BY id"
        ).fetchall()]
        con.close()
        assert wave1_titles != wave2_titles     # başlıklar döndü — radar sektör değiştirir

    def test_refill_is_idempotent_on_same_wave(self, radar_db):
        first = _refill(radar_db)
        con = sqlite3.connect(radar_db)
        con.execute("UPDATE crawler_jobs SET status = 'completed' WHERE id LIKE 'radar-w1-%'")
        con.commit()
        con.close()
        second = _refill(radar_db)
        assert not (set(first) & set(second))   # aynı id iki kez üretilmez


class TestRadarSetting:
    def test_default_off(self, radar_db):
        assert crawler_worker.is_radar_enabled() is False

    def test_setting_roundtrip(self, radar_db):
        crawler_worker._set_radar_setting(True)
        assert crawler_worker.is_radar_enabled() is True
        crawler_worker._set_radar_setting(False)
        assert crawler_worker.is_radar_enabled() is False


@pytest.fixture(scope="module")
def radar_http():
    db_dir = Path(tempfile.mkdtemp(prefix="nautigraph_radar_"))
    db_file = db_dir / "test_radar.db"
    old_path = database.DB_PATH
    database.DB_PATH = db_file
    database.initialise()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.NautiGraphHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", db_file
    httpd.shutdown()
    httpd.server_close()
    database.DB_PATH = old_path


def _post(url, payload):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


def _get(url):
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read())


class TestRadarHttp:
    def _start_stub(self):
        """Gerçek worker/thread başlatımını mock'la — testte tarama YOK."""
        return mock.patch.object(crawler_worker, "start_parallel_crawler",
                                 return_value={"ok": True}), \
               mock.patch.object(crawler_worker, "_start_radar_watchdog")

    def test_toggle_on_then_status_reflects(self, radar_http):
        base, _ = radar_http
        p1, p2 = self._start_stub()
        with p1, p2:
            out = _post(base + "/api/radar/toggle", {"enabled": True})
        assert out["ok"] is True and out["radar"] == "on"

        st = _get(base + "/api/radar/status")
        assert st["radar"] == "on"
        assert st["jobs"]["queued"] > 0         # enable_radar kuyruğu doldurdu

    def test_toggle_off_stops(self, radar_http):
        base, _ = radar_http
        p1, p2 = self._start_stub()
        with p1, p2:
            _post(base + "/api/radar/toggle", {"enabled": True})
        out = _post(base + "/api/radar/toggle", {"enabled": False})
        assert out["ok"] is True and out["radar"] == "off"
        st = _get(base + "/api/radar/status")
        assert st["radar"] == "off"

    def test_boot_starts_when_enabled(self, radar_http):
        base, _ = radar_http
        crawler_worker._set_radar_setting(True)
        calls = []
        p1 = mock.patch.object(crawler_worker, "start_parallel_crawler",
                               side_effect=lambda **kw: calls.append(kw) or {"ok": True})
        p2 = mock.patch.object(crawler_worker, "_start_radar_watchdog")
        with p1, p2:
            crawler_worker.radar_boot_start()
        assert len(calls) == 1                  # boot taramayı devraldı

        # kapalıyken boot dokunmaz
        crawler_worker._set_radar_setting(False)
        with p1, p2:
            crawler_worker.radar_boot_start()
        assert len(calls) == 1

    def test_boot_never_raises_on_broken_start(self, radar_http):
        base, _ = radar_http
        crawler_worker._set_radar_setting(True)
        p1 = mock.patch.object(crawler_worker, "start_parallel_crawler",
                               side_effect=RuntimeError("mock patlama"))
        with p1:
            crawler_worker.radar_boot_start()   # exception FIRLATMAZ

    def test_manual_stop_disables_radar(self, radar_http):
        base, _ = radar_http
        crawler_worker._set_radar_setting(True)
        crawler_worker.stop_crawl_job()         # insan "Durdur" dedi
        assert crawler_worker.is_radar_enabled() is False
        st = _get(base + "/api/radar/status")
        assert st["radar"] == "off"


class TestRadarWatchdog:
    def test_watchdog_refills_and_exits_on_disable(self, radar_db, monkeypatch):
        """Hızlandırılmış interval ile gerçek watchdog döngüsü:
        boş kuyruk → refill; radar kapatılınca thread temiz biter."""
        monkeypatch.setattr(crawler_worker, "RADAR_CHECK_INTERVAL_SEC", 0.1)
        p_start = mock.patch.object(crawler_worker, "start_parallel_crawler",
                                    return_value={"ok": True})
        crawler_worker._set_radar_setting(True)
        with p_start:
            crawler_worker._start_radar_watchdog()
        t = crawler_worker._radar_watchdog_thread
        assert t is not None and t.is_alive()

        # Watchdog boş kuyruğu doldurmalı (interval 0.1 sn)
        deadline = time.time() + 5
        filled = False
        while time.time() < deadline and not filled:
            con = sqlite3.connect(radar_db)
            n = con.execute("SELECT COUNT(*) FROM crawler_jobs WHERE id LIKE 'radar-w%'").fetchone()[0]
            con.close()
            filled = n > 0
            time.sleep(0.05)
        assert filled, "Watchdog boş kuyruğu doldurmalıydı"

        # Radar kapat → thread sonlanır
        crawler_worker._set_radar_setting(False)
        t.join(timeout=3)
        assert not t.is_alive(), "Radar kapalıyken watchdog sonlanmalıydı"
