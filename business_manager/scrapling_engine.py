"""
NautiGraph TR — Scrapling Canlı Veri Kazıma ve Zenginleştirme Motoru
Bu modül, Scrapling kütüphanesini (Fetcher, Adaptive Selectors, Regex Ayrıştırma)
kullanarak B2B yat tasarım şirketlerinin web sitelerinden ve dizinlerinden
iletişim ve CAD teknolojisi verisi çeker.
"""
from __future__ import annotations

import re
import urllib.parse
from typing import Any, Dict, List, Optional

try:
    from scrapling.fetchers import Fetcher
    SCRAPLING_AVAILABLE = True
except Exception as e:
    SCRAPLING_AVAILABLE = False
    Fetcher = None


class MaritimeScraplingEngine:
    # Anti-Ban Filtresi: LinkedIn ve sosyal ağlara ASLA istek atılmaz
    BAN_RISK_DOMAINS = ["linkedin.com", "licdn.com", "facebook.com", "instagram.com", "twitter.com", "x.com", "tiktok.com"]

    EMAIL_PATTERN = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
    PHONE_PATTERN = re.compile(r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3}[-.\s]?\d{2}[-.\s]?\d{2}')
    CAD_KEYWORDS = ["rhino", "rhino 3d", "autocad", "maxsurf", "siemens nx", "catia", "solidworks", "orca3d", "ansys"]

    def __init__(self, timeout: int = 8):
        self.timeout = timeout

    # -------------------------------------------------------------------------
    # PURE PARSING FONKSİYONLARI (ağdan bağımsız — fixture tabanlı test edilir)
    # -------------------------------------------------------------------------

    @classmethod
    def is_ban_risk_domain(cls, domain_or_url: str) -> bool:
        """LinkedIn/facebook vb. sosyal ağ domainleri asla taranmaz."""
        d = (domain_or_url or "").lower()
        return any(b in d for b in cls.BAN_RISK_DOMAINS)

    @classmethod
    def extract_emails(cls, text: str) -> List[str]:
        """Metinden e-postaları çıkarır; asset uzantılı (@x.png) sahte eşleşmeleri eler."""
        emails: List[str] = []
        for em in cls.EMAIL_PATTERN.findall(text or ""):
            em_clean = em.lower().strip()
            if not em_clean.endswith((".png", ".jpg", ".jpeg", ".webp", ".svg", ".js")):
                if em_clean not in emails:
                    emails.append(em_clean)
        return emails

    @classmethod
    def extract_phones(cls, text: str) -> List[str]:
        """Metinden telefon numaralarını çıkarır (10+ karakter)."""
        phones: List[str] = []
        for ph in cls.PHONE_PATTERN.findall(text or ""):
            ph_clean = ph.strip()
            if len(ph_clean) >= 10 and ph_clean not in phones:
                phones.append(ph_clean)
        return phones

    @classmethod
    def detect_cad_tools(cls, text: str) -> List[str]:
        """Metinden CAD/CAE araç adlarını tespit eder (NautiGraph Tech Stack radarı)."""
        detected: List[str] = []
        text_lower = (text or "").lower()
        for kw in cls.CAD_KEYWORDS:
            if kw in text_lower:
                kw_title = kw.title() if kw != "siemens nx" else "Siemens NX"
                if kw_title not in detected:
                    detected.append(kw_title)
        return detected

    @property
    def is_available(self) -> bool:
        return SCRAPLING_AVAILABLE and Fetcher is not None

    def enrich_company_website(self, domain_or_url: str) -> Dict[str, Any]:
        """
        Hedef şirketin web sitesini (Impressum, iletişim, hakkımızda)
        Scrapling Fetcher ile tarayarak e-posta, telefon ve CAD araçlarını çıkarır.
        """
        result = {
            "success": False,
            "emails": [],
            "phones": [],
            "detected_cad": [],
            "scraped_urls": []
        }

        if not self.is_available:
            return result

        # Temiz URL oluştur
        raw = domain_or_url.strip()
        if not raw.startswith("http://") and not raw.startswith("https://"):
            base_url = f"https://{raw}"
        else:
            base_url = raw

        parsed = urllib.parse.urlparse(base_url)
        domain = parsed.netloc or parsed.path

        # Anti-Ban Filtresi: LinkedIn ve sosyal ağlara ASLA istek atılmaz
        if self.is_ban_risk_domain(domain):
            print(f"  [ANTI-BAN ENGELİ] {domain} güvenlik ve ban koruması nedeniyle kesinlikle taranmadı.")
            return result

        # Taranacak kritik sayfalar (Impressum & İletişim odaklı)
        target_paths = ["", "/impressum", "/iletisim", "/contact", "/mentions-legales", "/hakkimizda", "/about"]

        for path in target_paths:
            full_url = f"https://{domain}{path}"
            try:
                resp = Fetcher.get(full_url, timeout=self.timeout)
                if resp.status == 200:
                    result["scraped_urls"].append(full_url)
                    text = resp.text

                    # E-postaları, telefonları ve CAD araçlarını ayıkla (pure parser'lar)
                    for em_clean in self.extract_emails(text):
                        if em_clean not in result["emails"]:
                            result["emails"].append(em_clean)

                    for ph_clean in self.extract_phones(text):
                        if ph_clean not in result["phones"]:
                            result["phones"].append(ph_clean)

                    for kw_title in self.detect_cad_tools(text):
                        if kw_title not in result["detected_cad"]:
                            result["detected_cad"].append(kw_title)

                    if result["emails"] and len(result["scraped_urls"]) >= 2:
                        break  # Yeterli iletişim verisi bulundu
            except Exception:
                continue

        result["success"] = len(result["emails"]) > 0 or len(result["phones"]) > 0 or len(result["detected_cad"]) > 0
        return result
