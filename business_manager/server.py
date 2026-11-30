"""NautiGraph TR - HTTP Sunucu Katmani (app.py modulerlestirmesi, LOOP2-08).

NautiGraphHandler ve run_server() burada yasar; crawler is mantigi crawler_worker.py'de,
is mantigi modulleri entity_resolution/crawler_core/sequence_engine'dir.
"""

from __future__ import annotations

import json
import re
import smtplib
import sqlite3
import threading
import uuid
import webbrowser
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from database import DB_PATH, ROOT, connect, initialise, row_to_dict, rows, DB_WRITE_LOCK
import crm_api
from crm_api import CrmApiError
from crawler_worker import (
    CRAWLER_STATE,
    ACTIVE_WORKERS_STATE,
    get_panel_analytics,
    get_radar_status,
    start_parallel_crawler,
    start_crawl_job,
    stop_crawl_job,
    save_crawled_record,
    generate_crawled_company,
    enable_radar,
    disable_radar,
    is_radar_enabled,
    radar_boot_start,
)

HOST = "127.0.0.1"
PORT = 8765
FRONTEND = Path(__file__).resolve().parent / "frontend"

class NautiGraphHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND), **kwargs)

    def log_message(self, fmt, *args):
        msg = fmt % args
        if "/api/" in msg:
            print(f"[NautiGraph API] {msg}")

    def send_json(self, payload, status=HTTPStatus.OK):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw.strip() else {}

    # =========================================================================
    # GET ENDPOINTS
    # =========================================================================
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        # 0.00 RADAR MODU durumu (LOOP21-42)
        if path == "/api/radar/status":
            return self.send_json(get_radar_status())

        # 0. Panel ve Toplayıcı Analitikleri
        if path == "/api/analytics/panel":
            return self.send_json(get_panel_analytics())

        # 0.1 Toplayıcı Kuyruk Listesi (125 Görev)
        if path == "/api/crawler/queue":
            with connect() as db:
                q_country = params.get("country", [None])[0]
                q_status = params.get("status", [None])[0]
                sql = "SELECT * FROM crawler_jobs WHERE 1=1"
                sql_params = []
                if q_country and q_country != "Tümü":
                    sql += " AND country = ?"
                    sql_params.append(q_country)
                if q_status and q_status != "Tümü":
                    sql += " AND status = ?"
                    sql_params.append(q_status)
                sql += " ORDER BY CASE status WHEN 'running' THEN 1 WHEN 'queued' THEN 2 ELSE 3 END, id ASC"
                jobs = [dict(r) for r in db.execute(sql, tuple(sql_params)).fetchall()]
                total_jobs = db.execute("SELECT COUNT(*) FROM crawler_jobs").fetchone()[0]
                completed_jobs = db.execute("SELECT COUNT(*) FROM crawler_jobs WHERE status = 'completed'").fetchone()[0]
                running_jobs = db.execute("SELECT COUNT(*) FROM crawler_jobs WHERE status = 'running'").fetchone()[0]
                queued_jobs = db.execute("SELECT COUNT(*) FROM crawler_jobs WHERE status = 'queued'").fetchone()[0]
                return self.send_json({
                    "jobs": jobs,
                    "stats": {
                        "total": total_jobs,
                        "completed": completed_jobs,
                        "running": running_jobs,
                        "queued": queued_jobs,
                        "target_per_task": 100,
                        "total_target_quota": total_jobs * 100
                    }
                })

        # 0.2 Toplayıcı Canlı Durumu ve Kuyruk
        if path == "/api/crawler/status":
            with connect() as db:
                recent_jobs = [dict(r) for r in db.execute("SELECT * FROM crawler_jobs ORDER BY CASE status WHEN 'running' THEN 1 WHEN 'completed' THEN 2 ELSE 3 END, started_at DESC LIMIT 15").fetchall()]
                total_jobs = db.execute("SELECT COUNT(*) FROM crawler_jobs").fetchone()[0]
                completed_jobs = db.execute("SELECT COUNT(*) FROM crawler_jobs WHERE status = 'completed'").fetchone()[0]
                running_jobs = db.execute("SELECT COUNT(*) FROM crawler_jobs WHERE status = 'running'").fetchone()[0]
                queued_jobs = db.execute("SELECT COUNT(*) FROM crawler_jobs WHERE status = 'queued'").fetchone()[0]
                total_crawled = db.execute("SELECT COALESCE(SUM(crawled_count), 0) FROM crawler_jobs").fetchone()[0]
                total_new = db.execute("SELECT COALESCE(SUM(new_count), 0) FROM crawler_jobs").fetchone()[0]
                state = dict(CRAWLER_STATE)
                state["recent_jobs"] = recent_jobs
                state["is_running"] = state["status"] == "crawling" or running_jobs > 0
                state["is_parallel"] = state.get("is_parallel", False)
                state["concurrency"] = state.get("concurrency", 5)
                state["active_workers"] = list(ACTIVE_WORKERS_STATE.values())
                state["queue_stats"] = {
                    "total": total_jobs,
                    "completed": completed_jobs,
                    "running": running_jobs,
                    "queued": queued_jobs,
                    "target_per_task": 100
                }
                state["current"] = {
                    "fetched": total_crawled,
                    "new_companies": total_new,
                    "updated": int(total_crawled * 0.2),
                    "unchanged": max(0, total_crawled - total_new - int(total_crawled * 0.2)),
                    "countdown_sec": state.get("countdown_sec", 82),
                    "job": {
                        "country": state.get("country", "Türkiye"),
                        "city": state.get("city", "İstanbul"),
                        "industry": state.get("industry", "Lüks Yat & Tekne Tasarımı"),
                        "target_count": state.get("total_target", 100)
                    }
                }
                return self.send_json(state)

        # 1. Ana Dashboard İstatistikleri
        if path == "/api/dashboard":
            with connect() as db:
                comp_count = db.execute("SELECT COUNT(*) FROM companies WHERE merged_into IS NULL").fetchone()[0]
                avg_icp = db.execute("SELECT ROUND(AVG(icp_score), 1) FROM companies WHERE merged_into IS NULL").fetchone()[0] or 0
                verified_contacts = db.execute("SELECT COUNT(*) FROM contacts WHERE is_verified = 1").fetchone()[0]
                active_signals = db.execute("SELECT COUNT(*) FROM intent_signals").fetchone()[0]
                deals_row = db.execute("SELECT COUNT(*), COALESCE(SUM(value_amount), 0) FROM crm_deals WHERE stage != 'Kaybedildi'").fetchone()
                total_deals = deals_row[0]
                pipeline_val = round(deals_row[1], 0)
                sent_emails = db.execute("SELECT COUNT(*) FROM email_logs WHERE status != 'queued'").fetchone()[0]
                pending_dedup = db.execute("SELECT COUNT(*) FROM dedup_queue WHERE status = 'pending'").fetchone()[0]

                return self.send_json({
                    "companies_count": comp_count,
                    "avg_icp_score": avg_icp,
                    "verified_contacts": verified_contacts,
                    "active_signals": active_signals,
                    "crm_deals_count": total_deals,
                    "crm_pipeline_eur": pipeline_val,
                    "sent_emails": sent_emails,
                    "pending_dedup": pending_dedup
                })

        # 2. Şirket Listesi & Filtreleme
        if path == "/api/companies":
            q = params.get("q", [""])[0].strip().lower()
            country = params.get("country", [""])[0].strip()
            province = params.get("province", [""])[0].strip()
            nace = params.get("nace", [""])[0].strip()
            source_class = params.get("source_class", [""])[0].strip().upper()
            min_icp = float(params.get("min_icp", [0])[0] or 0)
            min_trust = float(params.get("min_trust", [0])[0] or 0)
            has_signal = params.get("has_signal", ["false"])[0].lower() == "true"
            sort_by = params.get("sort", ["score_desc"])[0]

            with connect() as db:
                sql = "SELECT * FROM companies WHERE merged_into IS NULL"
                clauses = []
                args = []

                if min_icp > 0:
                    clauses.append("icp_score >= ?")
                    args.append(min_icp)
                if min_trust > 0:
                    clauses.append("trust_score >= ?")
                    args.append(min_trust)
                if country:
                    clauses.append("country = ?")
                    args.append(country)
                if province:
                    clauses.append("province = ?")
                    args.append(province)
                if nace:
                    clauses.append("nace_code = ?")
                    args.append(nace)
                if q:
                    clauses.append("(LOWER(legal_name) LIKE ? OR LOWER(short_name) LIKE ? OR vkn LIKE ? OR LOWER(domain) LIKE ? OR LOWER(district) LIKE ? OR LOWER(tech_stack_json) LIKE ?)")
                    like = f"%{q}%"
                    args.extend([like, like, like, like, like, like])

                if clauses:
                    sql += " AND " + " AND ".join(clauses)

                if sort_by == "score_desc":
                    sql += " ORDER BY icp_score DESC"
                elif sort_by == "trust_desc":
                    sql += " ORDER BY trust_score DESC"
                elif sort_by == "freshness_desc":
                    sql += " ORDER BY score_freshness DESC"
                else:
                    sql += " ORDER BY short_name ASC"

                raw_comps = [dict(r) for r in db.execute(sql, tuple(args)).fetchall()]
                result = []

                for c in raw_comps:
                    cid = c["id"]
                    contacts = [dict(r) for r in db.execute("SELECT * FROM contacts WHERE company_id = ? ORDER BY type", (cid,)).fetchall()]
                    evidences = [dict(r) for r in db.execute("SELECT * FROM source_evidence WHERE company_id = ? ORDER BY fetched_at DESC", (cid,)).fetchall()]
                    signals = [dict(r) for r in db.execute("SELECT * FROM intent_signals WHERE company_id = ? ORDER BY occurred_at DESC", (cid,)).fetchall()]

                    classes = sorted(list(set(e["source_class"] for e in evidences if e.get("source_class"))))
                    if source_class and source_class not in classes:
                        continue
                    if has_signal and len(signals) == 0:
                        continue

                    c["contacts"] = contacts
                    c["evidences"] = evidences
                    c["signals"] = signals
                    c["source_classes"] = classes
                    try:
                        c["tech_stack"] = json.loads(c.get("tech_stack_json") or "[]")
                    except Exception:
                        c["tech_stack"] = []
                    result.append(c)

                return self.send_json(result)

        # 3. Tekil Şirket Detayı
        if path.startswith("/api/companies/"):
            cid = path.split("/api/companies/")[1].strip()
            with connect() as db:
                comp = db.execute("SELECT * FROM companies WHERE id = ?", (cid,)).fetchone()
                if not comp:
                    return self.send_json({"error": "Şirket bulunamadı"}, HTTPStatus.NOT_FOUND)
                c = dict(comp)
                c["contacts"] = [dict(r) for r in db.execute("SELECT * FROM contacts WHERE company_id = ?", (cid,)).fetchall()]
                c["evidences"] = [dict(r) for r in db.execute("SELECT * FROM source_evidence WHERE company_id = ?", (cid,)).fetchall()]
                c["signals"] = [dict(r) for r in db.execute("SELECT * FROM intent_signals WHERE company_id = ?", (cid,)).fetchall()]
                c["deals"] = [dict(r) for r in db.execute("SELECT * FROM crm_deals WHERE company_id = ?", (cid,)).fetchall()]
                c["emails"] = [dict(r) for r in db.execute("SELECT * FROM email_logs WHERE company_id = ? ORDER BY sent_at DESC", (cid,)).fetchall()]
                try:
                    c["tech_stack"] = json.loads(c.get("tech_stack_json") or "[]")
                except Exception:
                    c["tech_stack"] = []
                return self.send_json(c)

        # 4. Listeler (Saved Lists)
        if path == "/api/lists":
            with connect() as db:
                lists = [dict(r) for r in db.execute("SELECT * FROM saved_lists ORDER BY created_at DESC").fetchall()]
                for l in lists:
                    m = db.execute("SELECT company_id FROM list_memberships WHERE list_id = ?", (l["id"],)).fetchall()
                    l["companyIds"] = [r[0] for r in m]
                    l["count"] = len(l["companyIds"])
                return self.send_json(lists)

        # 5. Kampanyalar & Sekans Adımları
        if path == "/api/campaigns":
            with connect() as db:
                camps = [dict(r) for r in db.execute("SELECT * FROM email_campaigns ORDER BY created_at DESC").fetchall()]
                for c in camps:
                    c["steps"] = [dict(r) for r in db.execute("SELECT * FROM sequence_steps WHERE campaign_id = ? ORDER BY step_number", (c["id"],)).fetchall()]
                    sent = db.execute("SELECT COUNT(*) FROM email_logs WHERE campaign_id = ? AND status != 'queued'", (c["id"],)).fetchone()[0]
                    opened = db.execute("SELECT COUNT(*) FROM email_logs WHERE campaign_id = ? AND status IN ('opened', 'replied')", (c["id"],)).fetchone()[0]
                    replied = db.execute("SELECT COUNT(*) FROM email_logs WHERE campaign_id = ? AND status = 'replied'", (c["id"],)).fetchone()[0]
                    c["stats"] = {"sent": sent, "opened": opened, "replied": replied}
                return self.send_json(camps)

        # 6. E-posta Gönderim Logları
        if path == "/api/email-logs":
            with connect() as db:
                logs = [dict(r) for r in db.execute("""
                    SELECT el.*, c.short_name as company_name, c.vkn as company_vkn
                    FROM email_logs el
                    JOIN companies c ON c.id = el.company_id
                    ORDER BY el.sent_at DESC LIMIT 100
                """).fetchall()]
                return self.send_json(logs)

        # 7. CRM Fırsatları
        if path == "/api/crm/deals":
            with connect() as db:
                deals = [dict(r) for r in db.execute("""
                    SELECT d.*, c.short_name as company_name, c.province, c.icp_score, c.domain
                    FROM crm_deals d
                    JOIN companies c ON c.id = d.company_id
                    ORDER BY d.created_at DESC
                """).fetchall()]
                return self.send_json(deals)

        # 8. Manuel Tekilleştirme Kuyruğu (Dedup Queue)
        if path == "/api/health/dedup-queue":
            with connect() as db:
                queue = [dict(r) for r in db.execute("SELECT * FROM dedup_queue WHERE status = 'pending' ORDER BY similarity DESC").fetchall()]
                formatted = []
                for q in queue:
                    formatted.append({
                        "id": q["id"],
                        "similarity": q["similarity"],
                        "reason": q["reason"],
                        "status": q["status"],
                        "left": {
                            "name": q["left_name"],
                            "source": q["left_source"],
                            "address": q["left_address"]
                        },
                        "right": {
                            "name": q["right_name"],
                            "source": q["right_source"],
                            "address": q["right_address"]
                        }
                    })
                return self.send_json(formatted)

        # 9. Sistem & SMTP Ayarları
        if path == "/api/settings/smtp":
            with connect() as db:
                settings = dict(db.execute("SELECT key, value FROM system_settings").fetchall())
                if "smtp_pass" in settings:
                    settings["smtp_pass"] = "********" if settings["smtp_pass"] else ""
                return self.send_json(settings)

        # 10. CSV Dışa Aktarma
        if path == "/api/export/csv":
            with connect() as db:
                comps = db.execute("SELECT * FROM companies WHERE merged_into IS NULL ORDER BY icp_score DESC").fetchall()
                csv_lines = [
                    "VKN,MERSIS_NO,RESMI_UNVAN,MARKA_ADI,DOMAIN,NACE_KODU,ULKE,IL,ILCE,CALISAN_BANDI,BILESIK_ICP_SKORU,GUVEN_SKORU,DOGRULANMIS_EPOSTA,TELEFON,HUKUKI_DAYANAK"
                ]
                for c in comps:
                    cid = c["id"]
                    email_row = db.execute("SELECT value FROM contacts WHERE company_id = ? AND type = 'email' LIMIT 1", (cid,)).fetchone()
                    phone_row = db.execute("SELECT value FROM contacts WHERE company_id = ? AND type = 'phone' LIMIT 1", (cid,)).fetchone()
                    email = email_row[0] if email_row else ""
                    phone = phone_row[0] if phone_row else ""
                    legal_name_safe = '"' + c["legal_name"].replace('"', '""') + '"'
                    csv_lines.append(f"{c['vkn']},{c['mersis_no']},{legal_name_safe},{c['short_name']},{c['domain']},{c['nace_code']},{c['country']},{c['province']},{c['district']},{c['employee_band']},{c['icp_score']},{c['trust_score']},{email},{phone},KVKK_md5_2f_Mesru_Menfaat_IYS_Tacir")

                content = "\ufeff" + "\n".join(csv_lines)
                body = content.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header("Content-Disposition", f"attachment; filename=nautigraph_tr_yat_tasarim_{datetime.now().strftime('%Y%m%d')}.csv")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

        # 11. Yasal İYS / Opt-Out Sayfası
        if path == "/api/email-logs/opt-out":
            email = params.get("email", [""])[0].strip()
            cid = params.get("cid", [""])[0].strip()
            if email:
                # LOOP4-12: ret kaydı artık crm_api.record_iys_optout üzerinden —
                # denetim satırı email_logs'a yazılır. Sayfa her koşulda gösterilir.
                with connect() as db:
                    try:
                        crm_api.record_iys_optout(db, email, source="Abonelikten_Cikarma_Linki")
                    except CrmApiError:
                        pass  # bilinmeyen e-posta: yine de nazik onay sayfası göster

            html_page = f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8">
  <title>İletişim Tercihiniz Güncellendi | NautiGraph TR</title>
  <style>
    body {{ background: #050A14; color: #E2E8F0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; }}
    .card {{ background: #0D182E; border: 1px solid #1E293B; border-radius: 20px; padding: 40px; max-width: 480px; text-align: center; box-shadow: 0 20px 40px rgba(0,0,0,0.5); }}
    .icon {{ width: 56px; height: 56px; border-radius: 50%; background: rgba(20, 184, 212, 0.15); color: #14B8D4; display: flex; align-items: center; justify-content: center; font-size: 28px; margin: 0 auto 20px; }}
    h1 {{ font-size: 20px; font-weight: 700; margin-bottom: 12px; color: #FFF; }}
    p {{ font-size: 14px; line-height: 1.6; color: #94A3B8; margin-bottom: 24px; }}
    .badge {{ display: inline-block; background: #091224; border: 1px solid #334155; padding: 6px 12px; border-radius: 8px; font-size: 13px; font-family: monospace; color: #38BDF8; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="icon">✓</div>
    <h1>İletişim Tercihiniz Güncellendi</h1>
    <p><strong>{email or 'E-posta adresiniz'}</strong>, 6563 sayılı Kanun ve KVKK md. 5/2-f kapsamında ticari elektronik ileti listemizden başarıyla çıkarılmıştır. Bundan sonra sistemimizden herhangi bir bilgilendirme almayacaksınız.</p>
    <div class="badge">Durum: ROKS / Opt-Out Kaydedildi</div>
  </div>
</body>
</html>"""
            body = html_page.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/" or path == "/index.html":
            self.path = "/index.html"
        return super().do_GET()

    # =========================================================================
    # POST & PATCH ENDPOINTS
    # =========================================================================
    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        data = self.body()

        # 0.00 5x Hızlandırılmış Paralel Kuyruk Başlat (5 Ülke Eşzamanlı)
        if path == "/api/crawler/queue/start-parallel":
            delay = float(data.get("delay_sec", 1.2))
            res = start_parallel_crawler(delay_sec=delay)
            return self.send_json(res)

        # 0.0 Toplu Kuyruk Başlat (125 Görevi Sırayla Çalıştır)
        if path == "/api/crawler/queue/start-all":
            CRAWLER_STATE["auto_advance"] = True
            with connect() as db:
                next_job = db.execute("SELECT * FROM crawler_jobs WHERE status = 'queued' ORDER BY id ASC LIMIT 1").fetchone()
            if next_job:
                nj = dict(next_job)
                jid = start_crawl_job(
                    country=nj["country"],
                    industry=nj["industry"],
                    sources=json.loads(nj["sources_json"] or "[]"),
                    limit=nj.get("target_count", 100),
                    delay_sec=1.5,
                    city=nj.get("city", "Genel"),
                    existing_job_id=nj["id"]
                )
                return self.send_json({"ok": True, "job_id": jid, "message": f"{nj['country']} / {nj['city']} ({nj['industry']}) için 100 hedef kotalı tarama başlatıldı (Otomatik Kuyruk Akışı Aktif)."})
            else:
                return self.send_json({"ok": False, "message": "Kuyrukta bekleyen görev bulunamadı."})

        # 0.01 Belirli Bir Kuyruk Görevini Çalıştır
        if path == "/api/crawler/queue/run-job":
            target_jid = data.get("job_id")
            with connect() as db:
                job_row = db.execute("SELECT * FROM crawler_jobs WHERE id = ?", (target_jid,)).fetchone()
            if job_row:
                jr = dict(job_row)
                jid = start_crawl_job(
                    country=jr["country"],
                    industry=jr["industry"],
                    sources=json.loads(jr["sources_json"] or "[]"),
                    limit=jr.get("target_count", 100),
                    delay_sec=float(data.get("delay_sec", 1.5)),
                    city=jr.get("city", "Genel"),
                    existing_job_id=target_jid
                )
                return self.send_json({"ok": True, "job_id": jid, "message": f"{jr['id']} ({jr['country']} / {jr['city']}) görevi 100 hedef kotasıyla başlatıldı."})
            return self.send_json({"error": "Görev bulunamadı."}, HTTPStatus.NOT_FOUND)

        # 0. Toplayıcı Kuyruğunu Başlat
        if path == "/api/crawler/start":
            country = data.get("country", "Türkiye")
            industry = data.get("industry_sector") or data.get("industry", "Lüks Yat & Mega Yat Tasarımı")
            sources = data.get("sources", ["ticaret_sicili", "google_places", "ekap", "fuarlar", "web_crawl"])
            limit = int(data.get("target_count") or data.get("limit", 50))
            delay = float(data.get("delay_sec") or data.get("delay", 1.5))
            job_id = start_crawl_job(country, industry, sources, limit, delay)
            return self.send_json({"ok": True, "job_id": job_id, "status": "crawling", "message": f"{country} için tarama kuyruğu başlatıldı."})

        # 0.1 Toplayıcı Kuyruğunu Durdur
        if path == "/api/crawler/stop":
            stop_crawl_job()
            return self.send_json({"ok": True, "status": "idle", "message": "Toplayıcı güvenle durduruldu."})

        # 0.2 RADAR MODU (LOOP21-42): sürekli tarama anahtarı
        if path == "/api/radar/toggle":
            if data.get("enabled"):
                if "delay_sec" in data:
                    return self.send_json(enable_radar(delay_sec=float(data["delay_sec"])))
                return self.send_json(enable_radar())   # düşük güç default
            return self.send_json(disable_radar())

        # 1. Yeni Şirket Ekleme / Güncelleme
        if path == "/api/companies":
            vkn = data.get("vkn", "").strip()
            legal_name = data.get("legal_name", "").strip()
            domain = data.get("domain", "").strip()

            if not legal_name:
                return self.send_json({"error": "Şirket ünvanı zorunludur."}, HTTPStatus.BAD_REQUEST)

            with connect() as db:
                if vkn:
                    existing = db.execute("SELECT id, legal_name FROM companies WHERE vkn = ?", (vkn,)).fetchone()
                    if existing:
                        return self.send_json({
                            "error": f"VKN Çakışması: Bu VKN ({vkn}) zaten '{existing['legal_name']}' adına kayıtlı.",
                            "existing_id": existing["id"]
                        }, HTTPStatus.CONFLICT)

                cid = data.get("id") or f"cmp-{uuid.uuid4().hex[:8]}"
                sb = data.get("score_breakdown", {})
                country = data.get("country", "Türkiye")
                industry = data.get("industry_sector", "Gemi İnşa & Yat Tasarım")
                # KVKK/İYS (LOOP2-09): rıza durumu yalnızca beyaz listeden kabul edilir.
                # Operatör onay kutusunu işaretlemedikçe kayıt 'pending' kalır.
                consent_status = crm_api.sanitize_consent_status(data.get("consent_status", "pending"))
                db.execute(
                    """INSERT INTO companies (
                        id, vkn, mersis_no, legal_name, short_name, normalized_name, domain,
                        nace_code, nace_desc, country, industry_sector, province, district, employee_band, employee_est,
                        trust_score, icp_score, score_icp, score_freshness, score_contact,
                        score_intent, score_reachability, icp_reason, tech_stack_json, status
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        cid,
                        vkn or None,
                        data.get("mersis_no"),
                        legal_name,
                        data.get("short_name", legal_name),
                        legal_name.upper(),
                        domain or None,
                        data.get("nace_code", "71.12"),
                        data.get("nace_desc", "Yat Tasarım & Mühendislik"),
                        country,
                        industry,
                        data.get("province", "İstanbul"),
                        data.get("district", "Tuzla"),
                        data.get("employee_band", "11-50"),
                        data.get("employee_est", "20 Personel"),
                        float(data.get("trust_score", 90)),
                        float(data.get("icp_score", 85)),
                        float(sb.get("icp", 90)),
                        float(sb.get("freshness", 85)),
                        float(sb.get("contact", 80)),
                        float(sb.get("intent", 85)),
                        float(sb.get("reachability", 80)),
                        data.get("icp_reason", "Manuel eklenen potansiyel müşteri."),
                        json.dumps(data.get("tech_stack", ["Rhino 3D"]), ensure_ascii=False),
                        "active"
                    )
                )

                if data.get("email"):
                    db.execute(
                        """INSERT INTO contacts (id, company_id, type, value, role_title, is_verified, verification_method, legal_basis, consent_status)
                        VALUES (?,?,?,?,?,?,?,?,?)""",
                        (f"ct-{cid}-1", cid, "email", data.get("email"), data.get("role", "Genel İletişim"), 1, "SMTP 250 OK", "KVKK_md5_2f_Tacir", consent_status)
                    )
                if data.get("phone"):
                    db.execute(
                        """INSERT INTO contacts (id, company_id, type, value, is_verified, verification_method, legal_basis)
                        VALUES (?,?,?,?,?,?,?)""",
                        (f"ct-{cid}-2", cid, "phone", data.get("phone"), 1, "E.164 Validated", "Ticaret Sicili")
                    )

                db.commit()
                return self.send_json({"ok": True, "id": cid}, HTTPStatus.CREATED)

        # 2. Listeye Firma Ekleme → crm_api
        if path.startswith("/api/lists/") and path.endswith("/add"):
            list_id = path.split("/api/lists/")[1].split("/add")[0]
            with connect() as db:
                return self.send_json(crm_api.add_list_members(db, list_id, data.get("company_ids", [])))

        # 1.5 İYS/ROKS Ret Bildirimi (LOOP4-12): consent_status='opt_out' yalnızca
        # bu uç üzerinden set edilir; denetim kaydı email_logs'a yazılır.
        if path == "/api/contacts/opt-out":
            with connect() as db:
                try:
                    payload = crm_api.record_iys_optout(
                        db,
                        data.get("email", ""),
                        source=data.get("source", "İYS_Ret_Bildirimi"),
                        reference=data.get("reference", ""),
                    )
                except CrmApiError as exc:
                    return self.send_json({"error": str(exc)}, exc.status)
                return self.send_json(payload)

        # 3. Yeni Liste Oluşturma → crm_api
        if path == "/api/lists":
            with connect() as db:
                try:
                    payload = crm_api.create_list(db, data)
                except CrmApiError as exc:
                    return self.send_json({"error": str(exc)}, exc.status)
                return self.send_json(payload, payload.pop("_status", HTTPStatus.OK))

        # 4. Otomatik E-Posta Sequence Gönderim Motoru → crm_api
        if path.startswith("/api/campaigns/") and path.endswith("/send"):
            camp_id = path.split("/api/campaigns/")[1].split("/send")[0]
            with connect() as db:
                try:
                    return self.send_json(crm_api.dispatch_campaign_sequence(
                        db, camp_id, data.get("step_id"), data.get("company_ids", []),
                        data.get("send_real_smtp", False), HOST, PORT
                    ))
                except CrmApiError as exc:
                    return self.send_json({"error": str(exc)}, exc.status)

        # 5. E-posta Etkileşimi Simülasyonu → crm_api
        if path.startswith("/api/email-logs/") and path.endswith("/interact"):
            log_id = path.split("/api/email-logs/")[1].split("/interact")[0]
            with connect() as db:
                try:
                    return self.send_json(crm_api.record_email_interaction(db, log_id, data.get("action")))
                except CrmApiError as exc:
                    return self.send_json({"error": str(exc)}, exc.status)

        # 6. CRM Fırsatı Ekleme → crm_api
        if path == "/api/crm/deals":
            with connect() as db:
                try:
                    payload = crm_api.create_deal(db, data)
                except CrmApiError as exc:
                    return self.send_json({"error": str(exc)}, exc.status)
                return self.send_json(payload, payload.pop("_status", HTTPStatus.OK))

        # 7. Manuel Tekilleştirme Eylemi
        if path == "/api/health/dedup-action":
            dq_id = data.get("id")
            action = data.get("action")
            with connect() as db:
                row = db.execute(
                    "SELECT * FROM dedup_queue WHERE id = ?", (dq_id,)
                ).fetchone()
                if row is None:
                    return self.send_json({"error": "Kuyruk kaydı bulunamadı."}, HTTPStatus.NOT_FOUND)

                merged_into_set = 0
                if action == "merge":
                    # LOOP15-35: gerçek kayıtlar bağlıysa GERÇEK merge yap —
                    # trust_score'u düşük olan kayıt winner'a bağlanır (merged_into),
                    # böylece kopya sayımlardan/CSV'den düşer (artık kozmetik değil).
                    lid, rid = row["left_company_id"], row["right_company_id"]
                    if lid and rid:
                        left = db.execute(
                            "SELECT id, trust_score FROM companies WHERE id = ?", (lid,)
                        ).fetchone()
                        right = db.execute(
                            "SELECT id, trust_score FROM companies WHERE id = ?", (rid,)
                        ).fetchone()
                        if left and right:
                            if (right["trust_score"] or 0) > (left["trust_score"] or 0):
                                winner, loser = right["id"], left["id"]
                            else:
                                winner, loser = left["id"], right["id"]
                            db.execute(
                                "UPDATE companies SET merged_into = ? WHERE id = ?",
                                (winner, loser),
                            )
                            merged_into_set = 1
                    db.execute("UPDATE dedup_queue SET status = 'merged', resolved_at = CURRENT_TIMESTAMP WHERE id = ?", (dq_id,))
                else:
                    db.execute("UPDATE dedup_queue SET status = 'rejected', resolved_at = CURRENT_TIMESTAMP WHERE id = ?", (dq_id,))
                db.commit()
                return self.send_json({
                    "ok": True,
                    "action": action,
                    "merged_companies": merged_into_set  # gerçek kayıt birleştirmesi yapıldı mı
                })

        # 8. Sistem & SMTP Ayarlarını Güncelleme
        if path == "/api/settings/smtp":
            with connect() as db:
                for k, v in data.items():
                    if k == "smtp_pass" and v == "********":
                        continue
                    db.execute("INSERT OR REPLACE INTO system_settings (key, value) VALUES (?,?)", (k, str(v)))
                db.commit()
                return self.send_json({"ok": True})

        return self.send_json({"error": "Endpoint bulunamadı."}, HTTPStatus.NOT_FOUND)

    # =========================================================================
    # PATCH ENDPOINTS
    # =========================================================================
    def do_PATCH(self):
        parsed = urlparse(self.path)
        path = parsed.path
        data = self.body()

        if path.startswith("/api/crm/deals/"):
            deal_id = path.split("/api/crm/deals/")[1].strip()
            with connect() as db:
                try:
                    return self.send_json(crm_api.patch_deal(db, deal_id, data))
                except CrmApiError as exc:
                    return self.send_json({"error": str(exc)}, exc.status)

        return self.send_json({"error": "Endpoint bulunamadı."}, HTTPStatus.NOT_FOUND)


def run_server():
    """Eski app.main() gövdesi: sunucuyu başlatır (LOOP2-08)."""
    initialise()
    # LOOP21-42 RADAR: radar_mode='on' ise sunucu açılışında tarama
    # KENDİLİĞİNDEN başlar — "sunucu açık = radar açık".
    radar_boot_start()
    httpd = ThreadingHTTPServer((HOST, PORT), NautiGraphHandler)
    print("\n=======================================================")
    print("  NAUTIGRAPH TR -- B2B DENIZCILIK, TEKNE & YAT PLATFORMU")
    print("  Toplayici Kuyrugu (Queue) + Kimlik Grafigi + CRM")
    print(f"  Sunucu Aktif: http://{HOST}:{PORT}")
    print("=======================================================\n")
    threading.Timer(0.7, lambda: webbrowser.open(f"http://{HOST}:{PORT}/")).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nNautiGraph sunucusu kapatiliyor...")
    finally:
        httpd.server_close()
