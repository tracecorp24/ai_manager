"""
LOOP16-36: save_crawled_record'ın kimlik grafiği dedup taraması —
resolve_candidate kararları artık GERÇEK kayıtlarla kuyruğu besliyor.

REVIEWER zinciri: LOOP15-35 merge'i gerçek birleştirmeye çevirdi ama kuyruğa
id'li satır BESLEYEN kod yoktu (yalnızca demo seed). Artık crawler kayıt
anında: merge_auto/strong → kayıt HİÇ yazılmaz (winner korunur) + denetim
satırı; manual_review/conflict → id'li pending satır (health UI'da insan
kararı, artık gerçek merge yapılabilir).

KRİTİK BULGU (bu turda keşfedildi): save_crawled_record 'INSERT OR REPLACE'
+ vkn/domain UNIQUE kısıtı kullanır — aynı VKN'li kayıt önce INSERT edilirse
mevcut şirketi SESSİZCE SİLİP YERİNE GEÇER. Dedup preflight bu veri kaybını
da engeller (merge_auto kararı yazmadan ÖNCE verilir).
"""
import sqlite3
import threading

import pytest

import crawler_worker
from crawler_core import generate_crawled_company


@pytest.fixture(autouse=True)
def _patch_worker_db(isolated_db):
    """crawler_worker.DB_PATH from-import kopyası — ayrıca yamalanmalı
    (LOOP13-33 bulgusu: sadece database.DB_PATH yetmez)."""
    old = crawler_worker.DB_PATH
    crawler_worker.DB_PATH = isolated_db
    yield
    crawler_worker.DB_PATH = old


def _existing(con, cid, legal, vkn=None, domain=None, trust=90,
              province="İstanbul", nace="71.12"):
    con.execute(
        "INSERT INTO companies (id, legal_name, short_name, normalized_name, "
        "nace_code, province, vkn, domain, trust_score) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (cid, legal, legal.split()[0][:18],
         legal.lower().replace(".", "").replace(",", ""), nace, province,
         vkn, domain, trust),
    )


def _save(c, isolated_db):
    crawler_worker.save_crawled_record(
        c, "Türkiye", "Yat Tasarımı", "job-1", 1, 1, {}
    )


class TestDedupFeed:

    def test_same_vkn_auto_merge_discards_duplicate(self, isolated_db):
        """VKN kesin eşleşme → merge_auto: YENİ KAYIT HİÇ YAZILMAZ (INSERT OR
        REPLACE veri kaybı koruması), winner korunur + denetim 'merged' satırı
        winner'ın id'siyle yazılır."""
        con = sqlite3.connect(isolated_db)
        _existing(con, "cmp-ex1", "Deniz Açı Denizcilik A.Ş.", vkn="1000036109",
                  trust=95)
        con.commit()
        con.close()

        c = generate_crawled_company("Türkiye", "Yat Tasarımı", ["ticaret_sicili"])
        c["vkn"] = "1000036109"  # mevcut kayıtla aynı VKN
        _save(c, isolated_db)

        con = sqlite3.connect(isolated_db)
        winner_intact = con.execute(
            "SELECT COUNT(*) FROM companies WHERE id = 'cmp-ex1' AND merged_into IS NULL"
        ).fetchone()[0]
        discarded = con.execute(
            "SELECT COUNT(*) FROM companies WHERE id = ?", (c["id"],)
        ).fetchone()[0]
        row = con.execute(
            "SELECT left_company_id, right_company_id, status, reason "
            "FROM dedup_queue WHERE id LIKE 'dq-auto-%'"
        ).fetchone()
        con.close()
        assert winner_intact == 1              # winner SİLİNMEDİ (veri kaybı yok)
        assert discarded == 0                  # kopya kayıt hiç yazılmadı
        assert row is not None
        assert row[0] == "cmp-ex1"             # winner id'li (gerçek merge hedefi)
        assert row[2] == "merged"
        assert "VKN" in row[3]

    def test_fuzzy_same_context_feeds_pending_row_with_ids(self, isolated_db):
        """JW >= 0.92 + aynı il + aynı NACE → manual_review: id'li PENDING
        satır kuyruğa girer (health UI'da insan kararı)."""
        con = sqlite3.connect(isolated_db)
        _existing(con, "cmp-ex2", "Marmara Tekne Mühendislik Hizmetleri A.Ş.",
                  province="Bodrum", nace="71.12")
        con.commit()
        con.close()

        c = generate_crawled_company("Türkiye", "Yat Tasarımı", ["ticaret_sicili"])
        c["province"] = "Bodrum"
        c["nace_code"] = "71.12"
        c["legal_name"] = "Marmara Tekne Mühendislik Hizmetleri A.Ş."  # birebir isim
        c["vkn"] = None
        c["domain"] = None
        _save(c, isolated_db)

        con = sqlite3.connect(isolated_db)
        row = con.execute(
            "SELECT left_company_id, right_company_id, status, similarity "
            "FROM dedup_queue WHERE right_company_id = ?", (c["id"],)
        ).fetchone()
        merged = con.execute(
            "SELECT COUNT(*) FROM companies WHERE merged_into IS NOT NULL"
        ).fetchone()[0]
        con.close()
        assert row is not None
        assert row[0] == "cmp-ex2" and row[1] == c["id"]   # İKİSİ DE id'li
        assert row[2] == "pending"                          # insan kararı bekliyor
        assert row[3] >= 0.92
        assert merged == 0                                  # otomatik birleştirme YOK

    def test_unrelated_company_creates_no_queue_rows(self, isolated_db):
        con = sqlite3.connect(isolated_db)
        _existing(con, "cmp-ex3", "Alp Havuz Kimya Sanayi ve Ticaret A.Ş.",
                  province="Konya", nace="20.30")
        con.commit()
        con.close()

        c = generate_crawled_company("Türkiye", "Yat Tasarımı", ["ticaret_sicili"])
        c["vkn"] = None
        c["domain"] = None
        c["legal_name"] = "Adalar Yat Servis ve Bakım Ltd."
        c["province"] = "İstanbul"
        c["nace_code"] = "71.12"
        _save(c, isolated_db)

        con = sqlite3.connect(isolated_db)
        queue = con.execute("SELECT COUNT(*) FROM dedup_queue").fetchone()[0]
        merged = con.execute(
            "SELECT COUNT(*) FROM companies WHERE merged_into IS NOT NULL"
        ).fetchone()[0]
        con.close()
        assert queue == 0 and merged == 0

    def test_different_vkn_conflict_feeds_pending_with_ids(self, isolated_db):
        """Farklı VKN → conflict: trust kazananı resolve_candidate belirler,
        kuyruk satırı yine İD'Lİ ve pending gelir."""
        con = sqlite3.connect(isolated_db)
        _existing(con, "cmp-ex4", "Mavi Rota Yatçılık ve Ticaret A.Ş.",
                  vkn="1000036110", trust=95)
        con.commit()
        con.close()

        c = generate_crawled_company("Türkiye", "Yat Tasarımı", ["ticaret_sicili"])
        c["legal_name"] = "Mavi Rota Yatçılık ve Ticaret A.Ş."
        c["vkn"] = "9999999999"      # farklı VKN → çelişki
        c["domain"] = None
        _save(c, isolated_db)

        con = sqlite3.connect(isolated_db)
        row = con.execute(
            "SELECT left_company_id, right_company_id, status "
            "FROM dedup_queue WHERE right_company_id = ?", (c["id"],)
        ).fetchone()
        con.close()
        assert row is not None
        assert {row[0], row[1]} == {"cmp-ex4", c["id"]}
        assert row[2] == "pending"

    def test_auto_merge_winner_is_existing_record(self, isolated_db):
        """Winner politikası: domain eşleşmesinde ÖNCEKİ kayıt kazanır
        (kanıtı daha eski/zengin) — kopya hiç yazılmaz, winner korunur."""
        con = sqlite3.connect(isolated_db)
        _existing(con, "cmp-ex5", "Ege Marine Teknoloji A.Ş.",
                  domain="egemarine.com.tr", trust=80)
        con.commit()
        con.close()

        c = generate_crawled_company("Türkiye", "Yat Tasarımı", ["web_crawl"])
        c["domain"] = "egemarine.com.tr"   # aynı domain kökü → merge_auto
        c["vkn"] = None
        _save(c, isolated_db)

        con = sqlite3.connect(isolated_db)
        winner_intact = con.execute(
            "SELECT COUNT(*) FROM companies WHERE id = 'cmp-ex5' AND merged_into IS NULL"
        ).fetchone()[0]
        discarded = con.execute(
            "SELECT COUNT(*) FROM companies WHERE id = ?", (c["id"],)
        ).fetchone()[0]
        con.close()
        assert winner_intact == 1
        assert discarded == 0              # kopya hiç yazılmadı

    def test_full_worker_cycle_all_queue_rows_have_ids(self, isolated_db):
        """Uçtan uca: worker gerçek thread'de koşarken dedup taraması da
        çalışır; üretilen TÜM kuyruk satırları İD'Lİ olur (asla id'siz
        runtime satırı kalmaz) ve iş tamamlanır."""
        con = sqlite3.connect(isolated_db)
        con.execute(
            "INSERT INTO crawler_jobs (id, country, city, industry, sources_json, "
            "status, target_count, message) VALUES ('job-feed', 'Türkiye', 'İstanbul', "
            "'Yat Tasarımı', '[\"ticaret_sicili\"]', 'queued', 3, 'test')"
        )
        con.commit()
        con.close()

        t = threading.Thread(
            target=crawler_worker._country_worker_loop,
            args=("Türkiye", 0.0, 7), daemon=True,
        )
        t.start()
        t.join(timeout=60)
        assert not t.is_alive()

        con = sqlite3.connect(isolated_db)
        status = con.execute(
            "SELECT status FROM crawler_jobs WHERE id = 'job-feed'"
        ).fetchone()[0]
        idless = con.execute(
            "SELECT COUNT(*) FROM dedup_queue WHERE left_company_id IS NULL"
        ).fetchone()[0]
        con.close()
        assert status == "completed"
        # Tüm runtime kuyruk satırları id'li — LOOP15-35 merge'i artık
        # gerçek veriyle çalışabilir
        assert idless == 0
