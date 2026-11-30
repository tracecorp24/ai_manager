"""
NautiGraph TR — Deterministik Entity Resolution Modülü
======================================================
scrape_plani.md §6.1'deki tekilleştirme hiyerarşisinin kod karşılığı:

1. VKN / KVK / SIREN / Company Number eşleşmesi  -> Otomatik birleştir (Kesin Kimlik)
2. Domain kökü eşleşmesi                          -> Otomatik birleştir
3. Normalize telefon hash'i (E.164)               -> Güçlü sinyal ile birleştir
4. Fuzzy unvan eşleşmesi (Jaro-Winkler >= 0.92) + aynı şehir + aynı NACE -> Manuel inceleme kuyruğu
5. Çelişkili veri                                 -> trust_score yüksek olan kazanır, ezilen kayıt
                                                     silinmez, merged_into ile bağlanır.

Bu modül pure fonksiyonlardan oluşur; DB'ye veya ağa bağımlılığı yoktur
(bu yüzden test edilebilirliği %100'dür).
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, Optional

# Jaro-Winkler otomatik birleştirme eşiği (scrape_plani.md §6.1 madde 4)
JW_AUTO_THRESHOLD = 0.92

# Türkçe karakter normalizasyon haritası (ASCII fold)
_TR_FOLD = str.maketrans({
    "ı": "i", "İ": "i", "ğ": "g", "Ğ": "g",
    "ü": "u", "Ü": "u", "ş": "s", "Ş": "s",
    "ö": "o", "Ö": "o", "ç": "c", "Ç": "c",
})

# Ticari unvan ekleri: normalize ederken sökülür (hem TR hem hedef ülke sonekleri)
_LEGAL_SUFFIXES = [
    "a.s.", "a.s", "a.ş.", "a.ş", "anonim sirketi", "anonim şirketi",
    "limited sirketi", "limited şirketi", "ltd.şti.", "ltd.şti", "ltd sti",
    "ltd.", "ltd", "tic. ve san.", "ticaret", "sanayi ve ticaret",
    "gmbh", "gmbh & co. kg", "ag", "bv", "b.v.", "nv", "n.v.",
    "sas", "s.a.s", "sarl", "s.a.r.l", "sa", "s.a.", "gmbh co kg",
    "limited", "ltd", "plc", "llc", "inc", "corporation", "company",
]


def fold_ascii(text: str) -> str:
    """Türkçe/Avrupa karakterleri ASCII karşılıklarına indirger ve lower-case yapar."""
    if not text:
        return ""
    folded = text.translate(_TR_FOLD)
    folded = unicodedata.normalize("NFKD", folded)
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch))
    return folded.lower()


def normalize_name(name: str) -> str:
    """Şirket ünvanını fuzzy eşleşmeye hazırlar: ASCII fold + noktalama temizliği + sonek sökme."""
    if not name:
        return ""
    text = fold_ascii(name)
    text = re.sub(r"[^\w\s&]", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip()
    low = f" {text} "
    for suf in sorted(_LEGAL_SUFFIXES, key=len, reverse=True):
        s = fold_ascii(suf).strip(". ")
        s = re.sub(r"[^\w ]", " ", s)
        s = re.sub(r"\s+", " ", s).strip()
        if s and f" {s} " in low:
            low = low.replace(f" {s} ", " ")
    return re.sub(r"\s+", " ", low).strip()


def validate_vkn(vkn: Optional[str], reject_repeated: bool = True) -> bool:
    """10 haneli Türk Vergi Kimlik No kontrol hanesi doğrulaması (GİB uyumlu).

    Kanonik algoritma (i = 0..8):
        tmp[i]     = (v[i] + (9 - i)) mod 10
        katkı[i]   = (tmp[i] * 2^(9-i)) mod 9   (tmp[i] == 0 ise katkı yok;
                                                 sonuç 0 ve tmp != 0 ise katkı = 9)
        v[9]       = (10 - (toplam mod 10)) mod 10

    Not: '4444444444' checksum'dan geçer ancak gerçek mükellef değildir;
    reject_repeated=True iken tüm haneleri aynı olan numaralar reddedilir
    (üstüne konmuş kabul kuralıdır, algoritmanın parçası değildir).
    """
    if not vkn or not isinstance(vkn, str) or not vkn.isdigit() or len(vkn) != 10:
        return False
    v = [int(c) for c in vkn]
    total = 0
    for i in range(9):
        tmp = (v[i] + (9 - i)) % 10
        if tmp == 0:
            continue
        contribution = (tmp * (2 ** (9 - i))) % 9
        if contribution == 0:
            contribution = 9
        total += contribution
    check = (10 - (total % 10)) % 10
    if check != v[9]:
        return False
    if reject_repeated and len(set(v)) == 1:
        return False
    return True


def normalize_phone_e164(raw: Optional[str], default_country_code: str = "90") -> Optional[str]:
    """Telefonu E.164 (+90...) formatına normalize eder. Geçersizse None döner.

    Kurallar:
      - Sadece rakamlar kalır ('+', boşluk, tire, parantez atılır).
      - Başında 0 varsa (ulusal format, örn 0216 xxx xx xx) ülke kodu eklenir.
      - Ülke koduyla başlıyorsa dokunulmaz.
      - Toplam uzunluk 10-15 rakam aralığında değilse geçersiz.
    """
    if not raw:
        return None
    has_plus = raw.strip().startswith("+")
    digits = re.sub(r"\D", "", raw)
    if not digits:
        return None
    if has_plus:
        e164 = digits
    elif digits.startswith("0"):
        e164 = default_country_code + digits[1:]
    elif digits.startswith(default_country_code):
        e164 = digits
    else:
        e164 = default_country_code + digits
    if not (10 <= len(e164) <= 15):
        return None
    return "+" + e164


def domain_root(url_or_domain: Optional[str]) -> Optional[str]:
    """URL veya domain'i kök alan adına indirger. 'https://www.sub.x.com.tr/a' -> 'x.com.tr'."""
    if not url_or_domain:
        return None
    text = url_or_domain.strip().lower()
    text = re.sub(r"^https?://", "", text)
    text = text.split("/")[0].split("?")[0].split(":")[0]
    text = text.removeprefix("www.")
    if not text or "." not in text:
        return None
    return text


def jaro(s1: str, s2: str) -> float:
    """Jaro benzerlik skoru [0, 1]."""
    if s1 == s2:
        return 1.0
    len1, len2 = len(s1), len(s2)
    if not len1 or not len2:
        return 0.0
    match_distance = max(len1, len2) // 2 - 1
    if match_distance < 0:
        match_distance = 0
    s1_matches = [False] * len1
    s2_matches = [False] * len2
    matches = 0
    transpositions = 0
    for i in range(len1):
        start = max(0, i - match_distance)
        end = min(i + match_distance + 1, len2)
        for j in range(start, end):
            if s2_matches[j] or s1[i] != s2[j]:
                continue
            s1_matches[i] = s2_matches[j] = True
            matches += 1
            break
    if matches == 0:
        return 0.0
    k = 0
    for i in range(len1):
        if not s1_matches[i]:
            continue
        while not s2_matches[k]:
            k += 1
        if s1[i] != s2[k]:
            transpositions += 1
        k += 1
    m = matches
    return (m / len1 + m / len2 + (m - transpositions / 2) / m) / 3


def jaro_winkler(s1: str, s2: str, prefix_scale: float = 0.1, max_prefix: int = 4) -> float:
    """Jaro-Winkler benzerlik skoru [0, 1]. Ön ek benzerliğine bonus verir."""
    j = jaro(s1, s2)
    if j < 0.7:
        return j
    prefix = 0
    for a, b in zip(s1[:max_prefix], s2[:max_prefix]):
        if a != b:
            break
        prefix += 1
    return j + prefix * prefix_scale * (1 - j)


def resolve_candidate(left: Dict[str, Any], right: Dict[str, Any]) -> Dict[str, Any]:
    """İki şirket aday kaydını scrape_plani.md §6.1 hiyerarşisine göre kararlar.

    Her kayıt dict'i şu alanları içerebilir: vkn, domain, phones (list),
    legal_name, normalized_name, province, nace_code, trust_score.

    Dönen yapı:
      decision: 'merge_auto' | 'merge_strong' | 'manual_review' | 'conflict' | 'no_match'
      rule: insan-okur kural açıklaması (source_evidence.resolution_rule'a yazılır)
      similarity: Jaro-Winkler skoru (0-1)
      winner/loser: 'conflict' kararında trust_score'u yüksek olan kaydın kimliği
    """
    l_norm = left.get("normalized_name") or normalize_name(left.get("legal_name", ""))
    r_norm = right.get("normalized_name") or normalize_name(right.get("legal_name", ""))

    # Kural 1: VKN kesin eşleşme
    lv, rv = (left.get("vkn") or "").strip() or None, (right.get("vkn") or "").strip() or None
    if lv and rv:
        if lv == rv:
            return {"decision": "merge_auto", "rule": "VKN Kesin Eşleşme", "similarity": 1.0}
        # İki farklı VKN varsa: kesin kimlik çelişkisi — trust kazanır
        lw, rw = float(left.get("trust_score") or 0), float(right.get("trust_score") or 0)
        if lw >= rw:
            winner, loser = left, right
        else:
            winner, loser = right, left
        return {
            "decision": "conflict",
            "rule": "Farklı VKN — trust_score yüksek olan kazanır, ezilen merged_into ile bağlanır",
            "similarity": jaro_winkler(l_norm, r_norm),
            "winner": winner.get("id"),
            "loser": loser.get("id"),
        }

    # Kural 2: Domain kökü eşleşmesi
    ld = domain_root(left.get("domain"))
    rd = domain_root(right.get("domain"))
    if ld and rd and ld == rd:
        return {"decision": "merge_auto", "rule": "Domain Kökü Eşleşmesi", "similarity": 1.0}

    # Kural 3: E.164 telefon hash eşleşmesi
    l_phones = {normalize_phone_e164(p) for p in (left.get("phones") or []) if normalize_phone_e164(p)}
    r_phones = {normalize_phone_e164(p) for p in (right.get("phones") or []) if normalize_phone_e164(p)}
    common_phones = l_phones & r_phones
    if common_phones:
        return {
            "decision": "merge_strong",
            "rule": "E.164 Telefon Hash Eşleşmesi",
            "similarity": jaro_winkler(l_norm, r_norm),
        }

    # Kural 4: Fuzzy unvan + aynı şehir + aynı NACE -> manuel inceleme
    sim = jaro_winkler(l_norm, r_norm)
    same_province = (left.get("province") or "").strip().lower() == (right.get("province") or "").strip().lower()
    same_nace = (left.get("nace_code") or "").strip() == (right.get("nace_code") or "").strip()
    if sim >= JW_AUTO_THRESHOLD and same_province and same_nace:
        return {
            "decision": "manual_review",
            "rule": f"Jaro-Winkler >= {JW_AUTO_THRESHOLD} + Aynı İl + Aynı NACE",
            "similarity": round(sim, 4),
        }

    # Kural 5: Yüksek benzerlik ama bağlam çelişkili -> çelişki kuyruğu
    if sim >= JW_AUTO_THRESHOLD and not (same_province and same_nace):
        lw, rw = float(left.get("trust_score") or 0), float(right.get("trust_score") or 0)
        winner, loser = (left, right) if lw >= rw else (right, left)
        return {
            "decision": "conflict",
            "rule": "Yüksek unvan benzerliği ancak konum/NACE çelişkisi — trust_score kazanır",
            "similarity": round(sim, 4),
            "winner": winner.get("id"),
            "loser": loser.get("id"),
        }

    return {"decision": "no_match", "rule": "Eşleşme yok", "similarity": round(sim, 4)}
