"""
LOOP18-39: SMTP ayar uçlarının güvenlik ve kalıcılık testleri (dry-run —
gerçek SMTP bağlantısı ASLA denenmez).
- GET /api/settings/smtp: smtp_pass ASLA plaintext dönmez ('********' maskeli)
- POST: '********' maskesi gerçek şifreyi EZMEZ (round-trip koruması)
- dispatch: sandbox modunda send_real_smtp=True bile ağa çıkmaz (sandbox relay)
"""
import json
import sqlite3
import tempfile
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

import crm_api
import database
import server


@pytest.fixture(scope="module")
def smtp_server():
    db_dir = Path(tempfile.mkdtemp(prefix="nautigraph_smtp_"))
    db_file = db_dir / "test_smtp.db"
    old_path = database.DB_PATH
    database.DB_PATH = db_file
    database.initialise()

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.NautiGraphHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", db_file
    httpd.shutdown()
    httpd.server_close()
    database.DB_PATH = old_path


def _post(url: str, payload: dict):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def _get(url: str):
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read())


class TestSmtpSettingsHttp:

    def test_get_masks_password_never_plaintext(self, smtp_server):
        base, db = smtp_server
        # önce gerçek bir şifre koy
        con = sqlite3.connect(db)
        con.execute("INSERT OR REPLACE INTO system_settings (key, value) VALUES ('smtp_pass', 'GERCEK-SIFRE')")
        con.commit()
        con.close()

        settings = _get(base + "/api/settings/smtp")
        assert settings["smtp_pass"] == "********"    # maskeli
        assert "GERCEK-SIFRE" not in json.dumps(settings)  # plaintext SIZMADI

    def test_post_saves_settings_and_get_roundtrips(self, smtp_server):
        base, _ = smtp_server
        status, body = _post(base + "/api/settings/smtp", {
            "smtp_mode": "live", "smtp_host": "smtp.ornek.com.tr",
            "smtp_port": "587", "smtp_user": "gonderi@ornek.com.tr",
            "smtp_pass": "GIZLI-123",
        })
        assert status == 200 and body["ok"] is True

        settings = _get(base + "/api/settings/smtp")
        assert settings["smtp_mode"] == "live"
        assert settings["smtp_host"] == "smtp.ornek.com.tr"
        assert settings["smtp_port"] == "587"
        assert settings["smtp_user"] == "gonderi@ornek.com.tr"
        assert settings["smtp_pass"] == "********"     # yazılan da maskeli dönüyor

    def test_mask_star_string_does_not_overwrite_secret(self, smtp_server):
        base, db = smtp_server
        # UI, masked değeri geri gönderir → server bunu atlamalı (şifre ezilmesin)
        status, _ = _post(base + "/api/settings/smtp", {
            "smtp_mode": "live", "smtp_pass": "********",
        })
        assert status == 200

        con = sqlite3.connect(db)
        stored = con.execute(
            "SELECT value FROM system_settings WHERE key = 'smtp_pass'"
        ).fetchone()[0]
        con.close()
        assert stored == "GIZLI-123"                  # gerçek şifre duruyor
        assert stored != "********"

    def test_get_when_no_password_returns_empty_mask(self, smtp_server):
        base, db = smtp_server
        con = sqlite3.connect(db)
        con.execute("DELETE FROM system_settings WHERE key = 'smtp_pass'")
        con.commit()
        con.close()

        settings = _get(base + "/api/settings/smtp")
        # davranış: şifre hiç ayarlanmamışsa anahtar gelmez ya da boş döner;
        # her iki durumda da plaintext sızma riski yoktur
        assert settings.get("smtp_pass", "") == ""


@pytest.fixture
def seeded_campaign(isolated_db):
    """1 kampanya + 1 adım + 1 şirket (email kontak + sinyal) — dispatch dry-run."""
    db = sqlite3.connect(isolated_db)
    db.row_factory = sqlite3.Row
    db.execute(
        "INSERT INTO email_campaigns (id, name, target_list_id) VALUES ('camp-1', 'Test Kampanya', NULL)"
    )
    db.execute(
        "INSERT INTO sequence_steps (id, campaign_id, step_number, title, delay_days, subject_template, body_template) "
        "VALUES ('step-1', 'camp-1', 1, 'Adım 1', 0, 'Merhaba {{firma_adi}}', '{{sehir}} icin teknoloji')"
    )
    db.execute(
        "INSERT INTO companies (id, legal_name, short_name, normalized_name, nace_code, province, vkn) "
        "VALUES ('cmp-1', 'Firma cmp-1 A.Ş.', 'Firmacmp-1', 'firma cmp-1', '30.12', 'İstanbul', '1000036109')"
    )
    db.execute(
        "INSERT INTO contacts (id, company_id, type, value, role_title, is_verified, consent_status) "
        "VALUES ('ct-cmp-1', 'cmp-1', 'email', 'info@cmp-1.com.tr', 'Direktör', 1, 'pending')"
    )
    db.execute(
        "INSERT INTO intent_signals (id, company_id, signal_type, label, detail, occurred_at) "
        "VALUES ('sig-cmp-1', 'cmp-1', 'Fuar', 'Monaco', 'detay', '2026-11-01')"
    )
    db.commit()
    yield db
    db.close()


class TestDispatchSmtpDryRun:
    """crm_api seviyesinde ağ-izolasyonu: sandbox modunda ASLA SMTP denenmez."""

    def _seed_settings(self, db, mode):
        db.execute("INSERT OR REPLACE INTO system_settings (key, value) VALUES ('smtp_mode', ?)", (mode,))
        db.execute("INSERT OR REPLACE INTO system_settings (key, value) VALUES ('smtp_host', 'gecerli-host.ornek')")
        db.execute("INSERT OR REPLACE INTO system_settings (key, value) VALUES ('smtp_port', '2525')")
        db.commit()

    def test_sandbox_mode_never_touches_smtp(self, seeded_campaign):
        db = seeded_campaign
        self._seed_settings(db, "sandbox")
        result = crm_api.dispatch_campaign_sequence(
            db, "camp-1", None, ["cmp-1"], True, "127.0.0.1", 8765
        )
        assert result["sent_count"] == 1              # gönderim 'yapıldı'
        log = db.execute("SELECT smtp_response FROM email_logs LIMIT 1").fetchone()
        assert "Sandbox" in log["smtp_response"]      # sandbox relay yanıtı — ağ YOK

    def test_live_mode_without_send_flag_also_sandbox(self, seeded_campaign):
        db = seeded_campaign
        self._seed_settings(db, "live")
        result = crm_api.dispatch_campaign_sequence(
            db, "camp-1", None, ["cmp-1"], False, "127.0.0.1", 8765
        )
        assert result["sent_count"] == 1
        log = db.execute("SELECT smtp_response FROM email_logs LIMIT 1").fetchone()
        assert "Sandbox" in log["smtp_response"]      # send_real_smtp=False → relay

    def test_live_mode_with_send_flag_uses_smtp_settings(self, seeded_campaign):
        """Live + onaylı gönderim: smtplib çağrılır (fail fast — test hostunda
        SMTP yok; kritik olan relay'e DÜŞMEMESİ)."""
        import unittest.mock as mock
        db = seeded_campaign
        self._seed_settings(db, "live")
        with mock.patch("smtplib.SMTP", side_effect=ConnectionRefusedError("test-host-smtp-yok")):
            result = crm_api.dispatch_campaign_sequence(
                db, "camp-1", None, ["cmp-1"], True, "127.0.0.1", 8765
            )
        assert result["sent_count"] == 1
        log = db.execute("SELECT smtp_response FROM email_logs LIMIT 1").fetchone()
        assert "Sandbox" not in log["smtp_response"]  # relay'e düşmedi — SMTP yolu denendi
