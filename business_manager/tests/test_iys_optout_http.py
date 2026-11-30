"""
LOOP4-12: İYS/ROKS ret bildirimi (opt_out) HTTP integration testi.
server_instance_iso: izole geçici DB üzerinde gerçek NautiGraphHandler —
canlı business_manager.db'ye ASLA dokunmaz (database.DB_PATH yamalanır).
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


@pytest.fixture(scope="module")
def optout_server():
    db_dir = Path(tempfile.mkdtemp(prefix="nautigraph_iys_"))
    db_file = db_dir / "test_iys.db"
    old_path = database.DB_PATH
    database.DB_PATH = db_file
    database.initialise()

    # seed: 1 şirket + 2 email kontakı (aynı e-posta iki firmada da olabilir)
    con = sqlite3.connect(db_file)
    con.execute(
        "INSERT INTO companies (id, legal_name, short_name, normalized_name, nace_code, province, vkn) "
        "VALUES ('cmp-x', 'Test Yat A.Ş.', 'TestYat', 'test yat', '30.12', 'İstanbul', '1000036109')"
    )
    con.execute(
        "INSERT INTO contacts (id, company_id, type, value, consent_status) "
        "VALUES ('ct-x1', 'cmp-x', 'email', 'Info@TestYat.com.tr', 'opt_in')"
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


class TestIysOptoutHttp:
    def test_post_optout_marks_contact_and_writes_audit(self, optout_server):
        status, body = _post(optout_server + "/api/contacts/opt-out", {
            "email": "info@testyat.com.tr",  # büyük/küçük harf farkı kasıtlı
            "source": "İYS_Ret_Bildirimi",
            "reference": "İYS-2026-TEST-001",
        })
        assert status == 200
        assert body["ok"] is True
        assert body["updated"] == 1

        con = sqlite3.connect(database.DB_PATH)
        con.row_factory = sqlite3.Row
        consent = con.execute(
            "SELECT consent_status FROM contacts WHERE id = 'ct-x1'"
        ).fetchone()["consent_status"]
        audit = con.execute(
            "SELECT status, smtp_response FROM email_logs WHERE status = 'opt_out'"
        ).fetchone()
        con.close()
        assert consent == "opt_out"
        assert audit is not None

    def test_post_optout_unknown_email_404(self, optout_server):
        status, body = _post(optout_server + "/api/contacts/opt-out", {"email": "yok@x.com"})
        assert status == 404
        assert "bulunamadı" in body["error"]

    def test_post_optout_invalid_email_400(self, optout_server):
        status, _ = _post(optout_server + "/api/contacts/opt-out", {"email": "gecersiz"})
        assert status == 400

    def test_unsubscribe_get_page_still_renders(self, optout_server):
        with urllib.request.urlopen(
            optout_server + "/api/email-logs/opt-out?email=info@testyat.com.tr", timeout=10
        ) as resp:
            body = resp.read()
        assert resp.status == 200
        assert "İletişim Tercihiniz Güncellendi".encode("utf-8") in body
