"""
LOOP15-35: Dedup merge eyleminin GERÇEK kayıt birleştirmesi yapması — HTTP entegrasyon.
REVIEWER bulgusu: merge yalnızca kuyruk satırını 'merged' işaretliyordu;
companies.merged_into hiçbir zaman yazılmıyordu → kopya şirket sayımlarda ve
CSV dışa aktarmada aktif kalıyordu (canlı DB kanıtı: 3 'merged' satır, 0 merged_into).
"""
import json
import sqlite3
import tempfile
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

import database
import server


@pytest.fixture(scope="module")
def dedup_server():
    db_dir = Path(tempfile.mkdtemp(prefix="nautigraph_dedup_"))
    db_file = db_dir / "test_dedup.db"
    old_path = database.DB_PATH
    database.DB_PATH = db_file
    database.initialise()

    con = sqlite3.connect(db_file)
    # gerçek kopya çifti: kıdemli yüksek trust + düşük trust kopyası
    con.execute(
        "INSERT INTO companies (id, legal_name, short_name, normalized_name, nace_code, province, trust_score) "
        "VALUES ('cmp-winner', 'Deniz Yıldızı Denizcilik A.Ş.', 'DenizYıldızı', "
        "'deniz yıldızı denizcilik a.s.', '71.12', 'İstanbul', 96)"
    )
    con.execute(
        "INSERT INTO companies (id, legal_name, short_name, normalized_name, nace_code, province, trust_score) "
        "VALUES ('cmp-loser', 'Deniz Yıldızı Deniz. A.Ş.', 'DenizYıldızı2', "
        "'deniz yıldızı deniz a.s.', '71.12', 'İstanbul', 71)"
    )
    con.execute(
        "INSERT INTO dedup_queue (id, similarity, reason, left_name, left_source, "
        "left_company_id, right_name, right_source, right_company_id, status) "
        "VALUES ('dq-real', 0.95, 'VKN eşleşmesi', 'Deniz Yıldızı Denizcilik A.Ş.', "
        "'Ticaret Sicili', 'cmp-loser', 'Deniz Yıldızı Deniz. A.Ş.', 'Demo', 'cmp-winner', 'pending')"
    )
    # legacy: id'siz satır (eski davranış korunmalı — sadece statü değişir)
    con.execute(
        "INSERT INTO dedup_queue (id, similarity, reason, left_name, left_source, "
        "right_name, right_source, status) VALUES ('dq-legacy', 0.91, 'Jaro-Winkler', "
        "'Eski Gösterim 1', 'Demo', 'Eski Gösterim 2', 'Demo', 'pending')"
    )
    con.commit()
    con.close()

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.NautiGraphHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()
    database.DB_PATH = old_path


def _post(url: str, payload: dict):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def _get(url):
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read())


class TestDedupMergeRealMerge:

    def test_merge_links_loser_to_winner(self, dedup_server):
        status, body = _post(dedup_server + "/api/health/dedup-action",
                             {"id": "dq-real", "action": "merge"})
        assert status == 200
        assert body["ok"] is True
        assert body["merged_companies"] == 1  # gerçek birleştirme oldu

        con = sqlite3.connect(database.DB_PATH)
        loser, winner = con.execute(
            "SELECT merged_into, id FROM companies WHERE id = 'cmp-loser'"
        ).fetchone()[0], "cmp-winner"
        qstatus = con.execute(
            "SELECT status, resolved_at FROM dedup_queue WHERE id = 'dq-real'"
        ).fetchone()
        con.close()
        assert loser == winner              # düşük trust → high trust'a bağlandı
        assert qstatus[0] == "merged"
        assert qstatus[1] is not None       # resolved_at damgalı

    def test_merged_company_disappears_from_active_counts(self, dedup_server):
        """Kopya artık aktif sayımlarda görünmemeli (bug'ın kullanıcı etkisi)."""
        con = sqlite3.connect(database.DB_PATH)
        active = con.execute(
            "SELECT COUNT(*) FROM companies WHERE merged_into IS NULL"
        ).fetchone()[0]
        total = con.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
        con.close()
        assert active == total - 1          # loser sayımdan düştü

    def test_legacy_row_without_ids_still_resolves(self, dedup_server):
        """id'siz legacy satır: merge crash ETMEDEN statüyü değiştirir,
        merged_companies=0 döner (gerçek birleştirme yapılamadı)."""
        status, body = _post(dedup_server + "/api/health/dedup-action",
                             {"id": "dq-legacy", "action": "merge"})
        assert status == 200
        assert body["ok"] is True
        assert body["merged_companies"] == 0

        con = sqlite3.connect(database.DB_PATH)
        qstatus = con.execute(
            "SELECT status FROM dedup_queue WHERE id = 'dq-legacy'"
        ).fetchone()[0]
        winner_active = con.execute(
            "SELECT COUNT(*) FROM companies WHERE id = 'cmp-winner' AND merged_into IS NULL"
        ).fetchone()[0]
        con.close()
        assert qstatus == "merged"
        assert winner_active == 1           # yanlışlıkla hiçbir şirkete merged_into yazılmadı

    def test_reject_action_does_not_merge(self, dedup_server):
        con = sqlite3.connect(database.DB_PATH)
        con.execute(
            "INSERT INTO dedup_queue (id, similarity, reason, left_name, left_source, "
            "left_company_id, right_name, right_source, right_company_id, status) "
            "VALUES ('dq-rej', 0.80, 'yanlış pozitif', 'A A.Ş.', 'Demo', "
            "'cmp-winner', 'B A.Ş.', 'Demo', 'cmp-loser', 'pending')"
        )
        # loser şimdi merged_into'lu; reject BİR KERE daha bağlamamalı
        con.commit()
        con.close()

        status, body = _post(dedup_server + "/api/health/dedup-action",
                             {"id": "dq-rej", "action": "reject"})
        assert status == 200 and body["ok"] is True

        con = sqlite3.connect(database.DB_PATH)
        row = con.execute(
            "SELECT status FROM dedup_queue WHERE id = 'dq-rej'"
        ).fetchone()[0]
        merged_into = con.execute(
            "SELECT merged_into FROM companies WHERE id = 'cmp-loser'"
        ).fetchone()[0]
        con.close()
        assert row == "rejected"
        assert merged_into == "cmp-winner"  # reject merge'i geri almadı/bozmadı

    def test_merge_of_unknown_queue_id_is_404(self, dedup_server):
        status, body = _post(dedup_server + "/api/health/dedup-action",
                             {"id": "dq-yok", "action": "merge"})
        assert status == 404
        assert "bulunamadı" in body.get("error", "")

    def test_queue_endpoint_shows_pending_only(self, dedup_server):
        queue = _get(dedup_server + "/api/health/dedup-queue")
        ids = [q["id"] for q in queue]
        assert "dq-real" not in ids         # çözümlenmiş satır artık gelmiyor
        assert all(q["status"] == "pending" for q in queue)
