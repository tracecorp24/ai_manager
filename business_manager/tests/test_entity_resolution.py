"""
LOOP1-01: Entity Resolution unit testleri.
scrape_plani.md §6.1 deterministik tekilleştirme hiyerarşisinin kilidi.
Çalıştırma: python -m pytest business_manager/tests/test_entity_resolution.py -v
"""
import pytest

from entity_resolution import (
    JW_AUTO_THRESHOLD,
    domain_root,
    jaro,
    jaro_winkler,
    normalize_name,
    normalize_phone_e164,
    resolve_candidate,
    validate_vkn,
)


# ---------------------------------------------------------------------------
# normalize_name
# ---------------------------------------------------------------------------

class TestNormalizeName:
    def test_turkish_chars_folded(self):
        assert normalize_name("MARMARA DENİZCİLİK VE YAT SANAYİ A.Ş.") == "marmara denizcilik ve yat sanayi"

    def test_ltd_sti_removed(self):
        assert "ltd" not in normalize_name("Ege Yat Tasarım Ltd. Şti.")
        assert normalize_name("Ege Yat Tasarım Ltd. Şti.") == "ege yat tasarim"

    def test_foreign_suffixes(self):
        assert "gmbh" not in normalize_name("Hanseatic Schiffbau GmbH")
        assert "bv" not in normalize_name("Damen Scheepsbouw BV")

    def test_whitespace_collapsed(self):
        assert normalize_name("  Pera   Marine   ") == "pera marine"

    def test_empty(self):
        assert normalize_name("") == ""


# ---------------------------------------------------------------------------
# validate_vkn (GİB kanonik checksum)
# ---------------------------------------------------------------------------

class TestValidateVkn:
    def test_known_valid_vkn(self):
        # Referans örnek: 1000036109 -> kontrol hanesi 9, GEÇERLİ
        assert validate_vkn("1000036109") is True

    def test_invalid_checksum_rejected(self):
        assert validate_vkn("1000036100") is False

    def test_wrong_length_rejected(self):
        assert validate_vkn("100003610") is False
        assert validate_vkn("10000361090") is False

    def test_non_digit_rejected(self):
        assert validate_vkn("10000361O9") is False  # harf O
        assert validate_vkn(None) is False
        assert validate_vkn("") is False

    def test_all_same_digits_rejected_by_default(self):
        # 4444444444 checksum'dan geçer ama kabul kuralı ile reddedilir
        assert validate_vkn("4444444444") is False
        assert validate_vkn("4444444444", reject_repeated=False) is True

    def test_leading_zero_preserved(self):
        # 9 haneli sicilden türetilen başta sıfırlı numara string olarak ele alınmalı
        assert validate_vkn("0123456789") in (True, False)  # çökmemeli


# ---------------------------------------------------------------------------
# normalize_phone_e164
# ---------------------------------------------------------------------------

class TestNormalizePhoneE164:
    def test_turkish_national_format(self):
        assert normalize_phone_e164("0216 555 12 34") == "+902165551234"

    def test_already_international(self):
        assert normalize_phone_e164("+90 216 555 12 34") == "+902165551234"

    def test_country_code_without_plus(self):
        assert normalize_phone_e164("902165551234") == "+902165551234"

    def test_punctuation_stripped(self):
        assert normalize_phone_e164("+49 (40) 123-456") == "+4940123456"

    def test_garbage_returns_none(self):
        assert normalize_phone_e164("abc") is None
        assert normalize_phone_e164("") is None
        assert normalize_phone_e164(None) is None

    def test_too_short_rejected(self):
        assert normalize_phone_e164("123") is None


# ---------------------------------------------------------------------------
# domain_root
# ---------------------------------------------------------------------------

class TestDomainRoot:
    def test_url_with_path(self):
        assert domain_root("https://www.nauticasuperyachts.it/fleet") == "nauticasuperyachts.it"

    def test_www_stripped(self):
        assert domain_root("www.example.com") == "example.com"

    def test_subdomain_kept_in_root_form(self):
        # kök = www'siz host; subdomain'den kök indirme daha üst katman işidir
        assert domain_root("https://blog.marmara.com.tr/post/1") == "blog.marmara.com.tr"

    def test_invalid(self):
        assert domain_root("") is None
        assert domain_root(None) is None
        assert domain_root("no-dot") is None


# ---------------------------------------------------------------------------
# jaro / jaro_winkler
# ---------------------------------------------------------------------------

class TestJaroWinkler:
    def test_identical(self):
        assert jaro_winkler("marmara yat", "marmara yat") == 1.0

    def test_empty(self):
        assert jaro_winkler("", "abc") == 0.0

    def test_similar_names_above_threshold(self):
        sim = jaro_winkler(normalize_name("Marmara Yat Tasarım A.Ş."),
                           normalize_name("Marmara Yat Tasarım A.S."))
        assert sim >= JW_AUTO_THRESHOLD

    def test_different_names_below_threshold(self):
        sim = jaro_winkler(normalize_name("Pera Marine"), normalize_name("Solent Shipyard"))
        assert sim < JW_AUTO_THRESHOLD

    def test_symmetry(self):
        a, b = "martha", "marhta"
        assert jaro(a, b) == pytest.approx(jaro(b, a))
        assert jaro_winkler(a, b) == pytest.approx(jaro_winkler(b, a))


# ---------------------------------------------------------------------------
# resolve_candidate — §6.1 hiyerarşi sırası
# ---------------------------------------------------------------------------

def _co(**kw):
    base = {"id": kw.pop("id", "x"), "legal_name": "Test", "trust_score": 50}
    base.update(kw)
    return base


class TestResolveCandidateHierarchy:
    def test_rule1_vkn_exact_match_merges_auto(self):
        r = resolve_candidate(_co(vkn="1000036109"), _co(vkn="1000036109"))
        assert r["decision"] == "merge_auto"
        assert r["rule"] == "VKN Kesin Eşleşme"

    def test_rule1_conflicting_vkn_is_conflict_with_trust_winner(self):
        a = _co(id="A", vkn="1000036109", trust_score=95)
        b = _co(id="B", vkn="1000036108", trust_score=70)
        r = resolve_candidate(a, b)
        assert r["decision"] == "conflict"
        assert r["winner"] == "A"
        assert r["loser"] == "B"

    def test_rule2_domain_root_match(self):
        r = resolve_candidate(
            _co(domain="https://www.marmara-yat.com.tr/hakkimizda"),
            _co(domain="marmara-yat.com.tr"),
        )
        assert r["decision"] == "merge_auto"
        assert r["rule"] == "Domain Kökü Eşleşmesi"

    def test_rule3_e164_phone_match(self):
        r = resolve_candidate(
            _co(phones=["0216 555 12 34"]),
            _co(phones=["+90 216 555 1234"]),
        )
        assert r["decision"] == "merge_strong"
        assert r["rule"] == "E.164 Telefon Hash Eşleşmesi"

    def test_rule4_fuzzy_same_city_same_nace_manual_review(self):
        a = _co(legal_name="Marmara Yat Tasarım A.Ş.", province="İstanbul", nace_code="30.12")
        b = _co(legal_name="Marmara Yat Tasarım A.S.", province="İstanbul", nace_code="30.12")
        r = resolve_candidate(a, b)
        assert r["decision"] == "manual_review"
        assert r["similarity"] >= JW_AUTO_THRESHOLD

    def test_rule4_high_similarity_but_different_context_is_conflict(self):
        a = _co(id="A", legal_name="Marmara Yat Tasarım A.Ş.", province="İstanbul", nace_code="30.12", trust_score=90)
        b = _co(id="B", legal_name="Marmara Yat Tasarım A.S.", province="Antalya", nace_code="71.12", trust_score=60)
        r = resolve_candidate(a, b)
        assert r["decision"] == "conflict"
        assert r["winner"] == "A"

    def test_no_match(self):
        r = resolve_candidate(
            _co(legal_name="Pera Marine", province="İstanbul", nace_code="30.12"),
            _co(legal_name="Solent Shipyard", province="Southampton", nace_code="30.12"),
        )
        assert r["decision"] == "no_match"

    def test_hierarchy_order_vkn_beats_domain(self):
        # VKN uyuşmaz ama domain uyuşuyor -> Kural 1 çelişkisi önce gelir
        a = _co(vkn="1000036109", domain="marmara.com.tr", trust_score=90)
        b = _co(vkn="1000036108", domain="marmara.com.tr", trust_score=60)
        r = resolve_candidate(a, b)
        assert r["decision"] == "conflict"
        assert "VKN" in r["rule"]
