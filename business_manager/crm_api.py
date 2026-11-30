"""
NautiGraph TR — CRM / Liste / Kampanya Domain Katmanı (LOOP2-08)
================================================================
server.py'deki HTTP handler'dan çıkarılan iş mantığı. Fonksiyonlar bir
sqlite3.Connection alır, payload dict'i döner veya CrmApiError fırlatır.

REVIEWER gate bu katmanda da geçerlidir:
  - Kampanya gövdesi mutlaka sequence_engine.compose_dispatch ile üretilir
    (İYS/ROKS ret linki + KVKK footer garantisi).
  - consent_status == 'opt_out' kontaklara ASLA gönderim yapılmaz.
"""
from __future__ import annotations

import json
import smtplib
import uuid
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from http import HTTPStatus
from typing import Any, Dict, List, Optional

from sequence_engine import TemplatePlaceholderLeak, compose_dispatch


class CrmApiError(Exception):
    """HTTP status taşıyan domain hatası; handler bunu send_json'a çevirir."""

    def __init__(self, message: str, status: int = HTTPStatus.BAD_REQUEST):
        super().__init__(message)
        self.status = status


# ---------------------------------------------------------------------------
# KVKK / İYS yardımcıları
# ---------------------------------------------------------------------------

ALLOWED_CONSENT_STATUSES = ("pending", "opt_in")


def sanitize_consent_status(value: Any) -> str:
    """Rıza durumu beyaz listesi (LOOP2-09).

    Manuel firma eklemede operatör yalnızca 'opt_in' (onay kutusu işaretli) veya
    varsayılan 'pending' gönderebilir; 'opt_out' veya geçersiz değer 'pending'e
    düşürülür (opt_out yalnızca İYS ret süreci üzerinden atanabilir).
    """
    return value if value in ALLOWED_CONSENT_STATUSES else "pending"


# ---------------------------------------------------------------------------
# Kampanya & Sekans
# ---------------------------------------------------------------------------

def resolve_campaign_step(db, camp_id: str, step_id: Optional[str]):
    """Kampanyayı ve gönderilecek sekans adımını çözümler. Yoksa CrmApiError fırlatır."""
    camp = db.execute("SELECT * FROM email_campaigns WHERE id = ?", (camp_id,)).fetchone()
    if not camp:
        raise CrmApiError("Kampanya bulunamadı.", HTTPStatus.NOT_FOUND)
    if step_id:
        step = db.execute(
            "SELECT * FROM sequence_steps WHERE id = ? AND campaign_id = ?", (step_id, camp_id)
        ).fetchone()
    else:
        step = db.execute(
            "SELECT * FROM sequence_steps WHERE campaign_id = ? ORDER BY step_number LIMIT 1", (camp_id,)
        ).fetchone()
    if not step:
        raise CrmApiError("Sekans adımı bulunamadı.")
    return camp, step


def dispatch_campaign_sequence(
    db,
    camp_id: str,
    step_id: Optional[str],
    company_ids: List[str],
    send_real_smtp: bool,
    host: str,
    port: int,
) -> Dict[str, Any]:
    """Seçili adımı hedef şirketlere gönderir; email_logs'a yazar, CRM aşamasını illetir.

    Sandbox modunda SMTP yapılmaz (sandbox relay yanıtı loglanır).
    Live modda yalnızca system_settings.smtp_mode == 'live' ise gerçek SMTP denenir.
    """
    camp, step = resolve_campaign_step(db, camp_id, step_id)

    if not company_ids and camp["target_list_id"]:
        m_rows = db.execute(
            "SELECT company_id FROM list_memberships WHERE list_id = ?", (camp["target_list_id"],)
        ).fetchall()
        company_ids = [r[0] for r in m_rows]
    if not company_ids:
        raise CrmApiError("Hedef firmalar veya liste boş.")

    settings = dict(db.execute("SELECT key, value FROM system_settings").fetchall())
    smtp_mode = settings.get("smtp_mode", "sandbox")

    dispatched: List[Dict[str, Any]] = []
    skipped: List[Dict[str, Any]] = []
    for cid in company_ids:
        comp = db.execute("SELECT * FROM companies WHERE id = ?", (cid,)).fetchone()
        if not comp:
            continue
        # İYS/ROKS: opt_out veren kontaklara gönderim yapılacak DEĞİL (kod seviyesinde zorunlu)
        contact = db.execute(
            "SELECT * FROM contacts WHERE company_id = ? AND type = 'email' AND consent_status != 'opt_out' "
            "ORDER BY is_verified DESC LIMIT 1", (cid,)
        ).fetchone()
        if not contact:
            continue

        sig = db.execute(
            "SELECT label, detail FROM intent_signals WHERE company_id = ? ORDER BY occurred_at DESC LIMIT 1", (cid,)
        ).fetchone()
        sig_label = sig["label"] if sig else "Sektörel Gelişmeler"
        sig_detail = sig["detail"] if sig else "Son Teknoloji Yatırımları"

        try:
            tech_stack = json.loads(comp["tech_stack_json"] or "[]")
            cad_tool = tech_stack[0] if tech_stack else "Rhino 3D"
        except Exception:
            cad_tool = "3D CAD / Klas Modelleme"

        replacements = {
            "{{firma_adi}}": comp["short_name"],
            "{{resmi_unvan}}": comp["legal_name"],
            "{{sehir}}": comp["province"],
            "{{ilce}}": comp["district"] or comp["province"],
            "{{tespit_edilen_cad}}": cad_tool,
            "{{son_sinyal}}": sig_label,
            "{{son_sinyal_detay}}": sig_detail,
            "{{yetkili_ad}}": contact["role_title"] or f"{comp['short_name']} Yetkilisi",
            "{{vkn}}": comp["vkn"] or ""
        }

        # LOOP10-30: ham şablon değişkeni sızıntısı → firma bu turda ATLANIR,
        # log yazılmaz (leak'li içerik veritabanına bile giremez)
        try:
            composed = compose_dispatch(
                step["subject_template"], step["body_template"],
                dict(comp), contact["value"], replacements, host, port, cid
            )
        except TemplatePlaceholderLeak as leak:
            skipped.append({"company": comp["short_name"], "reason": str(leak)})
            continue
        subject = composed["subject"]
        full_body = composed["body"]

        log_id = f"log-{uuid.uuid4().hex[:10]}"
        smtp_resp = "SMTP 250 2.0.0 OK: Delivered via NautiGraph Sandbox Relay"

        if send_real_smtp and smtp_mode == "live":
            try:
                srv = smtplib.SMTP(settings.get("smtp_host", "localhost"), int(settings.get("smtp_port", 587)), timeout=10)
                srv.starttls()
                if settings.get("smtp_user") and settings.get("smtp_pass"):
                    srv.login(settings.get("smtp_user"), settings.get("smtp_pass"))
                msg = MIMEMultipart()
                msg["From"] = f"{camp['from_name']} <{camp['from_email']}>"
                msg["To"] = contact["value"]
                msg["Subject"] = subject
                msg.attach(MIMEText(full_body, "plain", "utf-8"))
                srv.send_message(msg)
                srv.quit()
                smtp_resp = "SMTP 250 OK: Delivered via Live Mail Server"
            except Exception as e:
                smtp_resp = f"SMTP ERROR: {str(e)}"

        db.execute(
            """INSERT INTO email_logs (
                id, campaign_id, step_id, company_id, contact_id, recipient_email,
                recipient_name, rendered_subject, rendered_body, status, smtp_response, sent_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                log_id, camp_id, step["id"], cid, contact["id"], contact["value"],
                contact["role_title"] or comp["short_name"], subject, full_body,
                "sent", smtp_resp, datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )

        deal = db.execute("SELECT id, stage FROM crm_deals WHERE company_id = ? LIMIT 1", (cid,)).fetchone()
        if deal and deal["stage"] == "Yeni":
            db.execute(
                "UPDATE crm_deals SET stage = 'İletişim Kuruldu', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (deal["id"],)
            )

        dispatched.append({
            "log_id": log_id,
            "company": comp["short_name"],
            "email": contact["value"],
            "subject": subject,
            "smtp": smtp_resp
        })

    db.commit()
    return {
        "ok": True,
        "sent_count": len(dispatched),
        "step_title": step["title"],
        "dispatched": dispatched,
        "skipped_placeholder_leak": skipped
    }


# ---------------------------------------------------------------------------
# CRM Fırsatları (Deals)
# ---------------------------------------------------------------------------

def create_deal(db, data: Dict[str, Any]) -> Dict[str, Any]:
    cid = data.get("company_id")
    title = data.get("title", "").strip()
    amount = float(data.get("value_amount", 0))
    stage = data.get("stage", "Yeni")
    scope = data.get("proposal_scope", "Yat Tasarım & CAD/CFD Entegrasyonu")

    if not cid or not title:
        raise CrmApiError("Şirket ve anlaşma başlığı zorunludur.")

    deal_id = data.get("id") or f"deal-{uuid.uuid4().hex[:6]}"
    db.execute(
        """INSERT OR REPLACE INTO crm_deals (
            id, company_id, title, stage, value_amount, currency, assigned_to, proposal_scope, notes
        ) VALUES (?,?,?,?,?,?,?,?,?)""",
        (deal_id, cid, title, stage, amount, data.get("currency", "EUR"),
         data.get("assigned_to", "Emin A."), scope, data.get("notes", ""))
    )
    db.commit()
    return {"ok": True, "id": deal_id, "_status": HTTPStatus.CREATED}


def patch_deal(db, deal_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
    stage = data.get("stage")
    amount = data.get("value_amount")
    notes = data.get("notes")

    fields = []
    args: List[Any] = []
    if stage:
        fields.append("stage = ?")
        args.append(stage)
    if amount is not None:
        fields.append("value_amount = ?")
        args.append(float(amount))
    if notes is not None:
        fields.append("notes = ?")
        args.append(notes)
    if not fields:
        raise CrmApiError("Güncellenecek alan yok.")

    fields.append("updated_at = CURRENT_TIMESTAMP")
    args.append(deal_id)
    db.execute(f"UPDATE crm_deals SET {', '.join(fields)} WHERE id = ?", tuple(args))
    db.commit()
    return {"ok": True, "id": deal_id, "new_stage": stage}


# ---------------------------------------------------------------------------
# Listeler
# ---------------------------------------------------------------------------

def create_list(db, data: Dict[str, Any]) -> Dict[str, Any]:
    name = data.get("name", "").strip()
    if not name:
        raise CrmApiError("Liste adı zorunludur.")
    lid = f"lst-{uuid.uuid4().hex[:6]}"
    db.execute(
        "INSERT INTO saved_lists (id, name, type, description) VALUES (?,?,?,?)",
        (lid, name, data.get("type", "Statik Liste"), data.get("description", ""))
    )
    for cid in data.get("company_ids", []):
        db.execute("INSERT OR IGNORE INTO list_memberships (list_id, company_id) VALUES (?,?)", (lid, cid))
    db.commit()
    return {"ok": True, "id": lid, "_status": HTTPStatus.CREATED}


def add_list_members(db, list_id: str, company_ids: List[str]) -> Dict[str, Any]:
    added = 0
    for cid in company_ids:
        try:
            db.execute(
                "INSERT OR IGNORE INTO list_memberships (list_id, company_id) VALUES (?,?)", (list_id, cid)
            )
            added += 1
        except Exception:
            pass
    db.execute("UPDATE saved_lists SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (list_id,))
    db.commit()
    return {"ok": True, "added": added}


# ---------------------------------------------------------------------------
# E-posta Etkileşimi (açılma / yanıt / opt-out)
# ---------------------------------------------------------------------------

def record_email_interaction(db, log_id: str, action: str) -> Dict[str, Any]:
    """Gönderim loguna etkileşim yazar. 'opt_out' İYS ret sürecini tetikler."""
    log = db.execute("SELECT * FROM email_logs WHERE id = ?", (log_id,)).fetchone()
    if not log:
        raise CrmApiError("Log bulunamadı.", HTTPStatus.NOT_FOUND)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if action == "open":
        db.execute("UPDATE email_logs SET status = 'opened', opened_at = ? WHERE id = ?", (now, log_id))
    elif action == "reply":
        db.execute("UPDATE email_logs SET status = 'replied', replied_at = ? WHERE id = ?", (now, log_id))
        db.execute(
            "UPDATE crm_deals SET stage = 'Demo/Keşif', updated_at = ? WHERE company_id = ?",
            (now, log["company_id"])
        )
    elif action == "opt_out":
        db.execute("UPDATE email_logs SET status = 'opt_out', opt_out_at = ? WHERE id = ?", (now, log_id))
        db.execute("UPDATE contacts SET consent_status = 'opt_out' WHERE id = ?", (log["contact_id"],))

    db.commit()
    return {"ok": True, "action": action, "timestamp": now}


def record_iys_optout(
    db, email: str, source: str = "İYS_Ret_Bildirimi", reference: str = ""
) -> Dict[str, Any]:
    """İYS/ROKS ret bildirimi kaydı (LOOP4-12).

    consent_status='opt_out' yalnızca bu fonksiyon üzerinden set edilir —
    sanitize_consent_status beyaz listesinin ters uç köprüsü. Her ret, email_logs'a
    denetim kaydı olarak source/reference ile yazılır (KVKK md.11 delil sorumluluğu).
    """
    email = (email or "").strip().lower()
    if not email or "@" not in email or " " in email:
        raise CrmApiError("Geçerli bir e-posta adresi gerekli.", HTTPStatus.BAD_REQUEST)

    rows = db.execute(
        "SELECT id, company_id FROM contacts WHERE type = 'email' AND LOWER(TRIM(value)) = ?",
        (email,),
    ).fetchall()
    if not rows:
        raise CrmApiError("Bu e-postaya ait kontak bulunamadı.", HTTPStatus.NOT_FOUND)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for r in rows:
        db.execute("UPDATE contacts SET consent_status = 'opt_out' WHERE id = ?", (r["id"],))
        db.execute(
            """INSERT INTO email_logs (id, company_id, contact_id, recipient_email,
                rendered_subject, rendered_body, status, smtp_response, sent_at, opt_out_at, error_message)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                f"iys-{uuid.uuid4().hex[:12]}",
                r["company_id"],
                r["id"],
                email,
                f"[İYS RET] {source}",
                reference or "İYS/ROKS ret bildirimi denetim kaydı",
                "opt_out",
                f"İYS ret kaydı: {source}",
                now,
                now,
                None,
            ),
        )
    db.commit()
    return {"ok": True, "email": email, "updated": len(rows), "source": source, "timestamp": now}
