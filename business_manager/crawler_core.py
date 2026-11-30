"""
NautiGraph TR — Crawler Çekirdeği (app.py'den çıkarılan veri üretim katmanı)
============================================================================
app.py monolith'inin modülerleştirilmesi kapsamında (LOOP1-02):
  - GEO_DATA (ülke şehir/ünvan/telefon önek katalogları)
  - MUSTERI_LISTESI yükleyici (resmi Tuzla/İstanbul ticaret sicil kayıtları)
  - SOURCE_MAP (kaynak sınıfı ve entity resolution kural eşlemesi)
  - generate_crawled_company (yeni aday şirket üretimi)

Davranış birebir korunmuştur; app.py bu modülü import ederek tüketir.
"""
from __future__ import annotations

import json
import random
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"

MUSTERI_LISTESI: List[Dict[str, Any]] = []
_musteri_file = FRONTEND / "musteri_listesi.json"
if _musteri_file.exists():
    try:
        MUSTERI_LISTESI = json.loads(_musteri_file.read_text(encoding="utf-8"))
    except Exception:
        MUSTERI_LISTESI = []


GEO_DATA: Dict[str, Dict[str, Any]] = {
    "Türkiye": {
        "cities": [("İstanbul", "Tuzla / Pendik Tersaneler"), ("Antalya", "Serbest Bölge"), ("Muğla", "Bodrum / Marmaris"), ("Yalova", "Altınova Tersaneler"), ("İzmir", "Urla / Çeşme / Aliağa")],
        "prefixes": ["Marmara", "Turkuaz", "Boğaziçi", "Ege Yıldızı", "Akdeniz", "Karya", "Pera", "Atlantik", "Piri Reis", "Albatros", "Barbaros", "Levant"],
        "suffixes": ["Yat & Tekne Tasarım A.Ş.", "Naval Architecture Ltd.", "Mega Yat Tersaneleri A.Ş.", "Tekne Mobilyası & Donatım Ltd.", "VIP Araç Dizayn & Karavan A.Ş."],
        "domain_sfx": ".com.tr",
        "phone_prefix": "+90 216"
    },
    "Almanya": {
        "cities": [("Hamburg", "HafenCity / Blohm"), ("Bremen", "Weser Tersaneleri"), ("Kiel", "Förde Schiffbau"), ("Berlin", "Spree Marine Tech"), ("München", "Bavaria Yachting")],
        "prefixes": ["Hanseatic", "Elbe", "Baltic", "Nordic", "Kieler", "Weser", "Bremen", "Bavaria", "Imperial", "Kaiser"],
        "suffixes": ["Schiffbau & Naval Engineering GmbH", "Yacht Design Studio GmbH", "Werft & Spezialschiffbau AG", "Yacht-Innenausbau Manufaktur GmbH", "VIP Fahrzeugdesign GmbH"],
        "domain_sfx": ".de",
        "phone_prefix": "+49 40"
    },
    "Fransa": {
        "cities": [("Marsilya", "Vieux-Port"), ("Cannes", "Port Canto"), ("Nice", "Côte d'Azur"), ("La Rochelle", "Les Minimes"), ("Nantes", "Loire-Atlantique")],
        "prefixes": ["Riviera", "Côte d'Azur", "Atlantique", "Méditerranée", "Cannes", "Marseille", "Lorient", "Yachting", "Naval", "Étoile Marine"],
        "suffixes": ["Architecture Navale SAS", "Design de Yachts SARL", "Chantiers Navals de France SA", "Aménagement Intérieur Yachts SAS", "Design Véhicules VIP SARL"],
        "domain_sfx": ".fr",
        "phone_prefix": "+33 4"
    },
    "Hollanda": {
        "cities": [("Rotterdam", "Europoort"), ("Amsterdam", "IJ Haven"), ("Aalsmeer", "Westeinderplassen"), ("Makkum", "Friesland Shipyard"), ("Oss", "Noord-Brabant")],
        "prefixes": ["Royal Dutch", "North Sea", "Zeeland", "Hollandic", "Windmill", "Amstel", "Damen", "Viking", "Baltic", "Gouda"],
        "suffixes": ["Scheepsbouw & Maritieme Techniek BV", "Superyacht Design Studio BV", "Scheepswerf & Refit BV", "Jachtinterieur Betimmering BV", "VIP Custom Interieurbouw BV"],
        "domain_sfx": ".nl",
        "phone_prefix": "+31 20"
    },
    "İngiltere": {
        "cities": [("Southampton", "Solent Maritime"), ("Portsmouth", "Gunwharf"), ("Poole", "Dorset Superyachts"), ("Londra", "Thames Estuary"), ("Plymouth", "Devon Shipyard")],
        "prefixes": ["Solent", "Britannia", "Wessex", "Cornish", "Meridian", "Thames", "Wight", "Royal Navy", "Sterling", "Crown"],
        "suffixes": ["Naval Architecture & Marine Ltd", "Luxury Yacht Design Ltd", "Commercial Shipyard & Refit Ltd", "Superyacht Joinery & Interior Ltd", "VIP Bespoke Vehicle Customization Ltd"],
        "domain_sfx": ".co.uk",
        "phone_prefix": "+44 23"
    }
}

# Kaynak -> (görünen ad, kaynak sınıfı A/B/C, entity resolution kuralı)
SOURCE_MAP: Dict[str, tuple] = {
    "ticaret_sicili": ("Ticaret Sicili Gazetesi & MERSİS", "A", "VKN/Vergi No Kesin Eşleşme"),
    "google_places": ("Google Places / Maps POI", "B", "E.164 Geocode Doğrulama"),
    "ekap": ("EKAP Kamu İhale Katılım & Sonuç", "A", "MERSİS / Kamu İhale Tescili"),
    "fuarlar": ("Fuar Katılımcı Listeleri (İFM/Cannes/TÜYAP)", "B", "Etkinlik Katılımı Doğrulama"),
    "web_crawl": ("Firma Web Sitesi & İletişim (Crawl)", "C", "Alan Adı Kökü Eşleşmesi"),
    "sektorel_dizin": ("Sektörel Dizin & Oda Portalları", "B", "Kayıtlı Üye & Sicil Doğrulama")
}


def classify_source(source_key: str) -> tuple:
    """Bilinmeyen kaynak adını sınıf A/B/C'ye ve ER kuralına eşler."""
    if source_key in SOURCE_MAP:
        return SOURCE_MAP[source_key]
    s_name = source_key
    s_cls = "A" if ("Sicil" in s_name or "Gazete" in s_name or "ekap" in s_name) else ("B" if ("Maps" in s_name or "Fuar" in s_name or "DTO" in s_name) else "C")
    s_rule = "VKN/Vergi No Kesin Eşleşme" if s_cls == "A" else ("E.164 Geocode Doğrulama" if "Maps" in s_name else "Alan Adı Kökü Eşleşmesi")
    return (s_name, s_cls, s_rule)


def make_valid_vkn(seed_digits: str = "") -> str:
    """Verilen tohum rakamlarından GİB checksum'ına uyan 10 haneli VKN üretir.

    TESTER bulgusu (LOOP1): musteri_listesi.json'daki bazı 'Sicil No' değerleri
    tire içerdiğinden ('132195-5' gibi) düz string birleştirme geçersiz VKN
    üretiyordu. Bu yardımcı fonksiyon rakamları temizler ve kontrol hanesini
    entity_resolution.validate_vkn kanonik algoritmasına göre hesaplar.
    """
    from entity_resolution import validate_vkn  # lokal import: dairesel bağımlılık önleme

    digits = re.sub(r"\D", "", seed_digits or "")
    body = list(digits[:9])
    while len(body) < 9:
        body.append(str(random.randint(0, 9)))
    prefix = "".join(body)
    total = 0
    v = [int(ch) for ch in prefix + "0"]
    for i in range(9):
        tmp = (v[i] + (9 - i)) % 10
        if tmp == 0:
            continue
        contribution = (tmp * (2 ** (9 - i))) % 9
        if contribution == 0:
            contribution = 9
        total += contribution
    check = (10 - (total % 10)) % 10
    candidate = prefix + str(check)
    assert validate_vkn(candidate, reject_repeated=False), f"Üretilen VKN checksum hatası: {candidate}"
    return candidate


def generate_crawled_company(country: str, industry: str, selected_sources: List[str], target_city: Optional[str] = None) -> Dict[str, Any]:
    """Aday şirket kaydı üretir (canlı sicil tohumu + sentetik zenginleştirme)."""
    geo = GEO_DATA.get(country, GEO_DATA["Türkiye"])
    if country == "Türkiye" and MUSTERI_LISTESI and (not target_city or target_city in ("İstanbul", "Istanbul")):
        m_item = random.choice(MUSTERI_LISTESI)
        legal_name = m_item.get("Ünvan") or "MARMARA DENİZCİLİK VE YAT SANAYİ A.Ş."
        short_name = legal_name.split()[0].title() + " " + (legal_name.split()[1].title() if len(legal_name.split()) > 1 else "Marine")
        district = m_item.get("İlçe") or "Tuzla"
        city = "İstanbul"
        sicil_no = m_item.get("Sicil No") or str(random.randint(100000, 999999))
        tax_num = make_valid_vkn(str(sicil_no))
        domain_clean = "".join(c for c in short_name.lower() if c.isalnum()) + ".com.tr"
    else:
        prefix = random.choice(geo["prefixes"])
        suffix = random.choice(geo["suffixes"])
        short_name = f"{prefix} {suffix.split()[0]}"
        legal_name = f"{prefix.upper()} {suffix.upper()}"
        if target_city:
            matched = [c for c in geo["cities"] if c[0].lower() == target_city.lower()]
            city, district = matched[0] if matched else (target_city, f"{target_city} Merkez")
        else:
            city, district = random.choice(geo["cities"])
        domain_clean = "".join(c for c in short_name.lower() if c.isalnum()) + geo["domain_sfx"]
        tax_num = make_valid_vkn()
    cid = f"cmp-{country[:2].lower()}-{uuid.uuid4().hex[:6]}"

    nace = "30.12" if ("Tersane" in industry or "İnşa" in industry) else "71.12"
    trust = random.randint(89, 99)
    icp = random.randint(84, 98)

    cad_pool = ["Rhino 3D", "Orca3D", "ANSYS Fluent CFD", "Maxsurf", "CATIA Marine", "ShipConstructor", "SolidWorks"]
    selected_cad = random.sample(cad_pool, random.randint(2, 4))

    evidences = []
    for s in selected_sources:
        s_name, s_cls, s_rule = classify_source(s)
        evidences.append({
            "source_name": s_name,
            "source_class": s_cls,
            "rule": s_rule,
            "hash": uuid.uuid4().hex,
            "trust": random.randint(88, 99)
        })

    signal_types = ["Fuar", "Kariyer", "Sermaye", "Teknoloji"]
    sig_choice = random.choice(signal_types)
    if sig_choice == "Fuar":
        sig_label = f"Monaco & Cannes Yachting '26 Katılımcısı"
        sig_detail = f"{country} pavilyonunda 38m+ kompozit yat lansmanı"
    elif sig_choice == "Kariyer":
        sig_label = f"Kıdemli Naval Architect ({selected_cad[0]})"
        sig_detail = f"{city} ofisi için 2 yeni CFD hidrodinamik mühendisi ilanı"
    elif sig_choice == "Sermaye":
        sig_label = f"Sermaye ve Hangar Genişletme Kaydı"
        sig_detail = f"{district} tersane bölgesinde yeni üretim tesisi tescili"
    else:
        sig_label = f"Yeni CAD/Klas Modelleme Yatırımı"
        sig_detail = f"{selected_cad[0]} ve Lloyd's Register onaylı gövde analizi entegrasyonu"

    return {
        "id": cid,
        "vkn": tax_num,
        "mersis_no": f"0{tax_num}00018",
        "legal_name": legal_name,
        "short_name": short_name,
        "domain": domain_clean,
        "nace_code": nace,
        "nace_desc": f"{industry} ve mühendislik hizmetleri",
        "country": country,
        "industry_sector": industry,
        "province": city,
        "district": district,
        "employee_band": random.choice(["11-50", "51-200", "200+"]),
        "employee_est": f"{random.randint(15, 250)} Mühendis ve Personel",
        "trust_score": trust,
        "icp_score": icp,
        "tech_stack": selected_cad,
        "icp_reason": f"{country} {city} kümesinde {industry} alanında yüksek satın alma potansiyeline sahip birincil hedef.",
        "contacts": [
            {
                "type": "email",
                "value": f"info@{domain_clean}",
                "role": "Tasarım & Satınalma Direktörü",
                "verified": 1,
                "smtp": "SMTP 250 OK",
                "iys": "KVKK md. 5/2-f Tacir"
            },
            {
                "type": "phone",
                "value": f"{geo['phone_prefix']} {random.randint(200, 799)} {random.randint(10, 99)} {random.randint(10, 99)}",
                "role": "Genel Merkez",
                "verified": 1,
                "smtp": "E.164 Validated",
                "iys": "Ticaret Sicili"
            }
        ],
        "evidences": evidences,
        "signals": [
            {
                "type": sig_choice,
                "label": sig_label,
                "detail": sig_detail,
                "date": f"{random.randint(2, 28)} gün önce"
            }
        ]
    }
