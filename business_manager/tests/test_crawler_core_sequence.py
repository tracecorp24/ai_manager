"""
LOOP1-02: crawler_core ve sequence_engine unit testleri.
app.py'den çıkarılan katmanların davranış birebir korumasını doğrular.
"""
import pytest

import crawler_core
from crawler_core import GEO_DATA, SOURCE_MAP, classify_source, generate_crawled_company
from sequence_engine import build_legal_footer, build_opt_out_link, compose_dispatch, render_template


class TestCrawlerCore:
    def test_geo_data_covers_five_countries(self):
        expected = {"Türkiye", "Almanya", "Fransa", "Hollanda", "İngiltere"}
        assert expected.issubset(set(GEO_DATA.keys()))

    def test_source_map_classes(self):
        assert SOURCE_MAP["ticaret_sicili"][1] == "A"
        assert SOURCE_MAP["google_places"][1] == "B"
        assert SOURCE_MAP["web_crawl"][1] == "C"

    def test_classify_source_known_and_unknown(self):
        assert classify_source("ticaret_sicili") == SOURCE_MAP["ticaret_sicili"]
        name, cls, rule = classify_source("Bilinmeyen Kaynak")
        assert cls == "C"  # Sicil/Gazete/ekap/Maps/Fuar anahtar kelimesi yok

    def test_generated_record_shape(self):
        c = generate_crawled_company("Türkiye", "Mega Yat Tersaneleri", ["ticaret_sicili", "web_crawl"])
        # Orijinal davranış korunur: cmp-{ülkenin ilk 2 harfi}-{uuid hex}
        assert c["id"].startswith("cmp-")
        assert len(c["id"].split("-")[-1]) == 6
        assert c["nace_code"] == "30.12"
        assert c["domain"].endswith(".com.tr")
        from entity_resolution import validate_vkn
        assert validate_vkn(c["vkn"], reject_repeated=False), f"Üretilen VKN geçersiz: {c['vkn']}"
        assert len(c["contacts"]) == 2
        assert len(c["evidences"]) == 2
        assert len(c["signals"]) == 1
        assert c["evidences"][0]["source_class"] in ("A", "B", "C")

    def test_design_industry_gets_nace_7112(self):
        c = generate_crawled_company("Almanya", "Yat Tasarım Ofisi", ["fuarlar"])
        assert c["nace_code"] == "71.12"
        assert c["domain"].endswith(".de")

    def test_target_city_respected(self):
        c = generate_crawled_company("Fransa", "Yat Tasarım", ["fuarlar"], target_city="Cannes")
        assert c["province"] == "Cannes"

    def test_unknown_country_falls_back_to_turkiye(self):
        c = generate_crawled_company("Atlantis", "Yat Tasarım", [])
        assert c["province"] in {ct for ct, _ in GEO_DATA["Türkiye"]["cities"]}


class TestSequenceEngine:
    def test_render_template_replaces_variables(self):
        subject, body = render_template(
            "Sayin {{firma_adi}}",
            "{{sehir}} icin {{tespit_edilen_cad}} firsati",
            {"{{firma_adi}}": "Marmara Marine", "{{sehir}}": "İstanbul", "{{tespit_edilen_cad}}": "Rhino 3D"},
        )
        assert subject == "Sayin Marmara Marine"
        assert body == "İstanbul icin Rhino 3D firsati"

    def test_render_template_no_placeholder_left(self):
        subject, body = render_template("{{a}} {{b}}", "{{a}}-{{b}}-{{a}}", {"{{a}}": "X", "{{b}}": "Y"})
        assert subject == "X Y"
        assert body == "X-Y-X"

    def test_legal_footer_contains_opt_out_and_legal_basis(self):
        footer = build_legal_footer("Marmara Denizcilik A.Ş.", "http://x/opt-out?email=a@b.c")
        assert "6563 sayılı Kanun" in footer
        assert "KVKK md. 5/2-f" in footer
        assert "http://x/opt-out?email=a@b.c" in footer
        assert "Marmara Denizcilik A.Ş." in footer

    def test_opt_out_link_encodes_params(self):
        link = build_opt_out_link("127.0.0.1", 8765, "info@marmara.com.tr", "cmp-tu-abc123")
        assert link.startswith("http://127.0.0.1:8765/api/email-logs/opt-out?email=")
        assert "cid=cmp-tu-abc123" in link

    def test_compose_dispatch_full_flow(self):
        comp = {"id": "cmp-1", "legal_name": "Test Yat A.Ş."}
        out = compose_dispatch(
            "Merhaba {{firma_adi}}", "Içerik {{sehir}}",
            comp, "info@testyat.com.tr", {"{{firma_adi}}": "Test Yat", "{{sehir}}": "Tuzla"},
        )
        assert out["subject"] == "Merhaba Test Yat"
        assert out["body"].startswith("Içerik Tuzla")
        assert "İletişim listesinden çıkmak için" in out["body"]
        # RET LİNKİ OLMAYAN GÖVDE REDDEDİLİR (REVIEWER gate)
        assert out["opt_out_link"] in out["body"]
