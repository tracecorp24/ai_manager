"""
NautiGraph TR — E-Posta Sequence Motoru (pure fonksiyon katmanı)
================================================================
app.py monolith'inden çıkarılan (LOOP1-02) şablon enterpolasyonu ve
KVKK/İYS/ROKS hukuki footer üretimi. DB'ye ve ağa bağımlı değildir.

REVIEWER kuralı: İYS/ROKS ret linki (opt-out) OLMAYAN bir sequence gövdesi
onaylanamaz — build_legal_footer her gönderim gövdesine zorunlu eklenir.

LOOP10-30 kuralı: render sonrası gövdede kalan {{placeholder}} = sızıntı.
Ham şablon değişkeni içeren bir e-posta gönderilemez — TemplatePlaceholderLeak
yükseltilir (crm_api bunu HTTP 500/422'ye çevirir, gönderim yazılmaz).
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

PLACEHOLDER_RE = re.compile(r"\{\{[^{}]*\}\}")


class TemplatePlaceholderLeak(Exception):
    """Render sonrası gövdede ham {{placeholder}} kaldı — gönderim YASAK."""


def render_template(subject: str, body: str, replacements: Dict[str, str]) -> tuple:
    """Şablonlardaki {{degisken}} placeholder'larını değerlerle değiştirir.

    (rendered_subject, rendered_body) döner. Değerler str'e çevrilir.
    """
    rendered_subject = subject
    rendered_body = body
    for key, value in replacements.items():
        rendered_subject = rendered_subject.replace(key, str(value))
        rendered_body = rendered_body.replace(key, str(value))
    return rendered_subject, rendered_body


def build_opt_out_link(host: str, port: int, email: str, company_id: str) -> str:
    """İYS/ROKS uyumlu tek tık ret linki üretir."""
    from urllib.parse import quote
    return f"http://{host}:{port}/api/email-logs/opt-out?email={quote(email)}&cid={quote(company_id)}"


def build_legal_footer(legal_name: str, opt_out_link: str) -> str:
    """KVKK md. 5/2-f + 6563 sayılı Kanun uyarınca zorunlu hukuki footer."""
    return (
        f"\n\n---\nBu e-posta 6563 sayılı Kanun ve KVKK md. 5/2-f "
        f"(Meşru Menfaat / Tacir İletişimi) kapsamında {legal_name} tüzel "
        f"kişiliğine ticari elektronik ileti olarak iletilmiştir. "
        f"İletişim listesinden çıkmak için: {opt_out_link}"
    )


def compose_dispatch(
    subject_template: str,
    body_template: str,
    company: Dict[str, Any],
    contact_value: str,
    replacements: Dict[str, str],
    host: str = "127.0.0.1",
    port: int = 8765,
    company_id: Optional[str] = None,
) -> Dict[str, str]:
    """Tek gönderim için tam gövdeyi hazırlar: şablon render + opt-out footer.

    Dönen dict: {"subject", "body", "opt_out_link"}
    company_id verilmezse company['id'] kullanılır.
    """
    cid = company_id or company.get("id", "")
    subject, body = render_template(subject_template, body_template, replacements)

    # LOOP10-30: ham şablon değişkeni sızıntısı kontrolü — footer'DAN ÖNCE
    leftover = PLACEHOLDER_RE.search(subject) or PLACEHOLDER_RE.search(body)
    if leftover:
        leaked = sorted(set(PLACEHOLDER_RE.findall(subject + body)))
        raise TemplatePlaceholderLeak(
            f"Şablon değişkeni sızıntısı: {leaked} — bu değişkenler replacements'ta "
            f"tanımlı değil. Gönderim reddedildi (cid={cid})."
        )

    link = build_opt_out_link(host, port, contact_value, cid)
    full_body = body + build_legal_footer(company.get("legal_name", ""), link)
    return {"subject": subject, "body": full_body, "opt_out_link": link}
