"""
LOOP1-04 (REVIEWER gate) integration testi: save_crawled_record hukuki kuralları.
Canlı DB'YE DOKUNMAZ — tmp_path üzerinde izole SQLite kullanır.
"""
import sqlite3

import pytest

import app
from crawler_core import generate_crawled_company



class TestSaveCrawledRecordLegalGate:
    def test_evidence_inserted_before_contacts(self, isolated_db):
        c = generate_crawled_company("Türkiye", "Mega Yat Tersaneleri", ["ticaret_sicili"])
        app.save_crawled_record(c, "Türkiye", "Mega Yat Tersaneleri", "job-1", 1, 1, {})

        db = sqlite3.connect(isolated_db)
        db.row_factory = sqlite3.Row
        evidence = db.execute("SELECT COUNT(*) FROM source_evidence WHERE company_id = ?", (c["id"],)).fetchone()[0]
        contacts = db.execute("SELECT COUNT(*) FROM contacts WHERE company_id = ?", (c["id"],)).fetchone()[0]
        db.close()
        assert evidence >= 1
        assert contacts == 2

    def test_no_evidence_raises_gate(self, isolated_db):
        c = generate_crawled_company("Türkiye", "Yat Tasarım", ["web_crawl"])
        c["evidences"] = []  # kanıt izini sil -> gate tetiklenmeli
        with pytest.raises(ValueError, match="source_evidence"):
            app.save_crawled_record(c, "Türkiye", "Yat Tasarım", "job-1", 1, 1, {})

    def test_consent_status_is_pending_not_opt_in(self, isolated_db):
        c = generate_crawled_company("Türkiye", "Mega Yat Tersaneleri", ["ticaret_sicili"])
        app.save_crawled_record(c, "Türkiye", "Mega Yat Tersaneleri", "job-1", 1, 1, {})

        db = sqlite3.connect(isolated_db)
        db.row_factory = sqlite3.Row
        rows = db.execute("SELECT consent_status, legal_basis FROM contacts WHERE company_id = ?", (c["id"],)).fetchall()
        db.close()
        assert len(rows) == 2
        for r in rows:
            # KVKK: crawler kontakları asla otomatik opt_in olamaz
            assert r["consent_status"] == "pending"
            assert r["legal_basis"]  # yasal dayanak alanı dolu olmalı

    def test_company_row_written(self, isolated_db):
        c = generate_crawled_company("Almanya", "Yacht Design", ["fuarlar"])
        app.save_crawled_record(c, "Almanya", "Yacht Design", "job-1", 1, 1, {})
        db = sqlite3.connect(isolated_db)
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM companies WHERE id = ?", (c["id"],)).fetchone()
        db.close()
        assert row is not None
        assert row["country"] == "Almanya"
        assert row["nace_code"] == "71.12"
