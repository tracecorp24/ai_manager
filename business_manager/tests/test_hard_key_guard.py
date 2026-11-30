"""
LOOP18-38: UNIQUE sert-anahtar çakışma son savunması — INSERT OR REPLACE'in
mersis_no/domain üzerinden sessiz silme riskinin kapanması.

BACKGROUND: LOOP16-36 vkn yoluyla kanıtladı: INSERT OR REPLACE + UNIQUE
kısıtı çakışan MEVCUT kaydı sessizce silip yeni kaydı koyar. Preflight
benzerlik yoluyla vkn/domain-kökünü kapatır ama mersis_no (ve düşük
benzerlikli birebir domain) sızabilir — bu guard son savunmadır.
"""
import sqlite3

import crawler_worker
from crawler_core import generate_crawled_company


def _existing(con, cid, legal, vkn=None, mersis=None, domain=None, trust=90):
    con.execute(
        "INSERT INTO companies (id, legal_name, short_name, normalized_name, "
        "nace_code, province, vkn, mersis_no, domain, trust_score) "
        "VALUES (?,?,?,?,?,?,?,?,?,?)",
        (cid, legal, legal.split()[0][:18], legal.lower(), "71.12",
         "İstanbul", vkn, mersis, domain, trust),
    )


def _save(c, isolated_db):
    crawler_worker.save_crawled_record(
        c, "Türkiye", "Yat Tasarımı", "job-1", 1, 1, {}
    )


class TestHardKeyCollisionGuard:

    def test_same_mersis_does_not_delete_existing(self, isolated_db):
        """Aynı mersis_no + farklı VKN + düşük benzerlik → mevcut kayıt
        SİLİNMEDEN korunur; yeni kayıt yazılmaz; id'li conflict satırı."""
        con = sqlite3.connect(isolated_db)
        _existing(con, "cmp-keep", "Korunan Gemi Acenteleri A.Ş.",
                  vkn="1111111111", mersis="0123456789000001")
        before = con.execute(
            "SELECT legal_name FROM companies WHERE id = 'cmp-keep'"
        ).fetchone()[0]
        con.commit()
        con.close()

        c = generate_crawled_company("Türkiye", "Yat Tasarımı", ["ticaret_sicili"])
        c["vkn"] = "2222222222"               # farklı VKN → conflict yolu
        c["mersis_no"] = "0123456789000001"   # AMA aynı mersis → çakışma
        c["domain"] = None
        _save(c, isolated_db)

        con = sqlite3.connect(isolated_db)
        kept = con.execute(
            "SELECT legal_name, COUNT(*) FROM companies WHERE id = 'cmp-keep'"
        ).fetchone()
        discarded = con.execute(
            "SELECT COUNT(*) FROM companies WHERE id = ?", (c["id"],)
        ).fetchone()[0]
        row = con.execute(
            "SELECT left_company_id, right_company_id, status "
            "FROM dedup_queue WHERE id LIKE 'dq-clash-%'"
        ).fetchone()
        con.close()
        assert kept[0] == before              # mevcut kayıt DEĞİŞMEDİ
        assert discarded == 0                 # yeni kayıt yazılmadı
        assert row is not None
        assert row[0] == "cmp-keep"           # id'li conflict satırı
        assert row[2] == "pending"

    def test_exact_domain_collision_guarded(self, isolated_db):
        """Birebir aynı domain + farklı VKN → preflight conflict kararı verir
        (INSERT'e girer) ama guard UNIQUE çakışmayı yakalayıp yazımı engeller."""
        con = sqlite3.connect(isolated_db)
        _existing(con, "cmp-dom", "Ege Marine Teknoloji A.Ş.",
                  vkn="1111111111", domain="egemarine.com.tr")
        con.commit()
        con.close()

        c = generate_crawled_company("Türkiye", "Yat Tasarımı", ["web_crawl"])
        c["vkn"] = "2222222222"
        c["domain"] = "egemarine.com.tr"      # birebir çakışma
        _save(c, isolated_db)

        con = sqlite3.connect(isolated_db)
        kept = con.execute(
            "SELECT COUNT(*) FROM companies WHERE id = 'cmp-dom'"
        ).fetchone()[0]
        discarded = con.execute(
            "SELECT COUNT(*) FROM companies WHERE id = ?", (c["id"],)
        ).fetchone()[0]
        con.close()
        assert kept == 1                      # mevcut korundu
        assert discarded == 0                 # sessiz değişim YOK

    def test_no_collision_passes_through(self, isolated_db):
        """Temiz kayıt (çakışma yok) normal akışla yazılır — guard aşılamaz
        bir duvar DEĞİL, yalnızca çakışmada devreye girer."""
        con = sqlite3.connect(isolated_db)
        _existing(con, "cmp-other", "Başka Gemi Acentesi A.Ş.", vkn="1111111111")
        con.commit()
        con.close()

        c = generate_crawled_company("Türkiye", "Yat Tasarımı", ["ticaret_sicili"])
        c["vkn"] = "3333333333"
        c["domain"] = "markayeni.com.tr"
        c["mersis_no"] = "9999999999000001"
        _save(c, isolated_db)

        con = sqlite3.connect(isolated_db)
        saved = con.execute(
            "SELECT COUNT(*) FROM companies WHERE id = ?", (c["id"],)
        ).fetchone()[0]
        con.close()
        assert saved == 1                     # normal yazım devam ediyor
