/*
 * NautiGraph TR - Panel Seed Veri Deposu (LOOP3-11 adim 2)
 * js/panel.js icindeki loadLocalSeedFallback() fonksiyonu byte-birebir buraya tasindi.
 * REST API erisilemediginde panelin lokal demo/fallback verisini saglar.
 */
    function loadLocalSeedFallback() {
      COMPANIES = [
        {
                "id": "cmp-01",
                "legal_name": "AEGEAN NAVAL ARCHITECTURE VE YAT TASARIM M├£HEND─░SL─░K A.┼Ş.",
                "short_name": "Aegean Naval Architecture",
                "vkn": "0081492831",
                "mersis_no": "0008149283100001",
                "domain": "aegeannaval.com.tr",
                "nace_code": "71.12",
                "nace_desc": "Deniz m├╝hendisli─şi, naval mimari & s├╝peryat tasar─▒m─▒",
                "province": "─░stanbul",
                "district": "Tuzla",
                "employee_band": "11-50",
                "employee_est": "34 M├╝hendis & Tasar─▒mc─▒",
                "trust_score": 96,
                "icp_score": 94,
                "score_breakdown": {
                        "icp": 96,
                        "freshness": 95,
                        "contact": 92,
                        "intent": 94,
                        "reachability": 90
                },
                "source_classes": [
                        "A",
                        "B",
                        "C"
                ],
                "signals": [
                        {
                                "type": "Fuar",
                                "label": "Monaco Yacht Show '26 Kat─▒l─▒mc─▒s─▒",
                                "date": "18 g├╝n ├Ânce",
                                "detail": "Designer Gallery stand─▒nda 48m Explorer konsepti tan─▒tt─▒",
                                "occurred_at": "18 g├╝n ├Ânce"
                        },
                        {
                                "type": "Kariyer",
                                "label": "K─▒demli Naval Architect (Rhino 3D / Orca3D)",
                                "date": "9 g├╝n ├Ânce",
                                "detail": "Kariyer sayfas─▒nda 2 yeni hidrodinamik uzman ilan─▒ a├ğ─▒ld─▒",
                                "occurred_at": "9 g├╝n ├Ânce"
                        }
                ],
                "contacts": [
                        {
                                "type": "email",
                                "value": "info@aegeannaval.com.tr",
                                "verified": true,
                                "smtp": "SMTP 250 OK",
                                "iys": "Tacir / Me┼şru Menfaat",
                                "confidence": 0.98,
                                "role_title": "Yetkili",
                                "verification_method": "SMTP 250 OK",
                                "legal_basis": "Tacir / Me┼şru Menfaat",
                                "is_verified": 1
                        },
                        {
                                "type": "email",
                                "value": "k.yilmaz@aegeannaval.com.tr",
                                "role": "Kurucu Ba┼ş Mimar",
                                "verified": true,
                                "smtp": "SMTP 250 OK",
                                "iys": "KVKK md.5/2-f",
                                "confidence": 0.94,
                                "role_title": "Kurucu Ba┼ş Mimar",
                                "verification_method": "SMTP 250 OK",
                                "legal_basis": "KVKK md.5/2-f",
                                "is_verified": 1
                        },
                        {
                                "type": "phone",
                                "value": "+90 216 494 82 10",
                                "verified": true,
                                "smtp": "E.164 Sabit Hat",
                                "iys": "Kamuya A├ğ─▒k Sicil",
                                "confidence": 0.99,
                                "role_title": "Yetkili",
                                "verification_method": "E.164 Sabit Hat",
                                "legal_basis": "Kamuya A├ğ─▒k Sicil",
                                "is_verified": 1
                        },
                        {
                                "type": "address",
                                "value": "Evliya ├çelebi Mah. Tersaneler Cad. No:42 Tuzla / ─░stanbul",
                                "verified": true,
                                "smtp": "Geocode Do─şrulanm─▒┼ş",
                                "iys": "Ticaret Sicili",
                                "confidence": 1,
                                "role_title": "Yetkili",
                                "verification_method": "Geocode Do─şrulanm─▒┼ş",
                                "legal_basis": "Ticaret Sicili",
                                "is_verified": 1
                        }
                ],
                "evidences": [
                        {
                                "source": "Ticaret Sicili Gazetesi (Say─▒: 11142)",
                                "cls": "A",
                                "rule": "VKN Kesin E┼şle┼şme",
                                "hash": "e3b0c44298fc1c149afbf4c8996fb924",
                                "date": "2026-10-12",
                                "trust": 99
                        },
                        {
                                "source": "─░MEAK Deniz Ticaret Odas─▒ ├£ye Kayd─▒",
                                "cls": "B",
                                "rule": "MERS─░S + Unvan",
                                "hash": "8f434346648f6b96df89dda901c5176b",
                                "date": "2026-09-28",
                                "trust": 94
                        },
                        {
                                "source": "Monaco Yacht Show Resmi Kat─▒l─▒mc─▒ Listesi",
                                "cls": "B",
                                "rule": "Domain K├Âk├╝ E┼şle┼şmesi",
                                "hash": "2c26b46b68ffc68ff99b453c1d304134",
                                "date": "2026-10-27",
                                "trust": 92
                        },
                        {
                                "source": "aegeannaval.com.tr (JSON-LD Organization)",
                                "cls": "C",
                                "rule": "E.164 Telefon Hash",
                                "hash": "4b227777d4dd1fc61c6f884f48641d02",
                                "date": "2026-11-08",
                                "trust": 85
                        }
                ],
                "tech_stack": [
                        "Rhino 3D",
                        "Orca3D",
                        "ANSYS Fluent CFD",
                        "AutoCAD Marine",
                        "SolidWorks"
                ],
                "icp_reason": "71.12 NACE kodlu, 40m+ s├╝peryat tasar─▒m─▒ yapan ve son 30 g├╝nde hem uluslararas─▒ fuar hem CAD m├╝hendisi al─▒m─▒ sinyali veren birincil hedef."
        },
        {
                "id": "cmp-02",
                "legal_name": "TURQUOISE & BLUE HORIZON YAT ─░N┼ŞA SANAY─░ VE T─░CARET A.┼Ş.",
                "short_name": "Blue Horizon Yachts",
                "vkn": "8710554920",
                "mersis_no": "0871055492000019",
                "domain": "bluehorizonyachts.com.tr",
                "nace_code": "30.12",
                "nace_desc": "E─şlence ve spor ama├ğl─▒ teknelerin in┼şas─▒ (S├╝peryat Tersanesi)",
                "province": "Antalya",
                "district": "Antalya Serbest B├Âlge",
                "employee_band": "200+",
                "employee_est": "285 Personel (Tersane + Tasar─▒m)",
                "trust_score": 98,
                "icp_score": 91,
                "score_breakdown": {
                        "icp": 94,
                        "freshness": 90,
                        "contact": 95,
                        "intent": 86,
                        "reachability": 88
                },
                "source_classes": [
                        "A",
                        "B",
                        "C"
                ],
                "signals": [
                        {
                                "type": "Sermaye",
                                "label": "Sermaye Art─▒┼ş─▒: 120M TL ÔåÆ 250M TL",
                                "date": "24 g├╝n ├Ânce",
                                "detail": "Antalya Serbest B├Âlge 3. hangar yat─▒r─▒m─▒ i├ğin sermaye tescili",
                                "occurred_at": "24 g├╝n ├Ânce"
                        },
                        {
                                "type": "Fuar",
                                "label": "Bosphorus Boat Show '26",
                                "date": "41 g├╝n ├Ânce",
                                "detail": "36m kompozit motoryat lansman─▒",
                                "occurred_at": "41 g├╝n ├Ânce"
                        }
                ],
                "contacts": [
                        {
                                "type": "email",
                                "value": "procurement@bluehorizonyachts.com.tr",
                                "verified": true,
                                "smtp": "SMTP 250 OK",
                                "iys": "Tacir / Me┼şru Menfaat",
                                "confidence": 0.96,
                                "role_title": "Yetkili",
                                "verification_method": "SMTP 250 OK",
                                "legal_basis": "Tacir / Me┼şru Menfaat",
                                "is_verified": 1
                        },
                        {
                                "type": "email",
                                "value": "s.demir@bluehorizonyachts.com.tr",
                                "role": "Tersane Teknik M├╝d├╝r├╝",
                                "verified": true,
                                "smtp": "SMTP 250 OK",
                                "iys": "KVKK md.5/2-f",
                                "confidence": 0.91,
                                "role_title": "Tersane Teknik M├╝d├╝r├╝",
                                "verification_method": "SMTP 250 OK",
                                "legal_basis": "KVKK md.5/2-f",
                                "is_verified": 1
                        },
                        {
                                "type": "phone",
                                "value": "+90 242 259 14 00",
                                "verified": true,
                                "smtp": "E.164 Sabit Hat",
                                "iys": "ASBA┼Ş Rehber",
                                "confidence": 0.99,
                                "role_title": "Yetkili",
                                "verification_method": "E.164 Sabit Hat",
                                "legal_basis": "ASBA┼Ş Rehber",
                                "is_verified": 1
                        },
                        {
                                "type": "address",
                                "value": "Antalya Serbest B├Âlgesi 4. Cadde No:18 Konyaalt─▒ / Antalya",
                                "verified": true,
                                "smtp": "Geocode Do─şrulanm─▒┼ş",
                                "iys": "Ticaret Sicili",
                                "confidence": 1,
                                "role_title": "Yetkili",
                                "verification_method": "Geocode Do─şrulanm─▒┼ş",
                                "legal_basis": "Ticaret Sicili",
                                "is_verified": 1
                        }
                ],
                "evidences": [
                        {
                                "source": "Ticaret Sicili Gazetesi (Say─▒: 11138)",
                                "cls": "A",
                                "rule": "VKN Kesin E┼şle┼şme",
                                "hash": "9f86d081884c7d659a2feaa0c55ad015",
                                "date": "2026-10-21",
                                "trust": 99
                        },
                        {
                                "source": "Antalya ─░hracat├ğ─▒lar Birli─şi (Gemi & Yat)",
                                "cls": "A",
                                "rule": "VKN + ─░hracat├ğ─▒ Kayd─▒",
                                "hash": "1b4f0e9851971998e732078544c96b36",
                                "date": "2026-09-15",
                                "trust": 97
                        },
                        {
                                "source": "Google Places POI (ASBA┼Ş Tersane)",
                                "cls": "B",
                                "rule": "E.164 Telefon Hash",
                                "hash": "60303ae22b998861bce3b28f33eec1be",
                                "date": "2026-11-01",
                                "trust": 88
                        },
                        {
                                "source": "bluehorizonyachts.com.tr (/iletisim)",
                                "cls": "C",
                                "rule": "Domain K├Âk├╝ E┼şle┼şmesi",
                                "hash": "fd61a03af4f77d870fc21e05e7e80678",
                                "date": "2026-11-10",
                                "trust": 84
                        }
                ],
                "tech_stack": [
                        "CATIA V5",
                        "ShipConstructor",
                        "SAP ERP",
                        "Lloyd's Register Rules"
                ],
                "icp_reason": "─░hracat├ğ─▒ s├╝peryat ├╝reticisi, yeni hangar yat─▒r─▒m─▒ ve sermaye art─▒┼ş─▒ nedeniyle y├╝ksek tedarik ve tasar─▒m yaz─▒l─▒m─▒ b├╝t├ğesine sahip."
        },
        {
                "id": "cmp-03",
                "legal_name": "BODRUM KARYA YAT TASARIM VE AH┼ŞAP/KOMPOZ─░T TEKNE SAN. LTD. ┼ŞT─░.",
                "short_name": "Karya Yacht Design & Gulet",
                "vkn": "5240381945",
                "mersis_no": "0524038194500012",
                "domain": "karyayachtdesign.com",
                "nace_code": "30.12",
                "nace_desc": "├ûzel ├╝retim l├╝ks gulet, ketch ve katamaran in┼şas─▒",
                "province": "Mu─şla",
                "district": "Bodrum (─░├ğmeler)",
                "employee_band": "51-200",
                "employee_est": "78 Personel",
                "trust_score": 91,
                "icp_score": 88,
                "score_breakdown": {
                        "icp": 90,
                        "freshness": 88,
                        "contact": 85,
                        "intent": 91,
                        "reachability": 84
                },
                "source_classes": [
                        "A",
                        "B",
                        "C"
                ],
                "signals": [
                        {
                                "type": "Fuar",
                                "label": "Cannes Yachting Festival Kat─▒l─▒mc─▒s─▒",
                                "date": "32 g├╝n ├Ânce",
                                "detail": "28m karbon-epoksi yelkenli katamaran d├╝nya pr├Âmiyeri",
                                "occurred_at": "32 g├╝n ├Ânce"
                        },
                        {
                                "type": "Kariyer",
                                "label": "Kompozit Vakum ─░nf├╝zyon ┼Şefi ─░lan─▒",
                                "date": "12 g├╝n ├Ânce",
                                "detail": "Bodrum ─░├ğmeler tersanesi i├ğin ├╝retim ekibi geni┼şlemesi",
                                "occurred_at": "12 g├╝n ├Ânce"
                        }
                ],
                "contacts": [
                        {
                                "type": "email",
                                "value": "design@karyayachtdesign.com",
                                "verified": true,
                                "smtp": "SMTP 250 OK",
                                "iys": "Tacir / Me┼şru Menfaat",
                                "confidence": 0.95,
                                "role_title": "Yetkili",
                                "verification_method": "SMTP 250 OK",
                                "legal_basis": "Tacir / Me┼şru Menfaat",
                                "is_verified": 1
                        },
                        {
                                "type": "phone",
                                "value": "+90 252 316 74 22",
                                "verified": true,
                                "smtp": "E.164 Sabit Hat",
                                "iys": "BODTO Kayd─▒",
                                "confidence": 0.97,
                                "role_title": "Yetkili",
                                "verification_method": "E.164 Sabit Hat",
                                "legal_basis": "BODTO Kayd─▒",
                                "is_verified": 1
                        },
                        {
                                "type": "address",
                                "value": "─░├ğmeler Mah. Tersaneler B├Âlgesi Sok. No:14 Bodrum / Mu─şla",
                                "verified": true,
                                "smtp": "Geocode Do─şrulanm─▒┼ş",
                                "iys": "Ticaret Sicili",
                                "confidence": 0.98,
                                "role_title": "Yetkili",
                                "verification_method": "Geocode Do─şrulanm─▒┼ş",
                                "legal_basis": "Ticaret Sicili",
                                "is_verified": 1
                        }
                ],
                "evidences": [
                        {
                                "source": "Ticaret Sicili Gazetesi (Bodrum TSM)",
                                "cls": "A",
                                "rule": "VKN Kesin E┼şle┼şme",
                                "hash": "a4ayc44298fc1c149afbf4c8996fb112",
                                "date": "2026-08-19",
                                "trust": 98
                        },
                        {
                                "source": "Bodrum Ticaret Odas─▒ (BODTO) Denizcilik Komitesi",
                                "cls": "B",
                                "rule": "MERS─░S E┼şle┼şmesi",
                                "hash": "77f34346648f6b96df89dda901c5199a",
                                "date": "2026-10-05",
                                "trust": 92
                        },
                        {
                                "source": "karyayachtdesign.com (Sitemap & Footer)",
                                "cls": "C",
                                "rule": "Domain K├Âk├╝ E┼şle┼şmesi",
                                "hash": "91c26b46b68ffc68ff99b453c1d30488",
                                "date": "2026-11-11",
                                "trust": 82
                        }
                ],
                "tech_stack": [
                        "Rhino 3D",
                        "Maxsurf",
                        "Gurit Composite Engineering"
                ],
                "icp_reason": "Geleneksel Bodrum yat├ğ─▒l─▒─ş─▒ndan karbon-kompozit katamaran ├╝retimine ge├ği┼ş yapan y├╝ksek marjl─▒ ihracat├ğ─▒ tersane."
        },
        {
                "id": "cmp-04",
                "legal_name": "MARMARA HYDRO-TECH DEN─░Z M├£HEND─░SL─░─Ş─░ VE KLAS DANI┼ŞMANLIK LTD. ┼ŞT─░.",
                "short_name": "Marmara Hydro-Tech Marine",
                "vkn": "6120894417",
                "mersis_no": "0612089441700014",
                "domain": "marmarahydrotech.com.tr",
                "nace_code": "71.12",
                "nace_desc": "Gemi ve yat stabilite hesaplar─▒, CFD analiz ve klas projelendirme",
                "province": "Yalova",
                "district": "Alt─▒nova",
                "employee_band": "11-50",
                "employee_est": "22 Gemi ─░n┼şaat─▒ M├╝hendisi",
                "trust_score": 94,
                "icp_score": 86,
                "score_breakdown": {
                        "icp": 89,
                        "freshness": 92,
                        "contact": 88,
                        "intent": 82,
                        "reachability": 80
                },
                "source_classes": [
                        "A",
                        "B",
                        "C"
                ],
                "signals": [
                        {
                                "type": "EKAP",
                                "label": "EKAP Kamu Hizmet Al─▒m─▒ (K─▒y─▒ Emniyeti)",
                                "date": "15 g├╝n ├Ânce",
                                "detail": "H─▒zl─▒ kurtarma botu stabilite ve form optimizasyonu ihalesi",
                                "occurred_at": "15 g├╝n ├Ânce"
                        }
                ],
                "contacts": [
                        {
                                "type": "email",
                                "value": "proje@marmarahydrotech.com.tr",
                                "verified": true,
                                "smtp": "SMTP 250 OK",
                                "iys": "Tacir / Me┼şru Menfaat",
                                "confidence": 0.97,
                                "role_title": "Yetkili",
                                "verification_method": "SMTP 250 OK",
                                "legal_basis": "Tacir / Me┼şru Menfaat",
                                "is_verified": 1
                        },
                        {
                                "type": "phone",
                                "value": "+90 226 461 39 80",
                                "verified": true,
                                "smtp": "E.164 Sabit Hat",
                                "iys": "YTSO Kayd─▒",
                                "confidence": 0.95,
                                "role_title": "Yetkili",
                                "verification_method": "E.164 Sabit Hat",
                                "legal_basis": "YTSO Kayd─▒",
                                "is_verified": 1
                        },
                        {
                                "type": "address",
                                "value": "Hersek Mah. Tersaneler Bulvar─▒ No:88/4 Alt─▒nova / Yalova",
                                "verified": true,
                                "smtp": "Geocode Do─şrulanm─▒┼ş",
                                "iys": "Ticaret Sicili",
                                "confidence": 0.99,
                                "role_title": "Yetkili",
                                "verification_method": "Geocode Do─şrulanm─▒┼ş",
                                "legal_basis": "Ticaret Sicili",
                                "is_verified": 1
                        }
                ],
                "evidences": [
                        {
                                "source": "EKAP ─░hale Sonu├ğ ─░lan─▒ (2026/104829)",
                                "cls": "A",
                                "rule": "VKN + ─░hale Y├╝klenici",
                                "hash": "55b0c44298fc1c149afbf4c8996fb331",
                                "date": "2026-10-30",
                                "trust": 99
                        },
                        {
                                "source": "G─░B e-Ar┼şiv VKN Do─şrulama",
                                "cls": "A",
                                "rule": "VKN Checksum + Aktif M├╝kellef",
                                "hash": "33f34346648f6b96df89dda901c5171b",
                                "date": "2026-11-12",
                                "trust": 99
                        },
                        {
                                "source": "Yandex Maps POI (Alt─▒nova)",
                                "cls": "B",
                                "rule": "E.164 Telefon Hash",
                                "hash": "11c26b46b68ffc68ff99b453c1d30499",
                                "date": "2026-10-14",
                                "trust": 84
                        }
                ],
                "tech_stack": [
                        "NAPA",
                        "Maxsurf",
                        "Star-CCM+",
                        "T├╝rk Loydu / RINA"
                ],
                "icp_reason": "Alt─▒nova tersaneler b├Âlgesindeki 14 tersaneye d─▒┼ş kaynak m├╝hendislik ve klas dosyas─▒ haz─▒rlayan kilit karar verici."
        },
        {
                "id": "cmp-05",
                "legal_name": "BOSPHORUS CUSTOM YACHTS & REFIT DEN─░ZC─░L─░K A.┼Ş.",
                "short_name": "Bosphorus Custom Yachts",
                "vkn": "1840729103",
                "mersis_no": "0184072910300018",
                "domain": "bosphoruscustom.com",
                "nace_code": "33.15",
                "nace_desc": "S├╝peryat refit, i├ğ mimari yenileme ve teak g├╝verte uygulamalar─▒",
                "province": "─░stanbul",
                "district": "Pendik (Marinturk)",
                "employee_band": "51-200",
                "employee_est": "64 Personel",
                "trust_score": 89,
                "icp_score": 83,
                "score_breakdown": {
                        "icp": 85,
                        "freshness": 84,
                        "contact": 86,
                        "intent": 80,
                        "reachability": 78
                },
                "source_classes": [
                        "A",
                        "B",
                        "C"
                ],
                "signals": [
                        {
                                "type": "Kariyer",
                                "label": "Yat ─░├ğ Mimar─▒ (3ds Max / Rhino)",
                                "date": "6 g├╝n ├Ânce",
                                "detail": "42m ─░talyan bayrakl─▒ motoryat refit projesi i├ğin al─▒m",
                                "occurred_at": "6 g├╝n ├Ânce"
                        }
                ],
                "contacts": [
                        {
                                "type": "email",
                                "value": "refit@bosphoruscustom.com",
                                "verified": true,
                                "smtp": "SMTP 250 OK",
                                "iys": "Tacir / Me┼şru Menfaat",
                                "confidence": 0.93,
                                "role_title": "Yetkili",
                                "verification_method": "SMTP 250 OK",
                                "legal_basis": "Tacir / Me┼şru Menfaat",
                                "is_verified": 1
                        },
                        {
                                "type": "phone",
                                "value": "+90 216 390 55 12",
                                "verified": true,
                                "smtp": "E.164 Sabit Hat",
                                "iys": "─░MEAK DTO",
                                "confidence": 0.94,
                                "role_title": "Yetkili",
                                "verification_method": "E.164 Sabit Hat",
                                "legal_basis": "─░MEAK DTO",
                                "is_verified": 1
                        },
                        {
                                "type": "address",
                                "value": "Bat─▒ Mah. Ankara Cad. Marina Yan─▒ No:12 Pendik / ─░stanbul",
                                "verified": true,
                                "smtp": "Geocode Do─şrulanm─▒┼ş",
                                "iys": "Ticaret Sicili",
                                "confidence": 0.97,
                                "role_title": "Yetkili",
                                "verification_method": "Geocode Do─şrulanm─▒┼ş",
                                "legal_basis": "Ticaret Sicili",
                                "is_verified": 1
                        }
                ],
                "evidences": [
                        {
                                "source": "Ticaret Sicili Gazetesi (─░stanbul TSM)",
                                "cls": "A",
                                "rule": "VKN Kesin E┼şle┼şme",
                                "hash": "71b0c44298fc1c149afbf4c8996fb884",
                                "date": "2026-07-11",
                                "trust": 98
                        },
                        {
                                "source": "Bosphorus Boat Show Kat─▒l─▒mc─▒ Listesi",
                                "cls": "B",
                                "rule": "Domain K├Âk├╝ E┼şle┼şmesi",
                                "hash": "92f34346648f6b96df89dda901c5122c",
                                "date": "2026-10-04",
                                "trust": 90
                        }
                ],
                "tech_stack": [
                        "Rhino 3D",
                        "3ds Max",
                        "V-Ray",
                        "AutoCAD"
                ],
                "icp_reason": "K─▒┼ş sezonunda Akdeniz'den gelen s├╝peryatlar─▒n i├ğ tasar─▒m ve refit operasyonlar─▒n─▒ y├Âneten y├╝ksek al─▒m s─▒kl─▒kl─▒ ekip."
        },
        {
                "id": "cmp-06",
                "legal_name": "URLA COMPOSITE MARINE VE HIZLI TEKNE TASARIM SAN. T─░C. A.┼Ş.",
                "short_name": "Urla Composite Marine",
                "vkn": "8920416632",
                "mersis_no": "0892041663200011",
                "domain": "urlacomposite.com.tr",
                "nace_code": "30.12",
                "nace_desc": "Karbon fiber tender, chase boat ve elektrikli gezi teknesi ├╝retimi",
                "province": "─░zmir",
                "district": "Urla / ├çe┼şme",
                "employee_band": "11-50",
                "employee_est": "39 Personel",
                "trust_score": 92,
                "icp_score": 81,
                "score_breakdown": {
                        "icp": 84,
                        "freshness": 87,
                        "contact": 79,
                        "intent": 78,
                        "reachability": 75
                },
                "source_classes": [
                        "A",
                        "C"
                ],
                "signals": [
                        {
                                "type": "Sermaye",
                                "label": "T├£B─░TAK TEYDEB 1501 Projesi Onay─▒",
                                "date": "29 g├╝n ├Ânce",
                                "detail": "12m elektrikli hibrit katamaran g├Âvde optimizasyonu Ar-Ge deste─şi",
                                "occurred_at": "29 g├╝n ├Ânce"
                        }
                ],
                "contacts": [
                        {
                                "type": "email",
                                "value": "info@urlacomposite.com.tr",
                                "verified": true,
                                "smtp": "Catch-all Uyar─▒s─▒",
                                "iys": "Tacir / Me┼şru Menfaat",
                                "confidence": 0.82,
                                "role_title": "Yetkili",
                                "verification_method": "Catch-all Uyar─▒s─▒",
                                "legal_basis": "Tacir / Me┼şru Menfaat",
                                "is_verified": 1
                        },
                        {
                                "type": "phone",
                                "value": "+90 232 754 18 90",
                                "verified": true,
                                "smtp": "E.164 Sabit Hat",
                                "iys": "─░ZTO Kayd─▒",
                                "confidence": 0.95,
                                "role_title": "Yetkili",
                                "verification_method": "E.164 Sabit Hat",
                                "legal_basis": "─░ZTO Kayd─▒",
                                "is_verified": 1
                        },
                        {
                                "type": "address",
                                "value": "Zeytinalan─▒ Mah. Liman Yolu No:64 Urla / ─░zmir",
                                "verified": true,
                                "smtp": "Geocode Do─şrulanm─▒┼ş",
                                "iys": "Ticaret Sicili",
                                "confidence": 0.96,
                                "role_title": "Yetkili",
                                "verification_method": "Geocode Do─şrulanm─▒┼ş",
                                "legal_basis": "Ticaret Sicili",
                                "is_verified": 1
                        }
                ],
                "evidences": [
                        {
                                "source": "T├£B─░TAK Destekli Firma Listesi (A S─▒n─▒f─▒)",
                                "cls": "A",
                                "rule": "VKN Kesin E┼şle┼şme",
                                "hash": "44b0c44298fc1c149afbf4c8996fb512",
                                "date": "2026-10-16",
                                "trust": 98
                        },
                        {
                                "source": "WHOIS & CT Log Yeni Subdomain (ar-ge.urlacomposite.com.tr)",
                                "cls": "C",
                                "rule": "Domain K├Âk├╝",
                                "hash": "66f34346648f6b96df89dda901c5188d",
                                "date": "2026-11-02",
                                "trust": 78
                        }
                ],
                "tech_stack": [
                        "Siemens NX",
                        "SolidWorks Simulation",
                        "Torqeedo / Electric Propulsion"
                ],
                "icp_reason": "Ar-Ge hibesi alm─▒┼ş, elektrikli tahrik ve hafif kompozit tekne tasar─▒m─▒ yapan yenilik├ği ├╝retici."
        },
        {
                "id": "cmp-07",
                "legal_name": "ALTINOVA ├çEL─░K VE AL├£M─░NYUM YAT G├ûVDE ─░N┼ŞA SAN. A.┼Ş.",
                "short_name": "Alt─▒nova Alloy Hulls",
                "vkn": "0680912344",
                "mersis_no": "0068091234400015",
                "domain": "altinovaalloy.com.tr",
                "nace_code": "30.11",
                "nace_desc": "Al├╝minyum s├╝peryat g├Âvde (hull & superstructure) ve i┼ş botu in┼şas─▒",
                "province": "Yalova",
                "district": "Alt─▒nova",
                "employee_band": "51-200",
                "employee_est": "112 Personel",
                "trust_score": 90,
                "icp_score": 79,
                "score_breakdown": {
                        "icp": 80,
                        "freshness": 82,
                        "contact": 81,
                        "intent": 76,
                        "reachability": 74
                },
                "source_classes": [
                        "A",
                        "B"
                ],
                "signals": [
                        {
                                "type": "EKAP",
                                "label": "EKAP Deniz Kuvvetleri / Sahil G├╝venlik Alt Y├╝klenici",
                                "date": "38 g├╝n ├Ânce",
                                "detail": "Al├╝minyum karakol botu blok imalat─▒",
                                "occurred_at": "38 g├╝n ├Ânce"
                        }
                ],
                "contacts": [
                        {
                                "type": "email",
                                "value": "teklif@altinovaalloy.com.tr",
                                "verified": true,
                                "smtp": "SMTP 250 OK",
                                "iys": "Tacir / Me┼şru Menfaat",
                                "confidence": 0.94,
                                "role_title": "Yetkili",
                                "verification_method": "SMTP 250 OK",
                                "legal_basis": "Tacir / Me┼şru Menfaat",
                                "is_verified": 1
                        },
                        {
                                "type": "phone",
                                "value": "+90 226 462 90 11",
                                "verified": true,
                                "smtp": "E.164 Sabit Hat",
                                "iys": "Ticaret Sicili",
                                "confidence": 0.96,
                                "role_title": "Yetkili",
                                "verification_method": "E.164 Sabit Hat",
                                "legal_basis": "Ticaret Sicili",
                                "is_verified": 1
                        },
                        {
                                "type": "address",
                                "value": "Tav┼şanl─▒ Beldesi Tersaneler Cad. No:19 Alt─▒nova / Yalova",
                                "verified": true,
                                "smtp": "Geocode Do─şrulanm─▒┼ş",
                                "iys": "Ticaret Sicili",
                                "confidence": 0.98,
                                "role_title": "Yetkili",
                                "verification_method": "Geocode Do─şrulanm─▒┼ş",
                                "legal_basis": "Ticaret Sicili",
                                "is_verified": 1
                        }
                ],
                "evidences": [
                        {
                                "source": "Ticaret Sicili Gazetesi",
                                "cls": "A",
                                "rule": "VKN Kesin E┼şle┼şme",
                                "hash": "12b0c44298fc1c149afbf4c8996fb741",
                                "date": "2026-09-02",
                                "trust": 98
                        },
                        {
                                "source": "Gemi ─░n┼şa Sanayicileri Birli─şi (G─░SB─░R) ├£ye Listesi",
                                "cls": "B",
                                "rule": "Domain + Unvan",
                                "hash": "39f34346648f6b96df89dda901c5145e",
                                "date": "2026-10-19",
                                "trust": 93
                        }
                ],
                "tech_stack": [
                        "Aveva Marine",
                        "AutoCAD",
                        "CNC Plasma Nesting"
                ],
                "icp_reason": "Avrupa tersanelerine yar─▒ mamul al├╝minyum s├╝peryat kabu─şu ihra├ğ eden y├╝ksek tonajl─▒ ├╝retici."
        },
        {
                "id": "cmp-08",
                "legal_name": "STUDIO LYCIA YAT ─░├ç M─░MAR─░ VE END├£STR─░YEL TASARIM LTD. ┼ŞT─░.",
                "short_name": "Studio Lycia Yacht Interiors",
                "vkn": "7810349812",
                "mersis_no": "0781034981200010",
                "domain": "studiolycia.com",
                "nace_code": "71.12",
                "nace_desc": "S├╝peryat d─▒┼ş stil (exterior styling) ve l├╝ks i├ğ mekan tasar─▒m─▒",
                "province": "Mu─şla",
                "district": "G├Âcek / Fethiye",
                "employee_band": "1-10",
                "employee_est": "9 Tasar─▒mc─▒",
                "trust_score": 85,
                "icp_score": 76,
                "score_breakdown": {
                        "icp": 82,
                        "freshness": 78,
                        "contact": 75,
                        "intent": 72,
                        "reachability": 70
                },
                "source_classes": [
                        "A",
                        "B",
                        "C"
                ],
                "signals": [
                        {
                                "type": "Fuar",
                                "label": "Monaco Yacht Show Ziyaret├ği/Kat─▒l─▒mc─▒",
                                "date": "20 g├╝n ├Ânce",
                                "detail": "45m Explorer yat i├ğ mekan konsept sunumu",
                                "occurred_at": "20 g├╝n ├Ânce"
                        }
                ],
                "contacts": [
                        {
                                "type": "email",
                                "value": "hello@studiolycia.com",
                                "verified": true,
                                "smtp": "SMTP 250 OK",
                                "iys": "Tacir / Me┼şru Menfaat",
                                "confidence": 0.91,
                                "role_title": "Yetkili",
                                "verification_method": "SMTP 250 OK",
                                "legal_basis": "Tacir / Me┼şru Menfaat",
                                "is_verified": 1
                        },
                        {
                                "type": "phone",
                                "value": "+90 252 645 21 09",
                                "verified": true,
                                "smtp": "E.164 Sabit Hat",
                                "iys": "Google Places",
                                "confidence": 0.89,
                                "role_title": "Yetkili",
                                "verification_method": "E.164 Sabit Hat",
                                "legal_basis": "Google Places",
                                "is_verified": 1
                        },
                        {
                                "type": "address",
                                "value": "G├Âcek Mah. Marina Cad. No:7/B Fethiye / Mu─şla",
                                "verified": true,
                                "smtp": "Geocode Do─şrulanm─▒┼ş",
                                "iys": "Ticaret Sicili",
                                "confidence": 0.95,
                                "role_title": "Yetkili",
                                "verification_method": "Geocode Do─şrulanm─▒┼ş",
                                "legal_basis": "Ticaret Sicili",
                                "is_verified": 1
                        }
                ],
                "evidences": [
                        {
                                "source": "Ticaret Sicili Gazetesi (Fethiye TSM)",
                                "cls": "A",
                                "rule": "VKN Kesin E┼şle┼şme",
                                "hash": "88b0c44298fc1c149afbf4c8996fb902",
                                "date": "2026-06-14",
                                "trust": 97
                        },
                        {
                                "source": "Google Places POI (G├Âcek Marina)",
                                "cls": "B",
                                "rule": "E.164 Telefon Hash",
                                "hash": "51f34346648f6b96df89dda901c5133a",
                                "date": "2026-10-25",
                                "trust": 85
                        }
                ],
                "tech_stack": [
                        "Rhino 3D",
                        "Unreal Engine 5 (VR Yat Sunumu)",
                        "KeyShot"
                ],
                "icp_reason": "Butik s├╝peryat tasar─▒m ofisi; g├Ârselle┼ştirme, VR ve ├Âzel mobilya/ayd─▒nlatma tedarik├ğileri i├ğin do─şrudan karar verici."
        },
        {
                "id": "cmp-09",
                "legal_name": "TUZLA MAR─░N ELEKTR─░K OTOMASYON VE K├ûPR├£├£ST├£ S─░STEMLER─░ A.┼Ş.",
                "short_name": "Tuzla Marin Otomasyon",
                "vkn": "8690441209",
                "mersis_no": "0869044120900017",
                "domain": "tuzlamarinotomasyon.com.tr",
                "nace_code": "33.15",
                "nace_desc": "Yat elektrik projelendirme, PLC otomasyon ve navigasyon entegrasyonu",
                "province": "─░stanbul",
                "district": "Tuzla",
                "employee_band": "11-50",
                "employee_est": "44 M├╝hendis & Tekniker",
                "trust_score": 88,
                "icp_score": 72,
                "score_breakdown": {
                        "icp": 74,
                        "freshness": 79,
                        "contact": 76,
                        "intent": 65,
                        "reachability": 68
                },
                "source_classes": [
                        "A",
                        "B"
                ],
                "signals": [
                        {
                                "type": "Kariyer",
                                "label": "Marine Elektrik Proje M├╝hendisi (EPLAN)",
                                "date": "21 g├╝n ├Ânce",
                                "detail": "EPLAN Electric P8 bilen m├╝hendis aray─▒┼ş─▒",
                                "occurred_at": "21 g├╝n ├Ânce"
                        }
                ],
                "contacts": [
                        {
                                "type": "email",
                                "value": "muhendislik@tuzlamarinotomasyon.com.tr",
                                "verified": true,
                                "smtp": "SMTP 250 OK",
                                "iys": "Tacir / Me┼şru Menfaat",
                                "confidence": 0.92,
                                "role_title": "Yetkili",
                                "verification_method": "SMTP 250 OK",
                                "legal_basis": "Tacir / Me┼şru Menfaat",
                                "is_verified": 1
                        },
                        {
                                "type": "phone",
                                "value": "+90 216 395 40 77",
                                "verified": true,
                                "smtp": "E.164 Sabit Hat",
                                "iys": "─░MEAK DTO",
                                "confidence": 0.94,
                                "role_title": "Yetkili",
                                "verification_method": "E.164 Sabit Hat",
                                "legal_basis": "─░MEAK DTO",
                                "is_verified": 1
                        },
                        {
                                "type": "address",
                                "value": "Ayd─▒ntepe Mah. G├╝zin Sok. No:11 Tuzla / ─░stanbul",
                                "verified": true,
                                "smtp": "Geocode Do─şrulanm─▒┼ş",
                                "iys": "Ticaret Sicili",
                                "confidence": 0.96,
                                "role_title": "Yetkili",
                                "verification_method": "Geocode Do─şrulanm─▒┼ş",
                                "legal_basis": "Ticaret Sicili",
                                "is_verified": 1
                        }
                ],
                "evidences": [
                        {
                                "source": "Ticaret Sicili Gazetesi",
                                "cls": "A",
                                "rule": "VKN Kesin E┼şle┼şme",
                                "hash": "77b0c44298fc1c149afbf4c8996fb229",
                                "date": "2026-08-03",
                                "trust": 98
                        },
                        {
                                "source": "─░MEAK DTO ├£ye Listesi",
                                "cls": "B",
                                "rule": "MERS─░S E┼şle┼şmesi",
                                "hash": "19f34346648f6b96df89dda901c5166b",
                                "date": "2026-09-30",
                                "trust": 92
                        }
                ],
                "tech_stack": [
                        "EPLAN Electric P8",
                        "AutoCAD Electrical",
                        "Siemens Marine PLC"
                ],
                "icp_reason": "Tuzla tersanelerindeki yat projelerinin elektrik ve otomasyon tasar─▒m paketlerini ├╝stlenen kilit m├╝hendislik firmas─▒."
        },
        {
                "id": "cmp-10",
                "legal_name": "EGE MAV─░ KEEL VE ARMA DONANIM M├£HEND─░SL─░K LTD. ┼ŞT─░.",
                "short_name": "Ege Mavi Rigging & Keel",
                "vkn": "3250618890",
                "mersis_no": "0325061889000013",
                "domain": "egemavirigging.com",
                "nace_code": "30.12",
                "nace_desc": "Yelkenli yat salma (keel) d├Âk├╝m├╝, karbon direk ve arma tasar─▒m─▒",
                "province": "─░zmir",
                "district": "├çe┼şme",
                "employee_band": "1-10",
                "employee_est": "10 Uzman",
                "trust_score": 82,
                "icp_score": 68,
                "score_breakdown": {
                        "icp": 70,
                        "freshness": 72,
                        "contact": 68,
                        "intent": 64,
                        "reachability": 65
                },
                "source_classes": [
                        "A",
                        "C"
                ],
                "signals": [
                        {
                                "type": "Fuar",
                                "label": "─░zmir Boat Show Kat─▒l─▒mc─▒s─▒",
                                "date": "48 g├╝n ├Ânce",
                                "detail": "Performans yelkenli salma ve hidrolik arma ├ğ├Âz├╝mleri",
                                "occurred_at": "48 g├╝n ├Ânce"
                        }
                ],
                "contacts": [
                        {
                                "type": "email",
                                "value": "info@egemavirigging.com",
                                "verified": true,
                                "smtp": "SMTP 250 OK",
                                "iys": "Tacir / Me┼şru Menfaat",
                                "confidence": 0.89,
                                "role_title": "Yetkili",
                                "verification_method": "SMTP 250 OK",
                                "legal_basis": "Tacir / Me┼şru Menfaat",
                                "is_verified": 1
                        },
                        {
                                "type": "phone",
                                "value": "+90 232 712 63 40",
                                "verified": true,
                                "smtp": "E.164 Sabit Hat",
                                "iys": "Web JSON-LD",
                                "confidence": 0.87,
                                "role_title": "Yetkili",
                                "verification_method": "E.164 Sabit Hat",
                                "legal_basis": "Web JSON-LD",
                                "is_verified": 1
                        },
                        {
                                "type": "address",
                                "value": "Dalyan Mah. Marina Yolu No:28 ├çe┼şme / ─░zmir",
                                "verified": true,
                                "smtp": "Geocode Do─şrulanm─▒┼ş",
                                "iys": "Ticaret Sicili",
                                "confidence": 0.94,
                                "role_title": "Yetkili",
                                "verification_method": "Geocode Do─şrulanm─▒┼ş",
                                "legal_basis": "Ticaret Sicili",
                                "is_verified": 1
                        }
                ],
                "evidences": [
                        {
                                "source": "Ticaret Sicili Gazetesi (├çe┼şme TSM)",
                                "cls": "A",
                                "rule": "VKN Kesin E┼şle┼şme",
                                "hash": "63b0c44298fc1c149afbf4c8996fb418",
                                "date": "2026-05-22",
                                "trust": 96
                        },
                        {
                                "source": "egemavirigging.com (─░leti┼şim Sayfas─▒)",
                                "cls": "C",
                                "rule": "Domain K├Âk├╝",
                                "hash": "22f34346648f6b96df89dda901c5111f",
                                "date": "2026-10-18",
                                "trust": 79
                        }
                ],
                "tech_stack": [
                        "SolidWorks",
                        "FEA Stress Analysis"
                ],
                "icp_reason": "Yelkenli yat ├╝reticilerine ├Âzel salma ve arma m├╝hendisli─şi sa─şlayan ni┼ş tedarik├ği."
        }
];

      SAVED_LISTS = [
        {
                "id": "lst-1",
                "name": "Tuzla & Yalova S├╝peryat Tasar─▒m Ofisleri",
                "type": "Dinamik Liste (ICP ÔëÑ 80)",
                "companyIds": [
                        "cmp-01",
                        "cmp-04",
                        "cmp-05",
                        "cmp-07"
                ],
                "updated": "12 dk ├Ânce"
        },
        {
                "id": "lst-2",
                "name": "Fuar Kat─▒l─▒mc─▒s─▒ ─░hracat├ğ─▒ Tersaneler",
                "type": "Statik Liste",
                "companyIds": [
                        "cmp-02",
                        "cmp-03",
                        "cmp-08"
                ],
                "updated": "2 g├╝n ├Ânce"
        }
];

      CRM_DEALS = [
        {
                "id": "deal-01",
                "company_id": "cmp-01",
                "company_name": "Aegean Naval Architecture",
                "title": "Rhino/Orca3D CFD Entegrasyonu",
                "stage": "Yeni",
                "value_amount": 45000,
                "currency": "EUR",
                "assigned_to": "Emin A.",
                "proposal_scope": "CFD ve Klas Onay M├╝hendislik Lisans─▒"
        },
        {
                "id": "deal-02",
                "company_id": "cmp-02",
                "company_name": "Blue Horizon Yachts",
                "title": "3. Hangar Tersane ERP & Proje Y├Ânetimi",
                "stage": "─░leti┼şim Kuruldu",
                "value_amount": 120000,
                "currency": "EUR",
                "assigned_to": "Emin A.",
                "proposal_scope": "Antalya Serbest B├Âlge Tersane Otomasyonu"
        },
        {
                "id": "deal-03",
                "company_id": "cmp-03",
                "company_name": "Karya Yacht Design & Gulet",
                "title": "28m Katamaran Stabilite Hesaplama",
                "stage": "Demo/Ke┼şif",
                "value_amount": 35000,
                "currency": "EUR",
                "assigned_to": "Emin A.",
                "proposal_scope": "Karbon-Epoksi Kompozit Yap─▒sal Analiz"
        },
        {
                "id": "deal-04",
                "company_id": "cmp-04",
                "company_name": "Marmara Hydro-Tech Marine",
                "title": "Klas Dan─▒┼şmanl─▒k Projesi",
                "stage": "Teklif Verildi",
                "value_amount": 58000,
                "currency": "EUR",
                "assigned_to": "Emin A.",
                "proposal_scope": "Alt─▒nova Tersaneler B├Âlgesi Gemi Stabilite Mod├╝l├╝"
        },
        {
                "id": "deal-05",
                "company_id": "cmp-05",
                "company_name": "Bosphorus Custom Yachts",
                "title": "42m ├çelik Motoryat Donat─▒m",
                "stage": "Kazan─▒ld─▒",
                "value_amount": 85000,
                "currency": "EUR",
                "assigned_to": "Emin A.",
                "proposal_scope": "Tuzla Tersanesi Tam Donat─▒m Takip Sistemi"
        }
];

      DEDUP_QUEUE = [
        {
                "id": "dq-1",
                "similarity": 0.95,
                "reason": "Jaro-Winkler 0.95 + Ayn─▒ ─░l├ğe (Tuzla) + Ayn─▒ NACE (71.12)",
                "left": {
                        "name": "AEGEAN NAVAL ARCHITECTURE VE YAT TASARIM M├£H. A.┼Ş.",
                        "source": "A S─▒n─▒f─▒ ÔÇó Ticaret Sicili (VKN: 0081492831)",
                        "address": "Evliya ├çelebi Mah. Tersaneler Cad. No:42 Tuzla"
                },
                "right": {
                        "name": "AEGEAN NAVAL YAT TASARIM OF─░S─░",
                        "source": "B S─▒n─▒f─▒ ÔÇó Google Places POI (VKN Eksik)",
                        "address": "Tersaneler Caddesi No:42/B Tuzla ─░stanbul"
                }
        },
        {
                "id": "dq-2",
                "similarity": 0.93,
                "reason": "Jaro-Winkler 0.93 + Ayn─▒ ─░l├ğe (Bodrum) + E.164 Telefon Benzerli─şi",
                "left": {
                        "name": "BODRUM KARYA YAT TASARIM VE AH┼ŞAP TEKNE SAN. LTD. ┼ŞT─░.",
                        "source": "A S─▒n─▒f─▒ ÔÇó BODTO & Ticaret Sicili (VKN: 5240381945)",
                        "address": "─░├ğmeler Mah. Tersaneler B├Âlgesi Sok. No:14 Bodrum"
                },
                "right": {
                        "name": "KARYA YACHT DESIGN BODRUM ┼ŞUBES─░",
                        "source": "C S─▒n─▒f─▒ ÔÇó Fuar Katalo─şu (Cannes '26)",
                        "address": "─░├ğmeler Tersaneler Mevkii No:14 Bodrum/Mu─şla"
                }
        },
        {
                "id": "dq-3",
                "similarity": 0.92,
                "reason": "Jaro-Winkler 0.92 + Ayn─▒ ─░l (Antalya) + Domain K├Âk├╝ Benzerli─şi",
                "left": {
                        "name": "TURQUOISE & BLUE HORIZON YAT ─░N┼ŞA SAN. A.┼Ş.",
                        "source": "A S─▒n─▒f─▒ ÔÇó Antalya Serbest B├Âlge Sicili",
                        "address": "Antalya Serbest B├Âlgesi 4. Cad. No:18"
                },
                "right": {
                        "name": "BLUE HORIZON MARINE DESIGN STUDIO",
                        "source": "B S─▒n─▒f─▒ ÔÇó Sekt├Ârel Dizin & Oda Portallar─▒",
                        "address": "Konyaalt─▒ / Antalya"
                }
        }
];
    }
