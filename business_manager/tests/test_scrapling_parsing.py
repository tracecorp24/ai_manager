"""
LOOP1-05: Crawler/scrapling parser fixture testleri.
CANLI AĞ İSTEĞİ YOKTUR — agents/fixtures/ altındaki kayıtlı HTML'lerle koşar.
(scrape_plani.md hukuki çerçevesi: robots.txt uyumu ve agresif istekten kaçınma.)
"""
from pathlib import Path

import pytest

from scrapling_engine import MaritimeScraplingEngine

FIXTURES = Path(__file__).resolve().parents[2] / "agents" / "fixtures"


@pytest.fixture
def impressum_text() -> str:
    return (FIXTURES / "impressum_sample.html").read_text(encoding="utf-8")


@pytest.fixture
def iletisim_text() -> str:
    return (FIXTURES / "iletisim_sample.html").read_text(encoding="utf-8")


class TestExtractEmails:
    def test_impressum_emails_found(self, impressum_text):
        emails = MaritimeScraplingEngine.extract_emails(impressum_text)
        assert "info@hanseatic-werft.de" in emails

    def test_asset_extension_filtered(self, impressum_text):
        emails = MaritimeScraplingEngine.extract_emails(impressum_text)
        # logo.png@example-placeholder.com -> .png uzantılı sahte eşleşme elenmelidir
        assert not any(e.endswith(".png") for e in emails)

    def test_multiple_emails_deduped(self, iletisim_text):
        emails = MaritimeScraplingEngine.extract_emails(iletisim_text)
        assert len(emails) == len(set(emails))
        assert "iletisim@marmarayat.com.tr" in emails
        assert "satinalma@marmarayat.com.tr" in emails


class TestExtractPhones:
    def test_german_phone_found(self, impressum_text):
        phones = MaritimeScraplingEngine.extract_phones(impressum_text)
        assert any("+49" in p for p in phones)

    def test_turkish_phones_found(self, iletisim_text):
        phones = MaritimeScraplingEngine.extract_phones(iletisim_text)
        assert len(phones) >= 2  # sabit hat + mobil

    def test_short_fragments_not_phones(self):
        assert MaritimeScraplingEngine.extract_phones("Tel: 123") == []


class TestCadDetection:
    def test_german_impressum_tech_stack(self, impressum_text):
        cad = MaritimeScraplingEngine.detect_cad_tools(impressum_text)
        # rhino 3d, orca3d, ansys, siemens nx, catia geçmeli
        titles = [c.lower() for c in cad]
        assert "rhino 3d" in titles
        assert "orca3d" in titles
        assert "siemens nx" in titles  # özel title-case kuralı korunmalı
        assert "ansys" in titles

    def test_turkish_contact_tech_stack(self, iletisim_text):
        cad = MaritimeScraplingEngine.detect_cad_tools(iletisim_text)
        assert "Maxsurf" in cad
        assert "Solidworks" in cad  # kw.title() davranışı korunur

    def test_no_false_positives(self):
        assert MaritimeScraplingEngine.detect_cad_tools("Bu sayfada hiçbir araç yok") == []


class TestAntiBan:
    def test_linkedin_blocked(self):
        assert MaritimeScraplingEngine.is_ban_risk_domain("https://www.linkedin.com/company/x")

    def test_normal_domain_allowed(self):
        assert not MaritimeScraplingEngine.is_ban_risk_domain("hanseatic-werft.de")


class TestUnavailableEngine:
    def test_unavailable_engine_returns_empty_result(self):
        engine = MaritimeScraplingEngine(timeout=2)
        if not engine.is_available:
            result = engine.enrich_company_website("example.com")
            assert result["success"] is False
            assert result["emails"] == []
