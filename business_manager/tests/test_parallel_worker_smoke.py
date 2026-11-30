"""
LOOP13-33: Paralel crawler worker'ın (_country_worker_loop) izole DB smoke testi.
Gerçek worker fonksiyonu gerçek bir daemon thread'de koşar; mock yok — yalnızca
izole DB (crawler_worker.DB_PATH yamalanır; from-import kopyasını da kapsar).
Canlı veriye ve ağa dokunmaz: generate_crawled_company sentetik üreticidir,
scrapling yoksa enrichment adımı kendi try/except'inde atlanır.
"""
import json
import sqlite3
import threading

import pytest

import crawler_worker


COUNTRY = "Türkiye"


def _insert_job(con, job_id, country=COUNTRY, city="İstanbul",
                industry="Yat Tasarımı", target=2, status="queued"):
    con.execute(
        "INSERT INTO crawler_jobs (id, country, city, industry, sources_json, "
        "status, target_count, message) VALUES (?,?,?,?,?,?,?, 'test')",
        (job_id, country, city, industry,
         json.dumps(["Resmi Ticaret Sicili", "Google Maps POI"], ensure_ascii=False),
         status, target),
    )


def _run_worker(isolated_db, delay=0.0, worker_id=9):
    old_path = crawler_worker.DB_PATH
    crawler_worker.DB_PATH = isolated_db
    t = threading.Thread(
        target=crawler_worker._country_worker_loop,
        args=(COUNTRY, delay, worker_id),
        daemon=True,
    )
    t.start()
    t.join(timeout=60)
    return t


@pytest.fixture(autouse=True)
def _restore_worker_globals():
    yield
    crawler_worker._crawler_stop_event.clear()
    w = crawler_worker.ACTIVE_WORKERS_STATE.get(COUNTRY)
    if w:
        w.update(status="idle", crawled=0, progress_pct=0, job_id=None, message="Hazır")


class TestParallelWorkerSmoke:

    def test_claim_run_complete_cycle(self, isolated_db):
        """2 kuyruk görevi → worker ikisini de claim edip tamamlamalı."""
        con = sqlite3.connect(isolated_db)
        _insert_job(con, "job-p-1")
        _insert_job(con, "job-p-2")
        con.commit()
        con.close()

        t = _run_worker(isolated_db)
        assert not t.is_alive(), "worker thread 60 sn içinde bitmedi"

        con = sqlite3.connect(isolated_db)
        statuses = dict(con.execute(
            "SELECT id, status FROM crawler_jobs WHERE id LIKE 'job-p-%'"
        ).fetchall())
        companies = con.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
        con.close()
        assert statuses == {"job-p-1": "completed", "job-p-2": "completed"}
        assert companies >= 4  # 2 görev x 2 hedef şirket

        w = crawler_worker.ACTIVE_WORKERS_STATE[COUNTRY]
        assert w["status"] == "completed"
        assert w["progress_pct"] == 100
        assert "tamamlandı" in w["message"].lower()

    def test_job_transitions_recorded(self, isolated_db):
        """İş tamamlandığında completed_at + kota mesajı yazılmış olmalı."""
        con = sqlite3.connect(isolated_db)
        _insert_job(con, "job-p-3")
        con.commit()
        con.close()

        _run_worker(isolated_db)

        con = sqlite3.connect(isolated_db)
        row = con.execute(
            "SELECT status, completed_at, crawled_count, target_count, message "
            "FROM crawler_jobs WHERE id = 'job-p-3'"
        ).fetchone()
        con.close()
        assert row[0] == "completed"
        assert row[1] is not None          # completed_at damgalı
        assert row[2] == row[3]            # kota dolu: crawled == target
        assert row[4] == "Tamamlandı"

    def test_stop_event_leaves_queue_untouched(self, isolated_db):
        """Stop event SÖNÜKKEN worker hiç görev almamalı — kuyruk queued kalmalı."""
        con = sqlite3.connect(isolated_db)
        _insert_job(con, "job-p-stop")
        con.commit()
        con.close()

        crawler_worker._crawler_stop_event.set()
        t = _run_worker(isolated_db)
        crawler_worker._crawler_stop_event.clear()

        con = sqlite3.connect(isolated_db)
        status = con.execute(
            "SELECT status FROM crawler_jobs WHERE id = 'job-p-stop'"
        ).fetchone()[0]
        con.close()
        assert status == "queued"          # dokunulmadı
        assert not t.is_alive()

    def test_stop_mid_run_pauses_job(self, isolated_db):
        """Koşu ortasında stop → görev 'paused', 'Durduruldu' mesajlı olmalı."""
        con = sqlite3.connect(isolated_db)
        _insert_job(con, "job-p-pause", target=2)
        con.commit()
        con.close()

        old_path = crawler_worker.DB_PATH
        crawler_worker.DB_PATH = isolated_db
        # İlk kayıttan hemen sonra stop: save_crawled_record çağrısını yakala
        real_save = crawler_worker.save_crawled_record
        def _save_then_stop(*a, **kw):
            real_save(*a, **kw)
            crawler_worker._crawler_stop_event.set()
        crawler_worker.save_crawled_record = _save_then_stop
        try:
            t = threading.Thread(
                target=crawler_worker._country_worker_loop,
                args=(COUNTRY, 0, 8), daemon=True,
            )
            t.start()
            t.join(timeout=60)
        finally:
            crawler_worker.save_crawled_record = real_save
            crawler_worker._crawler_stop_event.clear()

        con = sqlite3.connect(isolated_db)
        row = con.execute(
            "SELECT status, message, crawled_count FROM crawler_jobs WHERE id = 'job-p-pause'"
        ).fetchone()
        con.close()
        assert not t.is_alive()
        assert row[0] == "paused"
        assert row[1] == "Durduruldu"
        assert row[2] >= 1                 # yarım kalan iş kaybolmadı
        w = crawler_worker.ACTIVE_WORKERS_STATE[COUNTRY]
        assert w["status"] == "paused"
