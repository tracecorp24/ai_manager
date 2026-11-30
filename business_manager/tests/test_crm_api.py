"""
LOOP2-08: crm_api domain katmanı integration testleri.
Kampanya gönderimi, CRM fırsatları, listeler ve etkileşim akışı izole DB'de doğrulanır.
"""
import sqlite3

import pytest
from http import HTTPStatus

import crm_api
from crm_api import CrmApiError


def _db(isolated_db):
    con = sqlite3.connect(isolated_db)
    con.row_factory = sqlite3.Row
    return con


@pytest.fixture
def seeded_campaign(isolated_db):
    """1 kampanya + 1 adım + 2 şirket (biri opt_out) + fırsat."""
    db = _db(isolated_db)
    db.execute("INSERT INTO email_campaigns (id, name, target_list_id) VALUES ('camp-1', 'Test Kampanya', NULL)")
    db.execute(
        "INSERT INTO sequence_steps (id, campaign_id, step_number, title, delay_days, subject_template, body_template) "
        "VALUES ('step-1', 'camp-1', 1, 'Adım 1', 0, 'Merhaba {{firma_adi}}', '{{sehir}} icin {{tespit_edilen_cad}} teknolojisi')"
    )
    for cid, consent, vkn in (("cmp-1", "pending", "1000036109"), ("cmp-2", "opt_out", "1000036108")):
        db.execute(
            "INSERT INTO companies (id, legal_name, short_name, normalized_name, nace_code, province, vkn) "
            "VALUES (?, ?, ?, ?, '30.12', 'İstanbul', ?)",
            (cid, f"Firma {cid} A.Ş.", f"Firma{cid}", f"firma {cid}", vkn),
        )
        db.execute(
            "INSERT INTO contacts (id, company_id, type, value, role_title, is_verified, consent_status) "
            "VALUES (?, ?, 'email', ?, 'Direktör', 1, ?)",
            (f"ct-{cid}", cid, f"info@{cid}.com.tr", consent),
        )
        db.execute(
            "INSERT INTO intent_signals (id, company_id, signal_type, label, detail, occurred_at) "
            "VALUES (?, ?, 'Fuar', 'Monaco', 'detay', '2026-11-01')",
            (f"sig-{cid}", cid),
        )
    db.execute(
        "INSERT INTO crm_deals (id, company_id, title, stage, value_amount) "
        "VALUES ('deal-1', 'cmp-1', 'Yat Tasarım Projesi', 'Yeni', 50000)"
    )
    db.commit()
    yield db
    db.close()


class TestDispatchCampaignSequence:
    def test_dispatch_sends_to_opted_in_company_only(self, seeded_campaign):
        db = seeded_campaign
        result = crm_api.dispatch_campaign_sequence(
            db, "camp-1", None, ["cmp-1", "cmp-2"], send_real_smtp=False, host="127.0.0.1", port=8765
        )
        # cmp-2 opt_out -> gönderilmez (İYS gate)
        assert result["sent_count"] == 1
        assert result["dispatched"][0]["company"] == "Firmacmp-1"
        log = db.execute("SELECT * FROM email_logs WHERE id = ?", (result["dispatched"][0]["log_id"],)).fetchone()
        assert log["recipient_email"] == "info@cmp-1.com.tr"
        # REVIEWER gate: gövdede opt-out linki + KVKK footer zorunlu
        assert "opt-out" in log["rendered_body"]
        assert "KVKK md. 5/2-f" in log["rendered_body"]
        assert "Merhaba Firmacmp-1" == log["rendered_subject"]

    def test_dispatch_advances_crm_stage(self, seeded_campaign):
        db = seeded_campaign
        crm_api.dispatch_campaign_sequence(db, "camp-1", None, ["cmp-1"], False, "127.0.0.1", 8765)
        stage = db.execute("SELECT stage FROM crm_deals WHERE id = 'deal-1'").fetchone()["stage"]
        assert stage == "İletişim Kuruldu"

    def test_dispatch_unknown_campaign_raises_404(self, seeded_campaign):
        with pytest.raises(CrmApiError) as exc:
            crm_api.dispatch_campaign_sequence(
                seeded_campaign, "yok", None, ["cmp-1"], False, "127.0.0.1", 8765
            )
        assert exc.value.status == HTTPStatus.NOT_FOUND

    def test_dispatch_empty_targets_raises(self, seeded_campaign):
        with pytest.raises(CrmApiError):
            crm_api.dispatch_campaign_sequence(seeded_campaign, "camp-1", None, [], False, "127.0.0.1", 8765)


class TestPlaceholderLeakGuard:
    """LOOP10-30: render sonrası ham {{placeholder}} kalan şablon GÖNDERİLEMEZ."""

    def test_missing_variable_raises_leak(self):
        from sequence_engine import TemplatePlaceholderLeak, compose_dispatch
        company = {"id": "cmp-x", "legal_name": "Test A.Ş."}
        with pytest.raises(TemplatePlaceholderLeak) as exc_info:
            compose_dispatch(
                "Merhaba {{yetkili_ad}}",
                "{{firma_adi}} için {{bilinmeyen_alan}} fırsatı",
                company, "info@x.com", {"{{firma_adi}}": "Test"}, "127.0.0.1", 8765,
            )
        assert "bilinmeyen_alan" in str(exc_info.value)

    def test_happy_path_has_no_placeholders(self):
        from sequence_engine import compose_dispatch
        out = compose_dispatch(
            "Merhaba {{firma_adi}}",
            "{{sehir}} için teklif",
            {"id": "cmp-x", "legal_name": "Test A.Ş."},
            "info@x.com", {"{{firma_adi}}": "Test", "{{sehir}}": "İzmir"},
            "127.0.0.1", 8765,
        )
        assert "{{" not in out["body"] and "{{" not in out["subject"]
        # footer yine zorunlu (İYS kuralı korunsun)
        assert "/api/email-logs/opt-out?email=" in out["body"]

    def test_dispatch_skips_leaky_company_without_log(self, seeded_campaign):
        db = seeded_campaign
        # cmp-1'in şablonunu kasıtlı olarak boz (bilinmeyen değişken)
        db.execute(
            "UPDATE sequence_steps SET body_template = '{{firma_adi}} - {{kirli_alan}}' "
            "WHERE id = 'step-1'"
        )
        db.commit()
        result = crm_api.dispatch_campaign_sequence(
            db, "camp-1", None, ["cmp-1"], False, "127.0.0.1", 8765
        )
        assert result["sent_count"] == 0
        assert len(result["skipped_placeholder_leak"]) == 1
        assert "kirli_alan" in result["skipped_placeholder_leak"][0]["reason"]
        # KRİTİK: sızan içerik log'a YAZILMAMIŞ olmalı
        logs = db.execute("SELECT COUNT(*) AS n FROM email_logs").fetchone()["n"]
        assert logs == 0

    def test_clean_template_still_dispatches(self, seeded_campaign):
        db = seeded_campaign
        result = crm_api.dispatch_campaign_sequence(
            db, "camp-1", None, ["cmp-1"], False, "127.0.0.1", 8765
        )
        assert result["sent_count"] == 1
        assert result["skipped_placeholder_leak"] == []


class TestIysFooterInvariant:
    """LOOP9-29: İYS/ROKS invariant — email_logs'a yazılan HER gövde ret linki
    ve hukuki footer taşımak ZORUNDA (kod seviyesinde delil)."""

    def test_every_dispatched_log_has_optout_link_and_footer(self, seeded_campaign):
        db = seeded_campaign
        result = crm_api.dispatch_campaign_sequence(db, "camp-1", None, ["cmp-1"], False, "127.0.0.1", 8765)
        logs = db.execute("SELECT rendered_body, recipient_email FROM email_logs").fetchall()
        assert len(logs) >= 1
        for log in logs:
            body = log["rendered_body"]
            # 1. Ret linki mevcut ve doğru uç noktaya işaret ediyor
            assert "/api/email-logs/opt-out?email=" in body
            # 2. Hukuki dayanak metni
            assert "6563 sayılı Kanun" in body
            assert "KVKK md. 5/2-f" in body
            # 3. Link tıklanabilir biçimde URL-encoded adres taşıyor
            assert "info%40cmp-1.com.tr" in body  # @ => %40

    def test_dispatch_log_body_links_to_unsubscribe_flow(self, seeded_campaign):
        db = seeded_campaign
        crm_api.dispatch_campaign_sequence(db, "camp-1", None, ["cmp-1"], False, "127.0.0.1", 8765)
        # log'a yazılan link, sequence_engine'ın üreteceği link ile BİREBİR aynı olmalı
        from sequence_engine import build_opt_out_link
        expected = build_opt_out_link("127.0.0.1", 8765, "info@cmp-1.com.tr", "cmp-1")
        log = db.execute("SELECT rendered_body FROM email_logs LIMIT 1").fetchone()
        assert expected in log["rendered_body"]


class TestConsentWhitelist:
    def test_sanitize_defaults_and_invalids(self):
        from crm_api import sanitize_consent_status
        assert sanitize_consent_status("opt_in") == "opt_in"
        assert sanitize_consent_status("pending") == "pending"
        assert sanitize_consent_status(None) == "pending"
        assert sanitize_consent_status("") == "pending"
        # 'opt_out' İYS ret süreci dışında ASLA set edilemez (KVKK gate)
        assert sanitize_consent_status("opt_out") == "pending"
        assert sanitize_consent_status("hacker") == "pending"


class TestIysOptout:
    def test_optout_by_email_updates_contact_and_writes_audit(self, seeded_campaign):
        db = seeded_campaign
        result = crm_api.record_iys_optout(db, "info@cmp-1.com.tr")
        assert result["ok"] is True
        assert result["updated"] == 1
        consent = db.execute(
            "SELECT consent_status FROM contacts WHERE id = 'ct-cmp-1'"
        ).fetchone()["consent_status"]
        assert consent == "opt_out"
        # Denetim kaydı email_logs'a yazılmış olmalı
        log = db.execute(
            "SELECT status, rendered_subject FROM email_logs WHERE recipient_email = 'info@cmp-1.com.tr' AND status = 'opt_out'"
        ).fetchone()
        assert log is not None
        assert "İYS RET" in log["rendered_subject"]

    def test_optout_case_insensitive_and_trimmed(self, seeded_campaign):
        db = seeded_campaign
        result = crm_api.record_iys_optout(db, "  INFO@CMP-1.COM.TR ")
        assert result["updated"] == 1

    def test_optout_unknown_email_raises_404(self, seeded_campaign):
        db = seeded_campaign
        with pytest.raises(CrmApiError) as exc_info:
            crm_api.record_iys_optout(db, "yok@boyle.com")
        assert exc_info.value.status == HTTPStatus.NOT_FOUND

    def test_optout_invalid_email_raises_400(self, seeded_campaign):
        db = seeded_campaign
        for bad in ("", "   ", "sql-injection-'", "arada bosluk var@x.com"):
            with pytest.raises(CrmApiError) as exc_info:
                crm_api.record_iys_optout(db, bad)
            assert exc_info.value.status == HTTPStatus.BAD_REQUEST

    def test_optout_company_id_matches_contact(self, seeded_campaign):
        db = seeded_campaign
        crm_api.record_iys_optout(db, "info@cmp-1.com.tr")
        audit = db.execute(
            "SELECT company_id, contact_id FROM email_logs WHERE rendered_subject LIKE '[İYS RET]%'"
        ).fetchone()
        assert audit["company_id"] == "cmp-1"
        assert audit["contact_id"] == "ct-cmp-1"


class TestDeals:
    def test_create_deal_requires_company_and_title(self, isolated_db):
        db = _db(isolated_db)
        with pytest.raises(CrmApiError):
            crm_api.create_deal(db, {"company_id": "", "title": "X"})
        with pytest.raises(CrmApiError):
            crm_api.create_deal(db, {"company_id": "cmp-1", "title": "  "})

    def test_patch_deal_no_fields_raises(self, isolated_db):
        db = _db(isolated_db)
        with pytest.raises(CrmApiError, match="Güncellenecek alan"):
            crm_api.patch_deal(db, "deal-1", {})

    def test_patch_deal_updates_stage(self, seeded_campaign):
        db = seeded_campaign
        out = crm_api.patch_deal(db, "deal-1", {"stage": "Teklif Verildi", "value_amount": 90000})
        assert out["new_stage"] == "Teklif Verildi"
        row = db.execute("SELECT stage, value_amount FROM crm_deals WHERE id = 'deal-1'").fetchone()
        assert row["stage"] == "Teklif Verildi"
        assert row["value_amount"] == 90000.0


class TestLists:
    def test_create_list_requires_name(self, isolated_db):
        db = _db(isolated_db)
        with pytest.raises(CrmApiError, match="Liste adı"):
            crm_api.create_list(db, {"name": "  "})

    def test_create_list_with_members(self, isolated_db):
        db = _db(isolated_db)
        out = crm_api.create_list(db, {"name": "Tersaneler", "company_ids": ["a", "b"]})
        assert out["id"].startswith("lst-")
        count = db.execute("SELECT COUNT(*) FROM list_memberships WHERE list_id = ?", (out["id"],)).fetchone()[0]
        assert count == 2

    def test_add_list_members(self, isolated_db):
        db = _db(isolated_db)
        lst = crm_api.create_list(db, {"name": "L1"})
        out = crm_api.add_list_members(db, lst["id"], ["a", "b", "c"])
        assert out["added"] == 3


class TestEmailInteraction:
    def test_unknown_log_raises_404(self, isolated_db):
        db = _db(isolated_db)
        with pytest.raises(CrmApiError) as exc:
            crm_api.record_email_interaction(db, "log-yok", "open")
        assert exc.value.status == HTTPStatus.NOT_FOUND

    def test_opt_out_updates_contact_consent(self, seeded_campaign):
        db = seeded_campaign
        # cmp-1'e gönderim yap, sonra opt_out tetikle
        result = crm_api.dispatch_campaign_sequence(db, "camp-1", None, ["cmp-1"], False, "127.0.0.1", 8765)
        log_id = result["dispatched"][0]["log_id"]
        crm_api.record_email_interaction(db, log_id, "opt_out")
        consent = db.execute("SELECT consent_status FROM contacts WHERE id = 'ct-cmp-1'").fetchone()["consent_status"]
        assert consent == "opt_out"
        status = db.execute("SELECT status FROM email_logs WHERE id = ?", (log_id,)).fetchone()["status"]
        assert status == "opt_out"

    def test_reply_advances_deal_to_demo(self, seeded_campaign):
        db = seeded_campaign
        result = crm_api.dispatch_campaign_sequence(db, "camp-1", None, ["cmp-1"], False, "127.0.0.1", 8765)
        crm_api.record_email_interaction(db, result["dispatched"][0]["log_id"], "reply")
        stage = db.execute("SELECT stage FROM crm_deals WHERE id = 'deal-1'").fetchone()["stage"]
        assert stage == "Demo/Keşif"
