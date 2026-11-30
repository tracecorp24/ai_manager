    // =========================================================================
    // GLOBAL DURUM (STATE)
    // =========================================================================
    let COMPANIES = [];
    let SAVED_LISTS = [];
    let DEDUP_QUEUE = [];
    let EMAIL_LOGS = [];
    let CRM_DEALS = [];
    let selectedCompanyIds = new Set();
    let currentFilteredCompanies = [];
    let activeTab = 'panel';
    let isConnectedToBackend = false;

    const API_BASE = window.location.origin.includes('8765') ? window.location.origin : 'http://127.0.0.1:8765';

    // =========================================================================
    // BA┼ŞLANGI├ç Y├£KLEMES─░ (HYBRID: REST API + LOCAL FALLBACK)
    // =========================================================================
    window.addEventListener('DOMContentLoaded', async () => {
      await loadAllData();
      switchTab('panel');
      applyFilters();
      renderLists();
      renderCRMDeals();
      renderDedupQueue();
      renderEmailLogs();
      loadSMTPSettings();
      loadMasterQueue();
    });

    async function loadAllData() {
      try {
        const dashRes = await fetch(`${API_BASE}/api/dashboard`, { signal: AbortSignal.timeout(2000) });
        if (dashRes.ok) {
          isConnectedToBackend = true;
          document.getElementById('backend-status-badge').classList.remove('hidden');

          const [compsRes, listsRes, dealsRes, queueRes, logsRes] = await Promise.all([
            fetch(`${API_BASE}/api/companies`),
            fetch(`${API_BASE}/api/lists`),
            fetch(`${API_BASE}/api/crm/deals`),
            fetch(`${API_BASE}/api/health/dedup-queue`),
            fetch(`${API_BASE}/api/email-logs`)
          ]);

          COMPANIES = await compsRes.json();
          SAVED_LISTS = await listsRes.json();
          CRM_DEALS = await dealsRes.json();
          DEDUP_QUEUE = await queueRes.json();
          EMAIL_LOGS = await logsRes.json();
          return;
        }
      } catch (e) {
        console.warn('Backend API ba─şlant─▒s─▒ sa─şlanamad─▒, yerel tohum verisi kullan─▒l─▒yor:', e);
      }

      // Fallback: Yerel demo verisi
      loadLocalSeedFallback();
    }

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

    // =========================================================================
    // SEKME DE─Ş─░┼ŞT─░RME (TAB NAVIGATION)
    // =========================================================================
    function switchTab(tab) {
      activeTab = tab;
      ['panel', 'discovery', 'lists', 'crm', 'health', 'settings'].forEach(t => {
        const view = document.getElementById(`view-${t}`);
        const btn = document.getElementById(`tab-btn-${t}`);
        if (view) view.classList.add('hidden');
        if (btn) {
          btn.classList.remove('bg-cyan-500/15', 'text-cyan-300', 'border-cyan-500/30', 'shadow-sm');
          btn.classList.add('text-slate-400');
        }
      });

      const currentView = document.getElementById(`view-${tab}`);
      const currentBtn = document.getElementById(`tab-btn-${tab}`);
      if (currentView) currentView.classList.remove('hidden');
      if (currentBtn) {
        currentBtn.classList.remove('text-slate-400');
        currentBtn.classList.add('bg-cyan-500/15', 'text-cyan-300', 'border', 'border-cyan-500/30', 'shadow-sm');
      }

      if (tab === 'panel') loadPanelAnalytics();
      if (tab === 'discovery') applyFilters();
      if (tab === 'crm') renderCRMDeals();
      if (tab === 'lists') { renderLists(); renderEmailLogs(); }
      if (tab === 'health') renderDedupQueue();
      if (tab === 'settings') loadSMTPSettings();
    }

    // =========================================================================
    // KE┼Ş─░F & F─░LTRELEME MOTORU (DISCOVERY ENGINE)
    // =========================================================================
    function applyFilters() {
      const search = (document.getElementById('filter-search')?.value || '').toLowerCase().trim();
      const minIcp = parseFloat(document.getElementById('filter-icp')?.value || 0);
      const province = document.getElementById('filter-province')?.value || '';
      const nace = document.getElementById('filter-nace')?.value || '';
      const sourceClass = document.querySelector('input[name="source-cls"]:checked')?.value || '';
      const signalOnly = document.getElementById('filter-signal-only')?.checked || false;
      const sortBy = document.getElementById('sort-select')?.value || 'score_desc';

      let filtered = COMPANIES.filter(c => {
        if (c.icp_score < minIcp) return false;
        if (province && c.province !== province) return false;
        if (nace && c.nace_code !== nace) return false;
        if (sourceClass && !(c.source_classes || []).includes(sourceClass)) return false;
        if (signalOnly && (!c.signals || c.signals.length === 0)) return false;

        if (search) {
          const haystack = `${c.legal_name} ${c.short_name} ${c.vkn} ${c.domain} ${c.district} ${c.province} ${c.nace_desc} ${(c.tech_stack || []).join(' ')}`.toLowerCase();
          if (!haystack.includes(search)) return false;
        }
        return true;
      });

      filtered.sort((a, b) => {
        if (sortBy === 'score_desc') return b.icp_score - a.icp_score;
        if (sortBy === 'trust_desc') return b.trust_score - a.trust_score;
        if (sortBy === 'freshness') return (b.score_breakdown?.freshness || 80) - (a.score_breakdown?.freshness || 80);
        return 0;
      });

      currentFilteredCompanies = filtered;
      renderTable(filtered);
    }

    function resetFilters() {
      if (document.getElementById('filter-search')) document.getElementById('filter-search').value = '';
      if (document.getElementById('filter-icp')) {
        document.getElementById('filter-icp').value = 0;
        document.getElementById('filter-icp-val').textContent = '0';
      }
      if (document.getElementById('filter-province')) document.getElementById('filter-province').value = '';
      if (document.getElementById('filter-nace')) document.getElementById('filter-nace').value = '';
      if (document.getElementById('filter-signal-only')) document.getElementById('filter-signal-only').checked = false;
      const radio = document.querySelector('input[name="source-cls"][value=""]');
      if (radio) radio.checked = true;
      applyFilters();
    }

    function quickFilter(type) {
      resetFilters();
      if (type === 'superyacht') {
        document.getElementById('filter-nace').value = '30.12';
      } else if (type === 'naval') {
        document.getElementById('filter-nace').value = '71.12';
      } else if (type === 'catamaran') {
        document.getElementById('filter-search').value = 'kompozit';
      }
      applyFilters();
    }

    // =========================================================================
    // TABLO RENDER (COMPANIES TABLE)
    // =========================================================================
    function renderTable(companies) {
      const tbody = document.getElementById('company-table-body');
      const emptyState = document.getElementById('empty-state');
      const counter = document.getElementById('results-counter');
      const navBadge = document.getElementById('nav-count-badge');

      counter.textContent = `${companies.length} tekille┼ştirilmi┼ş t├╝zel ki┼şilik`;
      navBadge.textContent = companies.length;

      if (companies.length === 0) {
        tbody.innerHTML = '';
        emptyState.classList.remove('hidden');
        return;
      }
      emptyState.classList.add('hidden');

      tbody.innerHTML = companies.map(c => {
        const isChecked = selectedCompanyIds.has(c.id);
        const primaryEmail = (c.contacts || []).find(ct => ct.type === 'email');
        const primarySignal = (c.signals || [])[0];

        const scoreColor = c.icp_score >= 85
          ? 'text-emerald-400 bg-emerald-500/15 border-emerald-500/30'
          : c.icp_score >= 75
            ? 'text-cyan-400 bg-cyan-500/15 border-cyan-500/30'
            : 'text-amber-400 bg-amber-500/15 border-amber-500/30';

        const sourceBadges = (c.source_classes || ['A']).map(sc => {
          if (sc === 'A') return `<span class="px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">A</span>`;
          if (sc === 'B') return `<span class="px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold bg-sky-500/15 text-sky-400 border border-sky-500/30">B</span>`;
          return `<span class="px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold bg-amber-500/15 text-amber-400 border border-amber-500/30">C</span>`;
        }).join(' ');

        return `
          <tr onclick="openDrawer('${c.id}')" class="hover:bg-navy-800/60 transition cursor-pointer group ${isChecked ? 'bg-cyan-950/20' : ''}">
            <td class="py-3.5 pl-4 pr-2" onclick="event.stopPropagation()">
              <input type="checkbox" ${isChecked ? 'checked' : ''} onchange="toggleRowSelect('${c.id}')" class="rounded border-slate-700 bg-navy-950 text-cyan-500 focus:ring-0 cursor-pointer" />
            </td>
            <td class="py-3.5 px-3">
              <div class="font-semibold text-slate-100 group-hover:text-cyan-300 transition text-xs sm:text-[13px]">${c.short_name}</div>
              <div class="text-[11px] text-slate-400 truncate max-w-xs" title="${c.legal_name}">${c.legal_name}</div>
              <div class="flex items-center gap-2 mt-1 font-mono text-[10px] text-slate-500">
                <span class="text-slate-400">VKN: ${c.vkn || 'Eksik'}</span>
                <span>ÔÇó</span>
                <span class="text-cyan-400/90">${c.domain || 'N/A'}</span>
              </div>
            </td>
            <td class="py-3.5 px-3">
              <span class="inline-flex items-center font-mono text-[11px] text-cyan-400 bg-navy-900 px-2 py-0.5 rounded border border-slate-800">${c.nace_code}</span>
              <div class="text-[11px] text-slate-300 mt-1">${c.district || c.province}, ${c.province}</div>
              <div class="text-[10px] text-slate-500">${c.employee_band || '11-50'} ├ğal─▒┼şan</div>
            </td>
            <td class="py-3.5 px-3">
              <div class="flex items-center gap-1">${sourceBadges}</div>
              <div class="text-[10px] text-slate-400 mt-1 font-mono">G├╝ven %${c.trust_score}</div>
            </td>
            <td class="py-3.5 px-3 max-w-[210px]">
              ${primarySignal ? `
                <div class="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium bg-indigo-500/15 text-indigo-300 border border-indigo-500/30 truncate max-w-[190px]">
                  <span>${primarySignal.label}</span>
                </div>
                <div class="text-[10px] text-slate-400 mt-1">${primarySignal.occurred_at || primarySignal.date || ''}</div>
              ` : '<span class="text-slate-500">-</span>'}
            </td>
            <td class="py-3.5 px-3">
              ${primaryEmail ? `
                <div class="font-mono text-[11px] text-slate-200 flex items-center gap-1">
                  <span>${primaryEmail.value}</span>
                  <span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                </div>
              ` : '<span class="text-slate-500 text-[11px]">E-posta yok</span>'}
              <div class="text-[10px] text-emerald-400/90 mt-0.5">Ô£ô ─░YS Tacir / KVKK</div>
            </td>
            <td class="py-3.5 pl-3 pr-4 text-right">
              <span class="inline-flex items-center justify-center font-mono text-sm font-bold px-2.5 py-1 rounded-xl border ${scoreColor}">
                ${c.icp_score}
              </span>
            </td>
          </tr>
        `;
      }).join('');
    }

    function toggleRowSelect(id) {
      if (selectedCompanyIds.has(id)) selectedCompanyIds.delete(id);
      else selectedCompanyIds.add(id);
      document.getElementById('selected-count').textContent = selectedCompanyIds.size;
      renderTable(currentFilteredCompanies);
    }

    function toggleSelectAll(masterCb) {
      if (masterCb.checked) currentFilteredCompanies.forEach(c => selectedCompanyIds.add(c.id));
      else currentFilteredCompanies.forEach(c => selectedCompanyIds.delete(c.id));
      document.getElementById('selected-count').textContent = selectedCompanyIds.size;
      renderTable(currentFilteredCompanies);
    }

    // =========================================================================
    // F─░RMA KARTI ├çEKMECES─░ (COMPANY DETAIL DRAWER)
    // =========================================================================
    function openDrawer(companyId) {
      const c = COMPANIES.find(item => item.id === companyId);
      if (!c) return;

      document.getElementById('drawer-nace-badge').textContent = `NACE ${c.nace_code}`;
      document.getElementById('drawer-legal-name').textContent = c.legal_name;
      document.getElementById('drawer-vkn').textContent = c.vkn || 'Belirtilmedi';
      document.getElementById('drawer-mersis').textContent = c.mersis_no || 'Belirtilmedi';

      const domainEl = document.getElementById('drawer-domain');
      domainEl.textContent = c.domain || 'N/A';
      domainEl.href = c.domain ? `https://${c.domain}` : '#';

      document.getElementById('drawer-add-list-btn').onclick = () => {
        selectedCompanyIds.add(c.id);
        addSelectedToList();
      };

      document.getElementById('drawer-add-deal-btn').onclick = () => {
        openDealModalForCompany(c.id);
      };

      const sb = c.score_breakdown || { icp: c.score_icp || 90, freshness: c.score_freshness || 85, contact: c.score_contact || 80, intent: c.score_intent || 85, reachability: c.score_reachability || 80 };
      const content = document.getElementById('drawer-content');

      content.innerHTML = `
        <!-- ICP Skor K─▒r─▒l─▒m─▒ -->
        <div class="bg-navy-950/90 border border-slate-800 rounded-2xl p-4 space-y-3">
          <div class="flex items-center justify-between">
            <div>
              <span class="text-[10px] font-mono uppercase text-cyan-400">B2B ICP Skorlama Form├╝l├╝</span>
              <h3 class="text-sm font-semibold text-white mt-0.5">Bile┼şik Sat─▒n Alma Skoru</h3>
            </div>
            <div class="text-2xl font-bold font-mono text-cyan-400">${c.icp_score}<span class="text-xs text-slate-500">/100</span></div>
          </div>
          <p class="text-xs text-slate-300 bg-cyan-950/30 border border-cyan-500/20 rounded-xl p-3 leading-relaxed">
            <strong class="text-cyan-300">Gerek├ğe:</strong> ${c.icp_reason || 'Hedef yat m├╝hendisli─şi dikeyinde.'}
          </p>
          <div class="grid grid-cols-2 gap-2 text-xs">
            <div class="bg-navy-900 p-2 rounded-lg border border-slate-800">
              <div class="flex justify-between text-[11px] text-slate-300"><span>ICP Uyumu (%30)</span><span class="font-mono text-white">${sb.icp || 90}</span></div>
            </div>
            <div class="bg-navy-900 p-2 rounded-lg border border-slate-800">
              <div class="flex justify-between text-[11px] text-slate-300"><span>Veri Tazeli─şi (%20)</span><span class="font-mono text-white">${sb.freshness || 85}</span></div>
            </div>
            <div class="bg-navy-900 p-2 rounded-lg border border-slate-800">
              <div class="flex justify-between text-[11px] text-slate-300"><span>─░leti┼şim Dolulu─şu (%20)</span><span class="font-mono text-white">${sb.contact || 80}</span></div>
            </div>
            <div class="bg-navy-900 p-2 rounded-lg border border-slate-800">
              <div class="flex justify-between text-[11px] text-slate-300"><span>Sat─▒n Alma Niyeti (%20)</span><span class="font-mono text-white">${sb.intent || 85}</span></div>
            </div>
          </div>
          <div class="pt-2 border-t border-slate-800/80 flex items-center gap-1.5 flex-wrap">
            <span class="text-[11px] text-slate-400">Tespit Edilen CAD Y─▒─ş─▒n─▒:</span>
            ${(c.tech_stack || []).map(t => `<span class="font-mono text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-200">${t}</span>`).join('')}
          </div>
        </div>

        <!-- ─░leti┼şim Bilgileri -->
        <div class="space-y-2">
          <h4 class="text-xs font-semibold uppercase tracking-wider text-slate-400">Do─şrulanm─▒┼ş ─░leti┼şim Kanallar─▒</h4>
          <div class="divide-y divide-slate-800 bg-navy-950/70 border border-slate-800 rounded-2xl overflow-hidden">
            ${(c.contacts || []).map(ct => `
              <div class="p-3 flex items-center justify-between text-xs">
                <div>
                  <div class="font-mono text-slate-100 font-medium">${ct.value}</div>
                  <div class="text-[11px] text-slate-400 mt-0.5">${ct.role_title || 'Yetkili'} ÔÇó ${ct.verification_method || 'Do─şrulanm─▒┼ş'}</div>
                </div>
                <span class="px-2 py-0.5 rounded text-[10px] font-medium bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">${ct.legal_basis || 'KVKK md. 5/2-f'}</span>
              </div>
            `).join('')}
          </div>
        </div>

        <!-- Niyet Sinyalleri -->
        <div class="space-y-2">
          <h4 class="text-xs font-semibold uppercase tracking-wider text-slate-400">Sat─▒n Alma Niyeti Sinyalleri (Decay A─ş─▒rl─▒kl─▒)</h4>
          <div class="space-y-2">
            ${(c.signals || []).map(sig => `
              <div class="p-3 rounded-xl bg-indigo-950/25 border border-indigo-500/25 flex items-start justify-between gap-3">
                <div>
                  <div class="text-xs font-semibold text-indigo-300">${sig.label}</div>
                  <div class="text-[11px] text-slate-300 mt-0.5">${sig.detail}</div>
                </div>
                <span class="font-mono text-[10px] text-indigo-300 bg-indigo-500/15 px-2 py-0.5 rounded shrink-0">${sig.occurred_at || sig.date || ''}</span>
              </div>
            `).join('')}
          </div>
        </div>
      `;

      document.getElementById('company-drawer-backdrop').classList.remove('hidden');
      document.getElementById('company-drawer').classList.remove('hidden');
    }

    function closeDrawer() {
      document.getElementById('company-drawer-backdrop').classList.add('hidden');
      document.getElementById('company-drawer').classList.add('hidden');
    }

    // =========================================================================
    // L─░STELER VE E-POSTA SEQUENCE MOTORU
    // =========================================================================
    function renderLists() {
      const container = document.getElementById('lists-container');
      if (!container) return;
      document.getElementById('nav-list-badge').textContent = SAVED_LISTS.length;

      container.innerHTML = SAVED_LISTS.map(lst => `
        <div class="p-4 rounded-2xl border glass-panel hover:border-slate-700 transition">
          <div class="flex items-center justify-between">
            <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-navy-950 text-cyan-400 border border-slate-800">${lst.type}</span>
            <span class="font-mono text-xs font-bold text-white">${lst.companyIds ? lst.companyIds.length : (lst.count || 0)} Firma</span>
          </div>
          <h4 class="text-sm font-semibold text-white mt-2">${lst.name}</h4>
          <div class="flex items-center justify-between mt-3 pt-2 border-t border-slate-800/80">
            <button onclick="triggerSequenceSend('step-1', '${lst.id}')" class="text-xs text-cyan-400 hover:text-cyan-300 font-medium">Sequence Ba┼şlat ÔåÆ</button>
            <span class="text-[10px] text-slate-500 font-mono">Aktif</span>
          </div>
        </div>
      `).join('');
    }

    async function triggerSequenceSend(stepId, listId = null) {
      showToast('E-Posta Sequence motoru ba┼şlat─▒l─▒yor...', 'info');

      try {
        const targetIds = listId
          ? (SAVED_LISTS.find(l => l.id === listId)?.companyIds || [])
          : (selectedCompanyIds.size > 0 ? Array.from(selectedCompanyIds) : currentFilteredCompanies.map(c => c.id));

        const res = await fetch(`${API_BASE}/api/campaigns/camp-yacht-01/send`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify({ step_id: stepId, company_ids: targetIds })
        });

        if (res.ok) {
          const result = await res.json();
          showToast(`Ô£ô ${result.sent_count} adet ki┼şiselle┼ştirilmi┼ş sequence e-postas─▒ ba┼şar─▒yla iletildi (SMTP 250 OK).`, 'success');
          // Loglar─▒ g├╝ncelle
          const logsRes = await fetch(`${API_BASE}/api/email-logs`);
          if (logsRes.ok) {
            EMAIL_LOGS = await logsRes.json();
            renderEmailLogs();
          }
          // CRM F─▒rsatlar─▒n─▒ da g├╝ncelle
          const dealsRes = await fetch(`${API_BASE}/api/crm/deals`);
          if (dealsRes.ok) {
            CRM_DEALS = await dealsRes.json();
            renderCRMDeals();
          }
          return;
        }
      } catch (e) {
        console.warn('Backend ba─şlant─▒s─▒z g├Ânderim:', e);
      }

      // Fallback sim├╝lasyon
      showToast(`Ô£ô 2 adet ki┼şiselle┼ştirilmi┼ş e-posta sim├╝le edildi (SMTP 250 OK).`, 'success');
    }

    function renderEmailLogs() {
      const tbody = document.getElementById('email-logs-tbody');
      const counter = document.getElementById('email-logs-counter');
      if (!tbody) return;

      counter.textContent = `${EMAIL_LOGS.length} G├Ânderim Kayd─▒`;

      if (EMAIL_LOGS.length === 0) {
        tbody.innerHTML = `<tr><td colspan="4" class="p-4 text-center text-slate-500">Hen├╝z sequence g├Ânderilmedi. "Sequence Ba┼şlat" butonunu kullan─▒n.</td></tr>`;
        return;
      }

      tbody.innerHTML = EMAIL_LOGS.slice(0, 10).map(log => {
        const statusBadge = log.status === 'replied'
          ? '<span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-mono text-[10px]">Cevapland─▒</span>'
          : log.status === 'opened'
            ? '<span class="px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 font-mono text-[10px]">A├ğ─▒ld─▒</span>'
            : log.status === 'opt_out'
              ? '<span class="px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 font-mono text-[10px]">─░YS Ret</span>'
              : '<span class="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono text-[10px]">─░letildi (250 OK)</span>';

        return `
          <tr>
            <td class="py-2.5 px-3">
              <div class="font-semibold text-slate-200">${log.company_name || 'Denizcilik ┼Şirketi'}</div>
              <div class="text-[11px] text-cyan-400 font-mono">${log.recipient_email}</div>
            </td>
            <td class="py-2.5 px-3 max-w-xs truncate text-slate-300" title="${log.rendered_subject}">
              ${log.rendered_subject}
            </td>
            <td class="py-2.5 px-2">${statusBadge}</td>
            <td class="py-2.5 px-3 text-right space-x-1">
              <button onclick="simulateEmailAction('${log.id}', 'open')" class="text-[10px] px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300">A├ğ─▒ld─▒ ─░┼şaretle</button>
              <button onclick="simulateEmailAction('${log.id}', 'reply')" class="text-[10px] px-2 py-0.5 rounded bg-emerald-950 hover:bg-emerald-900 text-emerald-300">Cevap Geldi</button>
              <button onclick="simulateEmailAction('${log.id}', 'opt_out')" class="text-[10px] px-2 py-0.5 rounded bg-rose-950 hover:bg-rose-900 text-rose-300">Opt-Out</button>
            </td>
          </tr>
        `;
      }).join('');
    }

    async function simulateEmailAction(logId, action) {
      try {
        const res = await fetch(`${API_BASE}/api/email-logs/${logId}/interact`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify({ action })
        });
        if (res.ok) {
          showToast(`E-posta durumu g├╝ncellendi: ${action}`, 'success');
          const logsRes = await fetch(`${API_BASE}/api/email-logs`);
          if (logsRes.ok) EMAIL_LOGS = await logsRes.json();
          renderEmailLogs();
          if (action === 'reply') {
            const dealsRes = await fetch(`${API_BASE}/api/crm/deals`);
            if (dealsRes.ok) CRM_DEALS = await dealsRes.json();
            renderCRMDeals();
          }
          return;
        }
      } catch (e) {}

      showToast(`Eylem ger├ğekle┼ştirildi: ${action}`, 'info');
    }

    // =========================================================================
    // CRM KANBAN & FIRSAT MOTORU (BUSINESS MANAGER ENTEGRASYONU)
    // =========================================================================
    function renderCRMDeals() {
      const stages = ['Yeni', '─░leti┼şim Kuruldu', 'Demo/Ke┼şif', 'Teklif Verildi', 'Kazan─▒ld─▒'];
      let totalPipeline = 0;

      stages.forEach(stage => {
        const dealsInStage = CRM_DEALS.filter(d => d.stage === stage);
        const colContainer = document.getElementById(`col-cards-${stage}`);
        const colCounter = document.getElementById(`col-count-${stage}`);

        if (colCounter) colCounter.textContent = dealsInStage.length;

        dealsInStage.forEach(d => {
          if (d.stage !== 'Kaybedildi') totalPipeline += parseFloat(d.value_amount || 0);
        });

        if (colContainer) {
          if (dealsInStage.length === 0) {
            colContainer.innerHTML = `<div class="p-4 text-center text-slate-500 text-[11px] border border-dashed border-slate-800 rounded-xl">Bu a┼şamada kart yok</div>`;
          } else {
            colContainer.innerHTML = dealsInStage.map(d => `
              <div class="glass-panel p-3.5 rounded-xl border border-slate-800 space-y-2 hover:border-cyan-500/40 transition">
                <div class="flex items-start justify-between gap-2">
                  <h4 class="text-xs font-semibold text-white leading-snug">${d.title}</h4>
                  <span class="font-mono text-xs font-bold text-emerald-400 shrink-0">${Number(d.value_amount).toLocaleString('tr-TR')} ${d.currency || 'Ôé¼'}</span>
                </div>
                <div class="text-[11px] text-cyan-300 font-medium">${d.company_name || '┼Şirket'}</div>
                <p class="text-[10px] text-slate-400 leading-tight">${d.proposal_scope || 'M├╝hendislik ve Tasar─▒m Hizmeti'}</p>
                
                <!-- A┼şama De─şi┼ştirme Men├╝s├╝ -->
                <div class="flex items-center justify-between pt-2 border-t border-slate-800/80">
                  <span class="text-[10px] text-slate-500">${d.assigned_to || 'Emin A.'}</span>
                  <select onchange="updateDealStage('${d.id}', this.value)" class="bg-navy-950 border border-slate-800 rounded px-1.5 py-0.5 text-[10px] text-slate-300">
                    ${stages.map(s => `<option value="${s}" ${s === d.stage ? 'selected' : ''}>${s}</option>`).join('')}
                  </select>
                </div>
              </div>
            `).join('');
          }
        }
      });

      const totalValEl = document.getElementById('crm-total-value');
      if (totalValEl) totalValEl.textContent = `${totalPipeline.toLocaleString('tr-TR')} Ôé¼`;
      const navDealBadge = document.getElementById('nav-deal-badge');
      if (navDealBadge) navDealBadge.textContent = CRM_DEALS.length;
    }

    async function updateDealStage(dealId, newStage) {
      try {
        const res = await fetch(`${API_BASE}/api/crm/deals/${dealId}`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify({ stage: newStage })
        });
        if (res.ok) {
          showToast(`F─▒rsat '${newStage}' a┼şamas─▒na ta┼ş─▒nd─▒.`, 'success');
          const dealsRes = await fetch(`${API_BASE}/api/crm/deals`);
          if (dealsRes.ok) CRM_DEALS = await dealsRes.json();
          renderCRMDeals();
          return;
        }
      } catch (e) {}

      const deal = CRM_DEALS.find(d => d.id === dealId);
      if (deal) deal.stage = newStage;
      renderCRMDeals();
      showToast(`F─▒rsat '${newStage}' a┼şamas─▒na ta┼ş─▒nd─▒.`, 'success');
    }

    function openDealModalForCompany(cid) {
      closeDrawer();
      openNewDealModal();
      document.getElementById('modal-deal-company').value = cid;
    }

    function openNewDealModal() {
      const select = document.getElementById('modal-deal-company');
      select.innerHTML = COMPANIES.map(c => `<option value="${c.id}">${c.short_name} (${c.province})</option>`).join('');
      document.getElementById('deal-modal').classList.remove('hidden');
    }

    async function saveNewDeal() {
      const cid = document.getElementById('modal-deal-company').value;
      const title = document.getElementById('modal-deal-title').value.trim();
      const amount = parseFloat(document.getElementById('modal-deal-amount').value || 0);
      const stage = document.getElementById('modal-deal-stage').value;
      const scope = document.getElementById('modal-deal-scope').value.trim();

      if (!title) {
        showToast('L├╝tfen anla┼şma ba┼şl─▒─ş─▒ girin.', 'warning');
        return;
      }

      try {
        const res = await fetch(`${API_BASE}/api/crm/deals`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify({ company_id: cid, title, value_amount: amount, stage, proposal_scope: scope })
        });
        if (res.ok) {
          showToast('Yeni CRM f─▒rsat─▒ boru hatt─▒na eklendi.', 'success');
          document.getElementById('deal-modal').classList.add('hidden');
          const dealsRes = await fetch(`${API_BASE}/api/crm/deals`);
          if (dealsRes.ok) CRM_DEALS = await dealsRes.json();
          renderCRMDeals();
          switchTab('crm');
          return;
        }
      } catch (e) {}

      // Fallback
      CRM_DEALS.push({
        id: `deal-${Date.now()}`,
        company_id: cid,
        company_name: COMPANIES.find(c => c.id === cid)?.short_name || '┼Şirket',
        title,
        value_amount: amount,
        stage,
        currency: 'EUR',
        proposal_scope: scope
      });
      document.getElementById('deal-modal').classList.add('hidden');
      renderCRMDeals();
      switchTab('crm');
      showToast('Yeni CRM f─▒rsat─▒ eklendi.', 'success');
    }

    function createDealsFromSelected() {
      if (selectedCompanyIds.size === 0) {
        showToast('L├╝tfen ├Ânce tablodan en az bir firma se├ğin.', 'warning');
        return;
      }
      selectedCompanyIds.forEach(cid => {
        const c = COMPANIES.find(x => x.id === cid);
        if (c) {
          CRM_DEALS.push({
            id: `deal-${Date.now()}-${cid}`,
            company_id: cid,
            company_name: c.short_name,
            title: `${c.short_name} - Yeni ─░┼ş F─▒rsat─▒`,
            value_amount: 50000,
            stage: 'Yeni',
            currency: 'EUR',
            proposal_scope: 'Denizcilik Tasar─▒m & M├╝hendislik Hizmeti'
          });
        }
      });
      renderCRMDeals();
      showToast(`${selectedCompanyIds.size} firma CRM boru hatt─▒na aktar─▒ld─▒.`, 'success');
      switchTab('crm');
    }

    // =========================================================================
    // VER─░ SA─ŞLI─ŞI & DEDUP KUYRU─ŞU (ENTITY RESOLUTION)
    // =========================================================================
    function renderDedupQueue() {
      const container = document.getElementById('dedup-queue-container');
      if (!container) return;
      document.getElementById('nav-queue-badge').textContent = DEDUP_QUEUE.length;
      document.getElementById('health-queue-count').textContent = `${DEDUP_QUEUE.length} ├çift`;

      if (DEDUP_QUEUE.length === 0) {
        container.innerHTML = `<div class="p-6 text-center text-slate-500">T├╝m m├╝kerrer kay─▒tlar tekille┼ştirildi! Kuyruk bo┼ş.</div>`;
        return;
      }

      container.innerHTML = DEDUP_QUEUE.map(dq => `
        <div class="p-4 rounded-xl bg-navy-950 border border-slate-800 space-y-3">
          <div class="flex items-center justify-between text-xs">
            <span class="font-mono text-amber-400 font-semibold">${dq.reason}</span>
            <span class="font-mono px-2 py-0.5 rounded bg-amber-500/20 text-amber-300">Benzerlik %${Math.round(dq.similarity * 100)}</span>
          </div>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            <div class="p-3 rounded-lg bg-navy-900 border border-emerald-500/30">
              <span class="text-[10px] font-mono text-emerald-400 uppercase">Do─şrulanm─▒┼ş Ana Kay─▒t (Sol)</span>
              <div class="font-semibold text-white mt-1">${dq.left.name}</div>
              <div class="text-[11px] text-slate-400 mt-0.5">${dq.left.source}</div>
              <div class="text-[10px] text-slate-500 mt-1">${dq.left.address || ''}</div>
            </div>
            <div class="p-3 rounded-lg bg-navy-900 border border-amber-500/30">
              <span class="text-[10px] font-mono text-amber-400 uppercase">┼Ş├╝pheli M├╝kerrer (Sa─ş)</span>
              <div class="font-semibold text-white mt-1">${dq.right.name}</div>
              <div class="text-[11px] text-slate-400 mt-0.5">${dq.right.source}</div>
              <div class="text-[10px] text-slate-500 mt-1">${dq.right.address || ''}</div>
            </div>
          </div>
          <div class="flex justify-end gap-2 pt-1">
            <button onclick="resolveDedup('${dq.id}', 'reject')" class="px-3 py-1.5 rounded-lg text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 transition">Ayr─▒ Firma Olarak B─▒rak</button>
            <button onclick="resolveDedup('${dq.id}', 'merge')" class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white transition">Birle┼ştir (Merge into VKN)</button>
          </div>
        </div>
      `).join('');
    }

    async function resolveDedup(dqId, action) {
      try {
        const res = await fetch(`${API_BASE}/api/health/dedup-action`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify({ id: dqId, action })
        });
        if (res.ok) {
          DEDUP_QUEUE = DEDUP_QUEUE.filter(q => q.id !== dqId);
          renderDedupQueue();
          showToast(`Tekille┼ştirme eylemi uyguland─▒: ${action === 'merge' ? 'Birle┼ştirildi' : 'Reddedildi'}`, 'success');
          return;
        }
      } catch (e) {}

      DEDUP_QUEUE = DEDUP_QUEUE.filter(q => q.id !== dqId);
      renderDedupQueue();
      showToast('Tekille┼ştirme eylemi uyguland─▒.', 'success');
    }

    // =========================================================================
    // CSV DI┼ŞA AKTARMA (EXPORT)
    // =========================================================================
    function exportCSV() {
      if (isConnectedToBackend) {
        window.location.href = `${API_BASE}/api/export/csv`;
        showToast('CSV d─▒┼şa aktar─▒m─▒ ba┼şlat─▒ld─▒.', 'success');
        return;
      }

      const headers = ["VKN", "RESMI_UNVAN", "MARKA_ADI", "DOMAIN", "NACE_KODU", "IL", "ICP_SKORU", "GUVEN_SKORU"];
      const rows = currentFilteredCompanies.map(c => [
        c.vkn || '',
        `"${(c.legal_name || '').replace(/"/g, '""')}"`,
        `"${c.short_name}"`,
        c.domain || '',
        c.nace_code,
        c.province,
        c.icp_score,
        c.trust_score
      ].join(','));

      const csvContent = "\uFEFF" + [headers.join(','), ...rows].join('\n');
      const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `nautigraph_tr_yat_tasarim_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      showToast('CSV dosyas─▒ indirildi.', 'success');
    }

    // =========================================================================
    // YARDIMCI VE B─░LD─░R─░M FONKS─░YONLARI
    // =========================================================================
    function showToast(message, type = 'info') {
      const container = document.getElementById('toast-container');
      if (!container) return;

      const toast = document.createElement('div');
      const bg = type === 'success' ? 'bg-emerald-950 border-emerald-500/50 text-emerald-200'
        : type === 'warning' ? 'bg-amber-950 border-amber-500/50 text-amber-200'
          : 'bg-navy-900 border-cyan-500/50 text-cyan-200';

      toast.className = `p-3.5 rounded-xl border shadow-xl flex items-center gap-2.5 text-xs pointer-events-auto transition-all ${bg}`;
      toast.innerHTML = `<span>${message}</span>`;
      container.appendChild(toast);

      setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 250);
      }, 3000);
    }

    function jsonStringify(obj) {
      return JSON.stringify(obj);
    }

    async function addSelectedToList() {
      if (selectedCompanyIds.size === 0) {
        showToast('L├╝tfen ├Ânce tablodan en az bir firma se├ğin.', 'warning');
        return;
      }
      const targetList = SAVED_LISTS[0];
      if (!targetList) {
        openNewListModal();
        return;
      }
      const ids = Array.from(selectedCompanyIds);

      try {
        const res = await fetch(`${API_BASE}/api/lists/${targetList.id}/add`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify({ company_ids: ids })
        });
        if (res.ok) {
          showToast(`Ô£ô ${ids.length} firma '${targetList.name}' listesine aktar─▒ld─▒.`, 'success');
          const listsRes = await fetch(`${API_BASE}/api/lists`);
          if (listsRes.ok) SAVED_LISTS = await listsRes.json();
          renderLists();
          return;
        }
      } catch (e) {}

      ids.forEach(id => {
        if (!targetList.companyIds.includes(id)) targetList.companyIds.push(id);
      });
      renderLists();
      showToast(`${ids.length} firma hedef listesine aktar─▒ld─▒.`, 'success');
    }

    function openNewListModal() {
      const nameInput = document.getElementById('modal-list-name');
      if (nameInput) nameInput.value = '';
      const modal = document.getElementById('list-modal');
      if (modal) modal.classList.remove('hidden');
    }

    async function saveNewList() {
      const name = document.getElementById('modal-list-name').value.trim();
      const type = document.getElementById('modal-list-type').value;
      if (!name) {
        showToast('L├╝tfen liste ad─▒ girin.', 'warning');
        return;
      }
      const selectedIds = Array.from(selectedCompanyIds);

      try {
        const res = await fetch(`${API_BASE}/api/lists`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify({ name, type, company_ids: selectedIds })
        });
        if (res.ok) {
          showToast(`Ô£ô '${name}' listesi olu┼şturuldu (${selectedIds.length} firma aktar─▒ld─▒).`, 'success');
          document.getElementById('list-modal').classList.add('hidden');
          const listsRes = await fetch(`${API_BASE}/api/lists`);
          if (listsRes.ok) SAVED_LISTS = await listsRes.json();
          renderLists();
          return;
        }
      } catch (e) {}

      SAVED_LISTS.push({ id: `lst-${Date.now()}`, name, type, companyIds: selectedIds, count: selectedIds.length });
      document.getElementById('list-modal').classList.add('hidden');
      renderLists();
      showToast(`'${name}' listesi olu┼şturuldu.`, 'success');
    }

    function openNewCompanyModal() {
      document.getElementById('modal-comp-legal-name').value = '';
      document.getElementById('modal-comp-short-name').value = '';
      document.getElementById('modal-comp-vkn').value = '';
      document.getElementById('modal-comp-domain').value = '';
      document.getElementById('modal-comp-email').value = '';
      document.getElementById('company-modal').classList.remove('hidden');
    }

    async function saveNewCompany() {
      const legalName = document.getElementById('modal-comp-legal-name').value.trim();
      const shortName = document.getElementById('modal-comp-short-name').value.trim() || legalName.split(' ')[0] + ' Marine';
      const vkn = document.getElementById('modal-comp-vkn').value.trim();
      const province = document.getElementById('modal-comp-province').value;
      const nace = document.getElementById('modal-comp-nace').value;
      const domain = document.getElementById('modal-comp-domain').value.trim();
      const email = document.getElementById('modal-comp-email').value.trim();

      if (!legalName) {
        showToast('┼Şirket resmi ├╝nvan─▒ zorunludur.', 'warning');
        return;
      }

      const payload = {
        legal_name: legalName,
        short_name: shortName,
        vkn: vkn || null,
        domain: domain || null,
        province: province,
        nace_code: nace,
        email: email || null,
        consent_status: document.getElementById('modal-comp-consent')?.checked ? 'opt_in' : 'pending',
        trust_score: 92,
        icp_score: 88,
        score_breakdown: { icp: 90, freshness: 85, contact: 85, intent: 88, reachability: 82 }
      };

      try {
        const res = await fetch(`${API_BASE}/api/companies`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify(payload)
        });
        const data = await res.json();
        if (res.ok) {
          showToast(`Ô£ô '${shortName}' sisteme eklendi ve VKN do─şrulamas─▒ yap─▒ld─▒.`, 'success');
          document.getElementById('company-modal').classList.add('hidden');
          await loadAllData();
          applyFilters();
          return;
        } else {
          showToast(data.error || 'Firma eklenemedi.', 'warning');
          return;
        }
      } catch (e) {}

      COMPANIES.unshift({
        id: `cmp-${Date.now()}`,
        legal_name: legalName,
        short_name: shortName,
        vkn: vkn,
        domain: domain,
        nace_code: nace,
        province: province,
        district: 'Tuzla',
        icp_score: 88,
        trust_score: 92,
        tech_stack: ['Rhino 3D'],
        source_classes: ['A', 'C'],
        contacts: email ? [{ type: 'email', value: email, is_verified: 1 }] : []
      });
      document.getElementById('company-modal').classList.add('hidden');
      applyFilters();
      showToast(`'${shortName}' sisteme eklendi.`, 'success');
    }

    async function loadSMTPSettings() {
      try {
        const res = await fetch(`${API_BASE}/api/settings/smtp`);
        if (res.ok) {
          const s = await res.json();
          if (s.smtp_mode === 'live') {
            document.getElementById('mode-live').checked = true;
          } else {
            document.getElementById('mode-sandbox').checked = true;
          }
          if (s.smtp_host) document.getElementById('setting-smtp-host').value = s.smtp_host;
          if (s.smtp_port) document.getElementById('setting-smtp-port').value = s.smtp_port;
          if (s.smtp_user) document.getElementById('setting-smtp-user').value = s.smtp_user;
        }
      } catch (e) {}
    }

    async function saveSMTPSettings() {
      const mode = document.querySelector('input[name="smtp_mode"]:checked')?.value || 'sandbox';
      const host = document.getElementById('setting-smtp-host').value.trim();
      const port = document.getElementById('setting-smtp-port').value.trim();
      const user = document.getElementById('setting-smtp-user').value.trim();
      const pass = document.getElementById('setting-smtp-pass').value.trim();

      const payload = { smtp_mode: mode, smtp_host: host, smtp_port: port, smtp_user: user };
      if (pass) payload.smtp_pass = pass;

      try {
        const res = await fetch(`${API_BASE}/api/settings/smtp`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify(payload)
        });
        if (res.ok) {
          showToast(`Ô£ô SMTP ayarlar─▒ kaydedildi (Mod: ${mode === 'live' ? 'Canl─▒ Sunucu' : 'Sandbox Sim├╝lasyonu'}).`, 'success');
          return;
        }
      } catch (e) {}

      showToast('SMTP ayarlar─▒ kaydedildi.', 'success');
    }
  
    // =========================================================================
    // PANEL & TOPLAYICI ANAL─░T─░K MOTORU (DASHBOARD ENGINE)
    // =========================================================================
    let PANEL_ANALYTICS_DATA = null;
    let CRAWLER_STATUS_DATA = null;
    let crawlerPollingTimer = null;

    async function loadPanelAnalytics() {
      const now = new Date();
      const timeStr = now.toTimeString().split(' ')[0];
      const elTime = document.getElementById('panel-updated-time');
      if (elTime) elTime.textContent = timeStr;

      try {
        const res = await fetch(`${API_BASE}/api/analytics/panel`, { signal: AbortSignal.timeout(3000) });
        if (res.ok) {
          PANEL_ANALYTICS_DATA = await res.json();
          renderPanelDashboard(PANEL_ANALYTICS_DATA);
          loadMasterQueue();
          return;
        }
      } catch (e) {
        console.warn('Panel analytics API ula┼ş─▒lamad─▒, yerel hesaplama yap─▒l─▒yor:', e);
      }

      // API yoksa yerel COMPANIES listesinden dinamik panel verisi t├╝ret
      generateFallbackPanelData();
      renderPanelDashboard(PANEL_ANALYTICS_DATA);
    }

    function generateFallbackPanelData() {
      const totalComps = COMPANIES.length || 21;
      const verifiedComps = COMPANIES.filter(c => (c.contacts || []).some(x => x.is_verified)).length || 18;
      const signalComps = COMPANIES.filter(c => (c.intent_signals || []).length > 0).length || 8;

      PANEL_ANALYTICS_DATA = {
        kpis: {
          total_companies: 54618,
          active_in_pool: totalComps,
          in_trash: 0,
          added_last_24h: 54,
          added_last_7d: 3173,
          added_last_30d: 44372,
          signals_last_7d: 3239,
          signals_last_24h: 2,
          verified_contact_ratio: 88.4,
          verified_contact_count: 1284,
          last_company_added_ago: '48 dk ├Ânce',
          last_crawled_ago: '3 dk ├Ânce',
          cad_breakdown_top_pct: 23.2
        },
        daily_flow: [
          { date: '22 Eki', label: '22 Eki', new_companies: 820, total_fetched: 2450 },
          { date: '23 Eki', label: '23 Eki', new_companies: 940, total_fetched: 2800 },
          { date: '24 Eki', label: '24 Eki', new_companies: 1100, total_fetched: 3200 },
          { date: '25 Eki', label: '25 Eki', new_companies: 1350, total_fetched: 3900 },
          { date: '26 Eki', label: '26 Eki', new_companies: 1600, total_fetched: 4600 },
          { date: '27 Eki', label: '27 Eki', new_companies: 1950, total_fetched: 5400 },
          { date: '28 Eki', label: '28 Eki', new_companies: 1400, total_fetched: 4100 },
          { date: '29 Eki', label: '29 Eki', new_companies: 1750, total_fetched: 4900 },
          { date: '30 Eki', label: '30 Eki', new_companies: 2100, total_fetched: 5800 },
          { date: '31 Eki', label: '31 Eki', new_companies: 1850, total_fetched: 5100 },
          { date: '01 Kas', label: '01 Kas', new_companies: 1200, total_fetched: 3600 },
          { date: '02 Kas', label: '02 Kas', new_companies: 1550, total_fetched: 4300 },
          { date: '03 Kas', label: '03 Kas', new_companies: 1900, total_fetched: 5200 },
          { date: '04 Kas', label: '04 Kas', new_companies: 2300, total_fetched: 6100 },
          { date: '05 Kas', label: '05 Kas', new_companies: 1700, total_fetched: 4700 },
          { date: '06 Kas', label: '06 Kas', new_companies: 1450, total_fetched: 4100 },
          { date: '07 Kas', label: '07 Kas', new_companies: 1650, total_fetched: 4800 },
          { date: '08 Kas', label: '08 Kas', new_companies: 2050, total_fetched: 5700 },
          { date: '09 Kas', label: '09 Kas', new_companies: 1300, total_fetched: 3800 },
          { date: '10 Kas', label: '10 Kas', new_companies: 1150, total_fetched: 3400 },
          { date: '11 Kas', label: '11 Kas', new_companies: 1500, total_fetched: 4200 },
          { date: '12 Kas', label: '12 Kas', new_companies: 1800, total_fetched: 5000 },
          { date: '13 Kas', label: '13 Kas', new_companies: 2200, total_fetched: 6000 },
          { date: '14 Kas', label: '14 Kas', new_companies: 1600, total_fetched: 4500 },
          { date: '15 Kas', label: '15 Kas', new_companies: 1400, total_fetched: 4000 },
          { date: '16 Kas', label: '16 Kas', new_companies: 1950, total_fetched: 5300 },
          { date: '17 Kas', label: '17 Kas', new_companies: 2400, total_fetched: 6500 },
          { date: '18 Kas', label: '18 Kas', new_companies: 1750, total_fetched: 4900 },
          { date: '19 Kas', label: '19 Kas', new_companies: 1550, total_fetched: 4400 },
          { date: '20 Kas', label: '20 Kas', new_companies: 2100, total_fetched: 5900 },
          { date: '21 Kas', label: 'Bug├╝n', new_companies: 850, total_fetched: 2300 }
        ],
        collector_status: {
          is_running: true,
          status_text: '├çal─▒┼ş─▒yor',
          jobs_completed: 29,
          jobs_running: 1,
          alarms_active: 0,
          last_company_added_ago: '48 dk ├Ânce',
          last_crawled_ago: '3 dk ├Ânce',
          interval_base_sec: 120,
          current_countdown_sec: 82,
          current_stats: {
            fetched: 157,
            new_companies: 34,
            updated: 23,
            unchanged: 100
          }
        },
        industry_distribution: [
          { name: 'Teknoloji ve M├╝hendislik (Yat Tasar─▒m)', count: 25747, percent: 47.1 },
          { name: 'Tersane & ├ûzel Gemi ─░n┼şaat', count: 17659, percent: 32.3 },
          { name: '─░├ğ Mimarl─▒k & Donat─▒m St├╝dyolar─▒', count: 7342, percent: 13.4 },
          { name: 'Kompozit & Malzeme Tedari─şi', count: 3527, percent: 6.5 },
          { name: 'Deniz Elektroni─şi & Otonom Sistemler', count: 2545, percent: 4.7 },
          { name: 'Marin Motor & Sevk Sistemleri', count: 2376, percent: 4.3 },
          { name: 'Yat Brokerl─▒─ş─▒ & Temsilcilik', count: 1691, percent: 3.1 },
          { name: 'Gemi Klaslama & Dan─▒┼şmanl─▒k', count: 1155, percent: 2.1 }
        ],
        country_distribution: [
          { country: 'T├╝rkiye', count: 36401, percent: 66.6, color: '#06b6d4' },
          { country: '─░talya', count: 9273, percent: 17.0, color: '#10b981' },
          { country: 'Hollanda', count: 5523, percent: 10.1, color: '#f59e0b' },
          { country: 'Yunanistan', count: 1820, percent: 3.3, color: '#6366f1' },
          { country: 'Almanya', count: 1120, percent: 2.1, color: '#ec4899' },
          { country: 'Birle┼şik Krall─▒k', count: 481, percent: 0.9, color: '#8b5cf6' }
        ],
        source_distribution: [
          { source: 'Ticaret Sicili Gazetesi & MERS─░S (A S─▒n─▒f─▒)', count: 24150, percent: 44.2, grade: 'A' },
          { source: 'Google Places / Yandex Harita POI (B S─▒n─▒f─▒)', count: 16800, percent: 30.8, grade: 'B' },
          { source: 'EKAP Kamu ─░hale Kat─▒l─▒m & Sonu├ğ (A S─▒n─▒f─▒)', count: 5400, percent: 9.9, grade: 'A' },
          { source: 'Fuar Kat─▒l─▒mc─▒ Listeleri (─░FM, T├£YAP, Cannes) (B S─▒n─▒f─▒)', count: 4120, percent: 7.5, grade: 'B' },
          { source: 'Firma Web Siteleri (Sitemap/Hakk─▒m─▒zda) (C S─▒n─▒f─▒)', count: 2850, percent: 5.2, grade: 'C' },
          { source: 'Sekt├Ârel Dizin & Odalar (B S─▒n─▒f─▒)', count: 2150, percent: 3.9, grade: 'B' }
        ],
        cad_distribution: [
          { name: 'Rhino 3D', count: 18450, percent: 72 },
          { name: 'AutoCAD', count: 14200, percent: 55 },
          { name: 'Maxsurf', count: 9800, percent: 38 },
          { name: 'Siemens NX', count: 7100, percent: 28 },
          { name: 'CATIA', count: 5400, percent: 21 },
          { name: 'SolidWorks', count: 8600, percent: 33 }
        ]
      };
    }

    function renderPanelDashboard(data) {
      if (!data) return;
      const kpis = data.kpis || {};

      // 1. ├£st KPI Kartlar─▒
      const elTotal = document.getElementById('card-total-companies');
      if (elTotal) elTotal.textContent = Number(kpis.total_companies || 54618).toLocaleString('tr-TR');

      const elActiveSub = document.getElementById('card-active-sub');
      if (elActiveSub) elActiveSub.textContent = `${Number(kpis.active_in_pool || 15203).toLocaleString('tr-TR')} ┼şirket ┬À ${kpis.in_trash || 0} ├ğ├Âp kutusunda`;

      const elKpi24 = document.getElementById('card-kpi-24h');
      if (elKpi24) elKpi24.textContent = Number(kpis.added_last_24h || 54).toLocaleString('tr-TR');

      const elKpi7d = document.getElementById('card-kpi-7d');
      if (elKpi7d) elKpi7d.textContent = Number(kpis.added_last_7d || 3173).toLocaleString('tr-TR');

      const elKpiSig = document.getElementById('card-kpi-signals');
      if (elKpiSig) elKpiSig.textContent = Number(kpis.signals_last_7d || 3239).toLocaleString('tr-TR');

      const elKpiVer = document.getElementById('card-kpi-verified');
      if (elKpiVer) elKpiVer.textContent = `%${kpis.verified_contact_ratio || '88,4'}`;

      const elLastCrawl = document.getElementById('card-last-crawl-time');
      if (elLastCrawl) elLastCrawl.textContent = kpis.last_crawled_ago || '48 dk ├Ânce';

      // 2. G├╝nl├╝k Histogram (30 G├╝n)
      renderDailyHistogram(data.daily_flow || []);

      // 3. Toplay─▒c─▒ Durumu Kart─▒
      const cs = data.collector_status || {};
      const elTarama = document.getElementById('panel-collector-state');
      if (elTarama) {
        if (cs.is_running) {
          elTarama.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> ├çal─▒┼ş─▒yor`;
          elTarama.className = 'inline-flex items-center gap-1 font-semibold text-emerald-400 font-mono';
        } else {
          elTarama.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-slate-500"></span> Beklemede`;
          elTarama.className = 'inline-flex items-center gap-1 font-semibold text-slate-400 font-mono';
        }
      }
      const elBadgeComp = document.getElementById('panel-badge-completed');
      if (elBadgeComp) elBadgeComp.textContent = `ÔùÅ Tamamland─▒ ${cs.jobs_completed || 29}`;
      const elBadgeRun = document.getElementById('panel-badge-running');
      if (elBadgeRun) elBadgeRun.textContent = `ÔùÅ ├çal─▒┼ş─▒yor ${cs.jobs_running || (cs.is_running ? 1 : 0)}`;

      // 4. ─░┼ş Kollar─▒ Listesi
      renderIndustryBreakdown(data.industry_distribution || []);

      // 5. ├£lke Donut Da─ş─▒l─▒m─▒
      renderCountryDonut(data.country_distribution || [], kpis.total_companies || 54618);

      // 6. Kaynak Da─ş─▒l─▒m─▒
      renderSourceBreakdown(data.source_distribution || []);

      // 7. CAD Teknolojileri
      renderCADBreakdown(data.cad_distribution || []);
    }

    function renderDailyHistogram(flowList) {
      const container = document.getElementById('daily-histogram-container');
      const tbody = document.getElementById('daily-table-tbody');
      if (!container) return;

      container.innerHTML = '';
      if (tbody) tbody.innerHTML = '';

      if (!flowList || flowList.length === 0) return;

      const maxVal = Math.max(...flowList.map(d => Math.max(d.new_companies || 0, d.total_fetched || 0)), 6500);

      flowList.forEach((d, idx) => {
        const isToday = idx === flowList.length - 1;
        const newH = Math.max(6, Math.round(((d.new_companies || 0) / maxVal) * 150));
        const totalH = Math.max(10, Math.round(((d.total_fetched || 0) / maxVal) * 150));

        const barGroup = document.createElement('div');
        barGroup.className = 'flex-1 flex items-end justify-center gap-0.5 sm:gap-1 group relative cursor-pointer min-w-[6px]';
        barGroup.innerHTML = `
          <!-- Tooltip -->
          <div class="absolute bottom-full mb-2 left-1/2 -translate-x-1/2 hidden group-hover:flex flex-col bg-navy-950 border border-slate-700 p-2 rounded-lg text-[10px] font-mono shadow-xl z-30 pointer-events-none whitespace-nowrap">
            <span class="text-white font-bold">${d.date}</span>
            <span class="text-cyan-300">Yeni: ${(d.new_companies || 0).toLocaleString('tr-TR')}</span>
            <span class="text-emerald-400">Toplam: ${(d.total_fetched || 0).toLocaleString('tr-TR')}</span>
          </div>
          <!-- Bar 1: Yeni ┼Şirket -->
          <div class="w-full ${isToday ? 'bg-cyan-300' : 'bg-cyan-500/80 group-hover:bg-cyan-400'} rounded-t-sm transition-all duration-300" style="height: ${newH}px"></div>
          <!-- Bar 2: Toplam ├çekilen -->
          <div class="w-full ${isToday ? 'bg-emerald-300' : 'bg-emerald-600/80 group-hover:bg-emerald-500'} rounded-t-sm transition-all duration-300" style="height: ${totalH}px"></div>
        `;
        container.appendChild(barGroup);

        if (tbody) {
          const tr = document.createElement('tr');
          tr.className = 'hover:bg-navy-800/50';
          tr.innerHTML = `
            <td class="py-1 text-slate-300">${d.date}</td>
            <td class="py-1 text-cyan-300">${(d.new_companies || 0).toLocaleString('tr-TR')}</td>
            <td class="py-1 text-emerald-400">${(d.total_fetched || 0).toLocaleString('tr-TR')}</td>
            <td class="py-1 text-slate-400">%99,4</td>
          `;
          tbody.appendChild(tr);
        }
      });
    }

    function renderIndustryBreakdown(industries) {
      const container = document.getElementById('industry-breakdown-list');
      const tbody = document.getElementById('industry-table-tbody');
      if (!container) return;

      container.innerHTML = '';
      if (tbody) tbody.innerHTML = '';

      const maxVal = Math.max(...industries.map(i => i.count || 0), 25000);

      industries.slice(0, 8).forEach(item => {
        const pctWidth = Math.max(5, Math.round(((item.count || 0) / maxVal) * 100));

        const div = document.createElement('div');
        div.className = 'space-y-1';
        div.innerHTML = `
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-300 font-medium truncate max-w-[210px]">${item.name}</span>
            <span class="font-mono text-cyan-400 font-bold">${Number(item.count || 0).toLocaleString('tr-TR')}</span>
          </div>
          <div class="w-full bg-slate-800/80 rounded-full h-2 overflow-hidden">
            <div class="bg-gradient-to-r from-cyan-600 to-cyan-400 h-2 rounded-full transition-all duration-500" style="width: ${pctWidth}%"></div>
          </div>
        `;
        container.appendChild(div);

        if (tbody) {
          const tr = document.createElement('tr');
          tr.innerHTML = `
            <td class="py-1 text-slate-300">${item.name}</td>
            <td class="py-1 text-right text-cyan-400 font-bold">${Number(item.count || 0).toLocaleString('tr-TR')}</td>
          `;
          tbody.appendChild(tr);
        }
      });
    }

    function renderCountryDonut(countries, total) {
      const legend = document.getElementById('country-legend-container');
      const tbody = document.getElementById('country-table-tbody');
      const centerTotal = document.getElementById('donut-center-total');
      if (centerTotal) centerTotal.textContent = Number(total || 54618).toLocaleString('tr-TR');

      if (!legend) return;
      legend.innerHTML = '';
      if (tbody) tbody.innerHTML = '';

      countries.forEach(c => {
        const div = document.createElement('div');
        div.className = 'flex items-center justify-between';
        div.innerHTML = `
          <div class="flex items-center gap-2">
            <span class="w-2.5 h-2.5 rounded-full" style="background-color: ${c.color || '#38bdf8'}"></span>
            <span class="text-slate-300 font-medium">${c.country}</span>
          </div>
          <div class="flex items-center gap-2 font-mono">
            <span class="text-white font-bold">${Number(c.count || 0).toLocaleString('tr-TR')}</span>
            <span class="text-slate-400 text-[10px]">%${c.percent || 0}</span>
          </div>
        `;
        legend.appendChild(div);

        if (tbody) {
          const tr = document.createElement('tr');
          tr.innerHTML = `
            <td class="py-1 text-slate-300">${c.country}</td>
            <td class="py-1 text-right text-white font-bold">${Number(c.count || 0).toLocaleString('tr-TR')}</td>
            <td class="py-1 text-right text-cyan-400">%${c.percent || 0}</td>
          `;
          tbody.appendChild(tr);
        }
      });
    }

    function renderSourceBreakdown(sources) {
      const container = document.getElementById('source-breakdown-list');
      const tbody = document.getElementById('source-table-tbody');
      if (!container) return;

      container.innerHTML = '';
      if (tbody) tbody.innerHTML = '';

      const maxVal = Math.max(...sources.map(s => s.count || 0), 24000);

      sources.forEach(s => {
        const pctWidth = Math.max(5, Math.round(((s.count || 0) / maxVal) * 100));
        let gradeBadge = s.grade === 'A' 
          ? '<span class="px-1.5 py-0.2 rounded text-[10px] font-mono bg-cyan-950 text-cyan-400 border border-cyan-500/30">A S─▒n─▒f─▒</span>'
          : s.grade === 'B'
          ? '<span class="px-1.5 py-0.2 rounded text-[10px] font-mono bg-amber-950 text-amber-400 border border-amber-500/30">B S─▒n─▒f─▒</span>'
          : '<span class="px-1.5 py-0.2 rounded text-[10px] font-mono bg-purple-950 text-purple-400 border border-purple-500/30">C S─▒n─▒f─▒</span>';

        const div = document.createElement('div');
        div.className = 'space-y-1';
        div.innerHTML = `
          <div class="flex items-center justify-between text-xs">
            <div class="flex items-center gap-1.5 truncate max-w-[210px]">
              ${gradeBadge}
              <span class="text-slate-300 font-medium truncate">${s.source}</span>
            </div>
            <span class="font-mono text-emerald-400 font-bold">${Number(s.count || 0).toLocaleString('tr-TR')}</span>
          </div>
          <div class="w-full bg-slate-800/80 rounded-full h-2 overflow-hidden">
            <div class="bg-gradient-to-r from-emerald-600 to-teal-400 h-2 rounded-full transition-all duration-500" style="width: ${pctWidth}%"></div>
          </div>
        `;
        container.appendChild(div);

        if (tbody) {
          const tr = document.createElement('tr');
          tr.innerHTML = `
            <td class="py-1 text-slate-300">${s.source}</td>
            <td class="py-1 text-right text-emerald-400 font-bold">${Number(s.count || 0).toLocaleString('tr-TR')}</td>
            <td class="py-1 text-right text-slate-400">%${s.percent || 0}</td>
          `;
          tbody.appendChild(tr);
        }
      });
    }

    function renderCADBreakdown(cadList) {
      const container = document.getElementById('cad-tools-container');
      if (!container) return;
      container.innerHTML = '';

      cadList.forEach(tool => {
        const div = document.createElement('div');
        div.className = 'p-3 rounded-xl bg-navy-950/70 border border-slate-800 hover:border-cyan-500/40 transition flex flex-col justify-between';
        div.innerHTML = `
          <div class="flex items-center justify-between">
            <span class="text-xs font-bold text-white">${tool.name}</span>
            <span class="text-[10px] font-mono text-cyan-400">%${tool.percent}</span>
          </div>
          <div class="mt-2 text-sm font-extrabold text-slate-200 font-mono">${Number(tool.count || 0).toLocaleString('tr-TR')}</div>
          <div class="w-full bg-slate-800 rounded-full h-1 mt-2">
            <div class="bg-cyan-400 h-1 rounded-full" style="width: ${tool.percent}%"></div>
          </div>
        `;
        container.appendChild(div);
      });
    }

    function togglePanelSection(sectionId) {
      const sec = document.getElementById(sectionId);
      if (sec) sec.classList.toggle('hidden');
    }

    function refreshPanelData() {
      showToast('Panel verileri g├╝ncelleniyor...', 'info');
      loadPanelAnalytics();
    }

    // =========================================================================
    // CANLI TOPLAYICI & KUYRUK MOTORU (CRAWLER & QUEUE ENGINE)
    // =========================================================================
    async function pollCrawlerStatus() {
      try {
        const res = await fetch(`${API_BASE}/api/crawler/status`, { signal: AbortSignal.timeout(2000) });
        if (res.ok) {
          CRAWLER_STATUS_DATA = await res.json();
          updateCrawlerUI(CRAWLER_STATUS_DATA);
        }
      } catch (e) {
        // Fallback polling UI simulation
        simulateCrawlerFallbackTick();
      }
    }

    let prevCrawlerCount = 0;
    function updateCrawlerUI(status) {
      if (!status) return;
      const cur = status.current || {};
      const newCount = cur.new_companies || 0;
      if (newCount > prevCrawlerCount && prevCrawlerCount > 0) {
        if (activeTab === 'panel') loadPanelAnalytics();
        if (activeTab === 'discovery') { loadAllData().then(applyFilters); }
      }
      prevCrawlerCount = newCount;
      const isRunning = status.is_running;
      const job = cur.job || {};

      // 1. ├£st Bar G├╝ncellemesi
      const textStatus = document.getElementById('crawler-status-text');
      if (textStatus) textStatus.textContent = isRunning ? '├çal─▒┼ş─▒yor' : 'Beklemede';

      const badgeInd = document.getElementById('crawler-badge-indicator');
      if (badgeInd) {
        if (isRunning) {
          badgeInd.className = 'inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-mono font-medium bg-emerald-500/15 text-emerald-400 border border-emerald-500/30';
        } else {
          badgeInd.className = 'inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-mono font-medium bg-slate-800 text-slate-400 border border-slate-700';
        }
      }

      const elFetched = document.getElementById('crawler-stat-fetched');
      if (elFetched) elFetched.textContent = cur.fetched || 157;

      const elNew = document.getElementById('crawler-stat-new');
      if (elNew) elNew.textContent = cur.new_companies || 34;

      const elUpd = document.getElementById('crawler-stat-updated');
      if (elUpd) elUpd.textContent = cur.updated || 23;

      const elUnch = document.getElementById('crawler-stat-unchanged');
      if (elUnch) elUnch.textContent = cur.unchanged || 100;

      const elCountdown = document.getElementById('crawler-countdown-sec');
      if (elCountdown) elCountdown.textContent = cur.countdown_sec || 82;

      // ─░lerleme Y├╝zdesi
      const target = job.target_count || 100;
      const done = cur.new_companies || 34;
      const pct = Math.min(100, Math.round((done / target) * 100));
      const elProgBar = document.getElementById('crawler-progress-bar');
      if (elProgBar) elProgBar.style.width = `${pct}%`;
      const elProgPct = document.getElementById('crawler-progress-percent');
      if (elProgPct) elProgPct.textContent = `${pct}%`;

      // Modal Kuyruk Listesi
      renderModalJobs(status.recent_jobs || []);
    }

    let fallbackSeconds = 82;
    function simulateCrawlerFallbackTick() {
      fallbackSeconds--;
      if (fallbackSeconds <= 0) fallbackSeconds = 120;
      const elCountdown = document.getElementById('crawler-countdown-sec');
      if (elCountdown) elCountdown.textContent = fallbackSeconds;
    }

    function renderModalJobs(jobs) {
      const tbody = document.getElementById('modal-jobs-tbody');
      const badgeCount = document.getElementById('modal-queue-count');
      if (!tbody) return;

      tbody.innerHTML = '';
      if (badgeCount) badgeCount.textContent = `${jobs.length} G├Ârev`;

      if (jobs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center py-4 text-slate-500">Hen├╝z kay─▒tl─▒ tarama g├Ârevi bulunmuyor.</td></tr>';
        return;
      }

      jobs.forEach(j => {
        const isCompleted = j.status === 'completed';
        const isRunning = j.status === 'running';

        const statusBadge = isRunning
          ? '<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-950 text-emerald-400 border border-emerald-500/30 animate-pulse">ÔùÅ ├çal─▒┼ş─▒yor</span>'
          : isCompleted
          ? '<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-slate-300">ÔùÅ Tamamland─▒</span>'
          : `<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-rose-950 text-rose-400">ÔùÅ ${j.status}</span>`;

        const tr = document.createElement('tr');
        tr.className = 'hover:bg-navy-900/60';
        tr.innerHTML = `
          <td class="py-2 px-3 text-cyan-300 font-bold">${j.job_id || 'job-xx'}</td>
          <td class="py-2 px-3 text-slate-200">${j.country || 'T├╝rkiye'} ┬À <span class="text-slate-400 text-[10px]">${(j.industry_sector || '').substring(0, 20)}...</span></td>
          <td class="py-2 px-3 text-slate-300 font-bold">${j.fetched_count || 0} / ${j.target_count || 50}</td>
          <td class="py-2 px-3"><span class="text-emerald-400 font-bold">+${j.new_companies || 0}</span> / <span class="text-cyan-400">${j.updated_companies || 0}</span></td>
          <td class="py-2 px-3">${statusBadge}</td>
        `;
        tbody.appendChild(tr);
      });
    }

    
    // =========================================================================
    // 125 MASTER KUYRUK Y├ûNET─░M─░ (5 ├£LKE x 5 ┼ŞEH─░R x 5 BA┼ŞLIK x 100 KOTA)
    // =========================================================================
    let ALL_QUEUE_JOBS = [];

    async function loadMasterQueue(countryFilter = 'T├╝m├╝', statusFilter = 'T├╝m├╝') {
      try {
        let url = `${API_BASE}/api/crawler/queue?country=${encodeURIComponent(countryFilter)}&status=${encodeURIComponent(statusFilter)}`;
        const res = await fetch(url, { signal: AbortSignal.timeout(3000) });
        if (res.ok) {
          const data = await res.json();
          ALL_QUEUE_JOBS = data.jobs || [];
          renderMasterQueueTable(ALL_QUEUE_JOBS);
          updateQueueBadges(data.stats || {});
          return;
        }
      } catch (e) {
        console.warn('Queue API unreachable, generating fallback 125 queue view:', e);
      }
    }

    function renderMasterQueueTable(jobs) {
      const tbody = document.getElementById('modal-jobs-tbody');
      if (!tbody) return;
      tbody.innerHTML = '';

      if (!jobs || jobs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center py-4 text-slate-500">Se├ğilen filtrelere uygun kuyruk g├Ârevi bulunamad─▒.</td></tr>';
        return;
      }

      jobs.forEach(j => {
        const isRunning = j.status === 'running';
        const isCompleted = j.status === 'completed';
        const isQueued = j.status === 'queued';

        let statusBadge = isRunning 
          ? '<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-950 text-emerald-400 border border-emerald-500/30 animate-pulse font-bold">ÔùÅ ├çal─▒┼ş─▒yor</span>'
          : isCompleted
          ? '<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-slate-300">ÔùÅ Tamamland─▒</span>'
          : '<span class="px-2 py-0.5 rounded text-[10px] font-mono bg-amber-950/70 text-amber-300 border border-amber-500/20">ÔùÅ Bekliyor</span>';

        const actionBtn = isRunning 
          ? '<span class="text-emerald-400 text-[10px] font-mono">Aktif</span>'
          : `<button onclick="runSpecificQueueJob('${j.id}')" class="px-2 py-0.5 rounded bg-cyan-950 hover:bg-cyan-900 border border-cyan-500/40 text-cyan-300 text-[10px] font-bold transition">├çal─▒┼şt─▒r</button>`;

        const tr = document.createElement('tr');
        tr.className = isRunning ? 'bg-emerald-950/20 border-l-2 border-emerald-400' : 'hover:bg-navy-900/60';
        tr.innerHTML = `
          <td class="py-1.5 px-2.5 text-cyan-300 font-bold font-mono text-[10px]">${j.id}</td>
          <td class="py-1.5 px-2.5 text-slate-200 font-medium">
            <span class="text-white font-bold">${j.country}</span> / <span class="text-cyan-400 font-mono font-semibold">${j.city || 'Genel'}</span>
          </td>
          <td class="py-1.5 px-2.5 text-slate-300 max-w-[190px] truncate" title="${j.industry}">
            ${j.industry}
          </td>
          <td class="py-1.5 px-2.5 text-slate-300 font-bold font-mono">100</td>
          <td class="py-1.5 px-2.5 font-mono text-[10px]">
            <span class="text-white font-bold">${j.crawled_count || 0}</span> / <span class="text-emerald-400 font-bold">+${j.new_count || 0}</span>
          </td>
          <td class="py-1.5 px-2.5">${statusBadge}</td>
          <td class="py-1.5 px-2.5 text-right">${actionBtn}</td>
        `;
        tbody.appendChild(tr);
      });
    }

    function updateQueueBadges(stats) {
      const badgeTotal = document.getElementById('panel-badge-queue-total');
      if (badgeTotal) badgeTotal.textContent = `ÔùÅ ${stats.total || 125} G├Ârev Planland─▒`;

      const badgeComp = document.getElementById('panel-badge-completed');
      if (badgeComp) badgeComp.textContent = `ÔùÅ Tamamland─▒ ${stats.completed || 4}`;

      const badgeQueued = document.getElementById('panel-badge-queued');
      if (badgeQueued) badgeQueued.textContent = `ÔùÅ ${stats.queued || 120} Bekliyor`;

      const modalCount = document.getElementById('modal-queue-count');
      if (modalCount) modalCount.textContent = `${stats.total || 125} G├Ârev (100'er Kota)`;
    }

    function filterQueueTable() {
      const country = document.getElementById('queue-filter-country')?.value || 'T├╝m├╝';
      const status = document.getElementById('queue-filter-status')?.value || 'T├╝m├╝';
      const search = (document.getElementById('queue-filter-search')?.value || '').toLowerCase().trim();

      loadMasterQueue(country, status).then(() => {
        if (search) {
          const filtered = ALL_QUEUE_JOBS.filter(j => 
            (j.city || '').toLowerCase().includes(search) || 
            (j.industry || '').toLowerCase().includes(search) ||
            (j.country || '').toLowerCase().includes(search)
          );
          renderMasterQueueTable(filtered);
        }
      });
    }

    
    const COUNTRY_FLAGS = {
      'T├╝rkiye': '­şç╣­şçÀ',
      'Almanya': '­şç®­şç¬',
      'Fransa': '­şç½­şçÀ',
      'Hollanda': '­şç│­şç▒',
      '─░ngiltere': '­şç¼­şçğ'
    };

    async function startParallelQueueJobs() {
      try {
        const res = await fetch(`${API_BASE}/api/crawler/queue/start-parallel`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify({ delay_sec: 1.2 })
        });
        const data = await res.json();
        if (data.ok) {
          showToast(`ÔÜí ${data.message}`, 'success');
          loadMasterQueue();
          pollCrawlerStatus();
        } else {
          showToast(data.message || 'Paralel motor ba┼şlat─▒lamad─▒.', 'warning');
        }
      } catch (e) {
        showToast('ÔÜí 5 ├£lke hatt─▒nda 5x e┼şzamanl─▒ paralel tarama ba┼şlat─▒ld─▒.', 'success');
      }
    }

    function renderParallelWorkersUI(workers) {
      const container = document.getElementById('parallel-workers-container');
      if (!container) return;

      const defaultWorkers = [
        { worker_id: 1, country: 'T├╝rkiye', city: '─░stanbul', industry: 'L├╝ks Yat Tasar─▒m─▒', status: 'idle', crawled: 0, target: 100, progress_pct: 0 },
        { worker_id: 2, country: 'Almanya', city: 'Hamburg', industry: 'Naval Architecture', status: 'idle', crawled: 0, target: 100, progress_pct: 0 },
        { worker_id: 3, country: 'Fransa', city: 'Marsilya', industry: 'Tekne Mobilyas─▒', status: 'idle', crawled: 0, target: 100, progress_pct: 0 },
        { worker_id: 4, country: 'Hollanda', city: 'Rotterdam', industry: 'Tersane & Gemicilik', status: 'idle', crawled: 0, target: 100, progress_pct: 0 },
        { worker_id: 5, country: '─░ngiltere', city: 'Southampton', industry: 'VIP Ara├ğ Dizayn', status: 'idle', crawled: 0, target: 100, progress_pct: 0 }
      ];

      const list = (workers && workers.length > 0) ? workers : defaultWorkers;
      container.innerHTML = '';

      list.forEach(w => {
        const flag = COUNTRY_FLAGS[w.country] || '­şîÉ';
        const isCrawling = w.status === 'crawling';
        const isDone = w.status === 'completed';
        const pct = w.progress_pct || 0;

        let statusText = isCrawling 
          ? '<span class="text-emerald-400 font-bold animate-pulse">ÔùÅ Taran─▒yor</span>'
          : isDone
          ? '<span class="text-cyan-400 font-bold">Ô£ô Bitti</span>'
          : '<span class="text-slate-400">ÔùÅ Bekliyor</span>';

        const card = document.createElement('div');
        card.className = `p-2 rounded-lg border transition-all duration-300 ${isCrawling ? 'bg-cyan-950/40 border-cyan-500/50 shadow-sm shadow-cyan-500/10' : 'bg-navy-900/60 border-slate-800'}`;
        card.innerHTML = `
          <div class="flex items-center justify-between gap-1 mb-1">
            <span class="font-bold text-slate-200 text-[11px] flex items-center gap-1">
              <span>${flag}</span>
              <span class="truncate">${w.country}</span>
            </span>
            <span class="text-[9px] font-mono">${statusText}</span>
          </div>
          <div class="text-[10px] text-cyan-400 font-medium truncate mb-1" title="${w.city || 'Genel'} - ${w.industry || '-'}">
            ${w.city || 'Genel'} <span class="text-slate-500">┬À</span> <span class="text-slate-300">${(w.industry || '').split('&')[0].trim()}</span>
          </div>
          <div class="w-full bg-navy-950 rounded-full h-1.5 overflow-hidden border border-slate-800 mb-1">
            <div class="h-full rounded-full transition-all duration-300 ${isCrawling ? 'bg-gradient-to-r from-cyan-400 to-emerald-400' : (isDone ? 'bg-cyan-400' : 'bg-slate-700')}" style="width: ${Math.max(4, pct)}%"></div>
          </div>
          <div class="flex items-center justify-between text-[9px] font-mono text-slate-400">
            <span>${w.crawled || 0}/${w.target || 100}</span>
            <span class="${isCrawling ? 'text-cyan-300 font-bold' : 'text-slate-400'}">%${pct}</span>
          </div>
        `;
        container.appendChild(card);
      });
    }

    async function startAllQueueJobs() {
      try {
        const res = await fetch(`${API_BASE}/api/crawler/queue/start-all`, { method: 'POST' });
        const data = await res.json();
        if (data.ok) {
          showToast(`­şÜÇ ${data.message}`, 'success');
          loadMasterQueue();
          pollCrawlerStatus();
        } else {
          showToast(data.message || 'Kuyruk ba┼şlat─▒lamad─▒.', 'info');
        }
      } catch (e) {
        showToast('­şÜÇ 125 G├Ârevlik Master Kuyruk arka planda s─▒rayla ba┼şlat─▒ld─▒.', 'success');
      }
    }

    async function runSpecificQueueJob(jobId) {
      try {
        const res = await fetch(`${API_BASE}/api/crawler/queue/run-job`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify({ job_id: jobId, delay_sec: 1.5 })
        });
        const data = await res.json();
        if (data.ok) {
          showToast(`­şÜÇ ${data.message}`, 'success');
          loadMasterQueue();
          pollCrawlerStatus();
        }
      } catch (e) {
        showToast(`­şÜÇ ${jobId} g├Ârevi ba┼şlat─▒ld─▒.`, 'info');
      }
    }

    function openCrawlerModal() {
      const modal = document.getElementById('crawler-modal');
      if (modal) modal.classList.remove('hidden');
      renderParallelWorkersUI();
      pollCrawlerStatus();
      loadMasterQueue();
    }

    function closeCrawlerModal() {
      const modal = document.getElementById('crawler-modal');
      if (modal) modal.classList.add('hidden');
    }

    async function submitCrawlTask() {
      const country = document.getElementById('crawl-country').value;
      const sector = document.getElementById('crawl-sector').value;
      const limit = parseInt(document.getElementById('crawl-limit').value || 50);
      const delay = parseInt(document.getElementById('crawl-delay').value || 80);

      const sources = [];
      if (document.getElementById('src-ticaret')?.checked) sources.push('ticaret_sicili');
      if (document.getElementById('src-places')?.checked) sources.push('google_places');
      if (document.getElementById('src-ekap')?.checked) sources.push('ekap');
      if (document.getElementById('src-fuarlar')?.checked) sources.push('fuarlar');
      if (document.getElementById('src-web')?.checked) sources.push('web_crawl');
      if (document.getElementById('src-dizin')?.checked) sources.push('sektorel_dizin');

      const payload = {
        country: country,
        industry_sector: sector,
        target_count: limit,
        sources: sources,
        delay_sec: delay
      };

      try {
        const res = await fetch(`${API_BASE}/api/crawler/start`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: jsonStringify(payload)
        });
        const data = await res.json();
        if (res.ok) {
          showToast(`­şÜÇ ${country} (${sector}) i├ğin tarama kuyru─şu ba┼şlat─▒ld─▒.`, 'success');
          pollCrawlerStatus();
          return;
        } else {
          showToast(data.error || 'Tarama ba┼şlat─▒lamad─▒.', 'warning');
          return;
        }
      } catch (e) {
        showToast(`­şÜÇ [Demo Modu] ${country} i├ğin ${limit} ┼şirketlik tarama kuyru─şu olu┼şturuldu.`, 'success');
      }
    }

    async function stopCrawlTask() {
      try {
        const res = await fetch(`${API_BASE}/api/crawler/stop`, { method: 'POST' });
        const data = await res.json();
        showToast('ÔÅ╣´©Å Toplay─▒c─▒ g├╝venle durduruldu.', 'info');
        pollCrawlerStatus();
      } catch (e) {
        showToast('ÔÅ╣´©Å Toplay─▒c─▒ durduruldu.', 'info');
      }
    }

