"""
LOOP8-25: Canlı sunucu restart sonrası stale 'running' crawler job'larının
'queued' resetlenmesi davranışının testi (remote b015b4a fix'i, database.initialise).
Crash/restart senaryosu: iş yarıda kalmış 'running' kalırsa, restart'ta asılı
kalmamalı — 'queued' olup kuyruğa geri dönmeli. Diğer statüler dokunulmamalı.
"""
import sqlite3

import database


def _insert_job(con, job_id, status, country="Türkiye", city="İstanbul"):
    con.execute(
        "INSERT INTO crawler_jobs (id, country, city, industry, sources_json, status, message) "
        "VALUES (?, ?, ?, 'Yat Tasarımı', '[\"ticaret_sicili\"]', ?, 'test')",
        (job_id, country, city, status),
    )


class TestStaleRunningJobReset:
    def test_running_resets_to_queued_on_initialise(self, isolated_db):
        con = sqlite3.connect(isolated_db)
        _insert_job(con, "job-stale-1", "running")
        con.commit()
        con.close()

        database.initialise()  # sunucu restart simülasyonu

        con = sqlite3.connect(isolated_db)
        row = con.execute(
            "SELECT status, message FROM crawler_jobs WHERE id = 'job-stale-1'"
        ).fetchone()
        con.close()
        assert row[0] == "queued"
        assert "Kuyrukta bekliyor" in row[1]

    def test_completed_and_queued_untouched(self, isolated_db):
        con = sqlite3.connect(isolated_db)
        _insert_job(con, "job-done-1", "completed")
        _insert_job(con, "job-wait-1", "queued")
        con.commit()
        con.close()

        database.initialise()

        con = sqlite3.connect(isolated_db)
        done = con.execute(
            "SELECT status FROM crawler_jobs WHERE id = 'job-done-1'"
        ).fetchone()[0]
        wait = con.execute(
            "SELECT status, message FROM crawler_jobs WHERE id = 'job-wait-1'"
        ).fetchone()
        con.close()
        assert done == "completed"
        assert wait[0] == "queued"

    def test_multiple_stale_jobs_all_reset(self, isolated_db):
        con = sqlite3.connect(isolated_db)
        for i in range(3):
            _insert_job(con, f"job-stale-{i}", "running")
        con.commit()
        con.close()

        database.initialise()

        con = sqlite3.connect(isolated_db)
        running_left = con.execute(
            "SELECT COUNT(*) FROM crawler_jobs WHERE status = 'running'"
        ).fetchone()[0]
        queued_now = con.execute(
            "SELECT COUNT(*) FROM crawler_jobs WHERE id LIKE 'job-stale-%' AND status = 'queued'"
        ).fetchone()[0]
        con.close()
        assert running_left == 0
        assert queued_now == 3

    def test_initialise_is_idempotent_for_reset(self, isolated_db):
        con = sqlite3.connect(isolated_db)
        _insert_job(con, "job-stale-x", "running")
        con.commit()
        con.close()

        database.initialise()
        database.initialise()  # ikinci çağrı bir şeyi bozmamalı

        con = sqlite3.connect(isolated_db)
        row = con.execute(
            "SELECT status FROM crawler_jobs WHERE id = 'job-stale-x'"
        ).fetchone()[0]
        total = con.execute("SELECT COUNT(*) FROM crawler_jobs").fetchone()[0]
        con.close()
        assert row == "queued"
        assert total >= 1  # job kaybolmadı
