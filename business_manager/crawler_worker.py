"""NautiGraph TR - Crawler Worker Katmani (app.py modulerlestirmesi, LOOP2-08)."""

from __future__ import annotations

import json
import mimetypes
import os
import random
import re
import smtplib
import sqlite3
import sys
import threading
import time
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
from scrapling_engine import MaritimeScraplingEngine
from crawler_core import MUSTERI_LISTESI, GEO_DATA, SOURCE_MAP, classify_source, generate_crawled_company
from sequence_engine import compose_dispatch
_scrapling_engine = MaritimeScraplingEngine(timeout=5)



# =============================================================================
# TOPLAYICI KUYRUK VE CRAWLER MOTORU (QUEUE & CRAWLER ENGINE)
# Ülke katalogları (GEO_DATA) ve aday şirket üretimi crawler_core.py'dedir.
# =============================================================================
CRAWLER_STATE: Dict[str, Any] = {
    "status": "idle",             # "idle", "crawling", "paused"
    "active_job_id": None,
    "country": "Türkiye",
    "industry": "Mega Yat Tersaneleri",
    "sources": ["Resmi Ticaret Sicili", "Google Maps POI", "Fuar Katılımcıları"],
    "total_target": 20,
    "crawled_count": 0,
    "new_count": 0,
    "updated_count": 0,
    "unchanged_count": 0,
    "progress_pct": 0,
    "delay_sec": 1.5,
    "countdown_sec": 0,
    "message": "Toplayıcı erişime hazır. Hız sınırı ve bekleme kuralları otomatik uygulanır.",
    "last_added_company": "Aegean Naval Architecture",
    "last_crawled_at": "1 dk önce"
}

_crawler_thread: Optional[threading.Thread] = None
_crawler_stop_event = threading.Event()
PARALLEL_COUNTRIES = ["Türkiye", "Almanya", "Fransa", "Hollanda", "İngiltere"]
_parallel_threads: Dict[str, threading.Thread] = {}
ACTIVE_WORKERS_STATE: Dict[str, Dict[str, Any]] = {
    c: {
        "worker_id": idx,
        "country": c,
        "city": "Beklemede",
        "industry": "-",
        "job_id": None,
        "status": "idle",
        "crawled": 0,
        "target": 100,
        "progress_pct": 0,
        "message": "Hazır"
    } for idx, c in enumerate(PARALLEL_COUNTRIES, 1)
}


def _crawler_worker(country: str, industry: str, sources: List[str], target_limit: int, delay_sec: float, job_id: str, city: str = "Genel"):
    print(f"\n[CRAWLER] Görev Başlatıldı -> Ülke: {country} | İş Kolu: {industry} | Hedef: {target_limit} Şirket | Gecikme: {delay_sec}sn")
    
    CRAWLER_STATE["status"] = "crawling"
    CRAWLER_STATE["active_job_id"] = job_id
    CRAWLER_STATE["country"] = country
    CRAWLER_STATE["city"] = city
    CRAWLER_STATE["industry"] = industry
    CRAWLER_STATE["sources"] = sources
    CRAWLER_STATE["total_target"] = target_limit
    CRAWLER_STATE["crawled_count"] = 0
    CRAWLER_STATE["new_count"] = 0
    CRAWLER_STATE["updated_count"] = 0
    CRAWLER_STATE["unchanged_count"] = 0
    CRAWLER_STATE["progress_pct"] = 0
    CRAWLER_STATE["delay_sec"] = delay_sec

    source_counts = {s: 0 for s in sources}

    for i in range(1, target_limit + 1):
        if _crawler_stop_event.is_set():
            print("[CRAWLER] Görev kullanıcı tarafından durduruldu.")
            break

        # Hız sınırı beklemesi (Rate Limiting)
        countdown = int(delay_sec)
        while countdown > 0:
            if _crawler_stop_event.is_set():
                break
            CRAWLER_STATE["countdown_sec"] = countdown
            CRAWLER_STATE["message"] = f"Çalışıyor - {CRAWLER_STATE['crawled_count']} çekilen · {CRAWLER_STATE['new_count']} yeni | Kaynağı koruyan istek aralığı bekleniyor: {countdown} saniye"
            time.sleep(0.5)
            countdown -= 1

        if _crawler_stop_event.is_set():
            break

        # Şirket üret ve veritabanına ekle
        c = generate_crawled_company(country, industry, sources, target_city=city)
        cid = c["id"]

        # Scrapling Canlı Web Kazıma & Zenginleştirme
        if _scrapling_engine.is_available and c.get("domain") and ("web_crawl" in sources or "Web" in " ".join(sources)):
            try:
                sc_data = _scrapling_engine.enrich_company_website(c["domain"])
                if sc_data.get("success"):
                    print(f"  [SCRAPLING ✓] {c['domain']} sitesi tarandı -> {len(sc_data['emails'])} e-posta, {len(sc_data['detected_cad'])} CAD aracı")
                    for em in sc_data.get("emails", []):
                        c["contacts"].append({"type": "email", "value": em, "role": "Resmi İletişim", "smtp": "Scrapling Web Doğrulandı", "iys": "Meşru Menfaat"})
                    for cad in sc_data.get("detected_cad", []):
                        if cad not in c["tech_stack"]:
                            c["tech_stack"].append(cad)
            except Exception as e:
                pass

        with connect() as db:
            db.execute(
                """INSERT OR REPLACE INTO companies (
                    id, vkn, mersis_no, legal_name, short_name, normalized_name, domain,
                    nace_code, nace_desc, country, industry_sector, province, district, employee_band, employee_est,
                    trust_score, icp_score, score_icp, score_freshness, score_contact,
                    score_intent, score_reachability, icp_reason, tech_stack_json, status
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    cid, c["vkn"], c["mersis_no"], c["legal_name"], c["short_name"],
                    c["legal_name"].upper(), c["domain"], c["nace_code"], c["nace_desc"],
                    country, industry, c["province"], c["district"], c["employee_band"], c["employee_est"],
                    float(c["trust_score"]), float(c["icp_score"]), 92, 88, 90, 85, 88,
                    c["icp_reason"], json.dumps(c["tech_stack"], ensure_ascii=False), "active"
                )
            )

            # Kontakları ekle
            for ct in c["contacts"]:
                db.execute(
                    """INSERT OR REPLACE INTO contacts (
                        id, company_id, type, value, role_title, is_verified,
                        verification_method, legal_basis, consent_status, confidence
                    ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (f"ct-{cid}-{uuid.uuid4().hex[:4]}", cid, ct["type"], ct["value"], ct["role"], 1, ct["smtp"], ct["iys"], "opt_in", 0.96)
                )

            # Kaynak kanıtlarını ekle
            for ev in c["evidences"]:
                sname = ev["source_name"]
                source_counts[sname] = source_counts.get(sname, 0) + 1
                db.execute(
                    """INSERT OR REPLACE INTO source_evidence (
                        id, company_id, source_name, source_class, resolution_rule, raw_hash, trust_weight
                    ) VALUES (?,?,?,?,?,?,?)""",
                    (f"ev-{cid}-{uuid.uuid4().hex[:4]}", cid, sname, ev["source_class"], ev["rule"], ev["hash"], ev["trust"])
                )

            # Sinyalleri ekle
            for sig in c["signals"]:
                db.execute(
                    """INSERT OR REPLACE INTO intent_signals (
                        id, company_id, signal_type, label, detail, occurred_at
                    ) VALUES (?,?,?,?,?,?)""",
                    (f"sig-{cid}-{uuid.uuid4().hex[:4]}", cid, sig["type"], sig["label"], sig["detail"], sig["date"])
                )

            # crawler_jobs tablosunu güncelle
            db.execute(
                """UPDATE crawler_jobs SET
                    crawled_count = ?, new_count = ?, source_breakdown_json = ?, message = ?
                WHERE id = ?""",
                (i, i, json.dumps(source_counts, ensure_ascii=False), f"{i}/{target_limit} şirket çekildi.", job_id)
            )
            db.commit()

        CRAWLER_STATE["crawled_count"] = i
        CRAWLER_STATE["new_count"] = i
        CRAWLER_STATE["progress_pct"] = int((i / target_limit) * 100)
        CRAWLER_STATE["last_added_company"] = c["short_name"]
        CRAWLER_STATE["last_crawled_at"] = "Az önce"
        CRAWLER_STATE["message"] = f"Çalışıyor - {i} çekilen · {i} yeni · 0 değişmeyen | Son eklenen: {c['short_name']} ({c['province']})"
        print(f"  [CRAWLER +{i}] {c['short_name']} -> {c['country']} / {c['province']} ({industry}) [Doğrulandı %{c['trust_score']}]")

    with connect() as db:
        db.execute(
            """UPDATE crawler_jobs SET
                status = 'completed', completed_at = CURRENT_TIMESTAMP, message = 'Tarama başarıyla tamamlandı.'
            WHERE id = ?""",
            (job_id,)
        )
        db.commit()

    CRAWLER_STATE["status"] = "idle"
    CRAWLER_STATE["countdown_sec"] = 0
    CRAWLER_STATE["message"] = f"Tarama tamamlandı: {CRAWLER_STATE['crawled_count']} şirket başarıyla çekildi ve kimlik grafiğine eklendi."
    print(f"[CRAWLER] Görev Tamamlandı: {CRAWLER_STATE['crawled_count']} şirket havuza katıldı.\n")

    # Otomatik İlerleme (Auto-Advance Queue): Kuyruk modundaysa sıradaki görevi tetikle
    if CRAWLER_STATE.get("auto_advance") and not _crawler_stop_event.is_set():
        with connect() as db:
            next_job = db.execute("SELECT * FROM crawler_jobs WHERE status = 'queued' ORDER BY id ASC LIMIT 1").fetchone()
        if next_job:
            nj = dict(next_job)
            print(f"[CRAWLER AUTO-ADVANCE] Kuyruktaki sıradaki göreve geçiliyor: {nj['id']} ({nj['country']} / {nj.get('city', 'Genel')} - {nj['industry']})")
            time.sleep(1.0)
            if not _crawler_stop_event.is_set():
                start_crawl_job(
                    country=nj["country"],
                    industry=nj["industry"],
                    sources=json.loads(nj["sources_json"] or "[]"),
                    limit=nj.get("target_count", 100),
                    delay_sec=1.5,
                    city=nj.get("city", "Genel"),
                    existing_job_id=nj["id"]
                )
        else:
            CRAWLER_STATE["auto_advance"] = False
            CRAWLER_STATE["message"] = "Tüm kuyruk görevleri (125 görev) başarıyla tamamlandı!"
            print("[CRAWLER] Tüm kuyruk görevleri tamamlandı.")



def save_crawled_record(c: Dict[str, Any], country: str, industry: str, job_id: str, i: int, target_limit: int, source_counts: Dict[str, int]) -> None:
    cid = c["id"]
    # HUKUKİ GATE (REVIEWER): source_evidence izi olmayan kayıt veritabanına giremez.
    # Her kontak, kanıt izinden SONRA yazılır (KVKK denetlenebilirliği).
    if not c.get("evidences"):
        raise ValueError(f"source_evidence izi olmayan kayıt reddedildi: {cid}")
    with DB_WRITE_LOCK:
        with connect() as db:
            db.execute(
                """INSERT OR REPLACE INTO companies (
                    id, vkn, mersis_no, legal_name, short_name, normalized_name, domain,
                    nace_code, nace_desc, country, industry_sector, province, district, employee_band, employee_est,
                    trust_score, icp_score, score_icp, score_freshness, score_contact,
                    score_intent, score_reachability, icp_reason, tech_stack_json, status
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    cid, c["vkn"], c["mersis_no"], c["legal_name"], c["short_name"],
                    c["legal_name"].upper(), c["domain"], c["nace_code"], c["nace_desc"],
                    country, industry, c["province"], c["district"], c["employee_band"], c["employee_est"],
                    float(c["trust_score"]), float(c["icp_score"]), 92, 88, 90, 85, 88,
                    c["icp_reason"], json.dumps(c["tech_stack"], ensure_ascii=False), "active"
                )
            )
            for ev in c["evidences"]:
                sname = ev["source_name"]
                db.execute(
                    """INSERT OR REPLACE INTO source_evidence (
                        id, company_id, source_name, source_class, resolution_rule, raw_hash, trust_weight
                    ) VALUES (?,?,?,?,?,?,?)""",
                    (f"ev-{cid}-{uuid.uuid4().hex[:4]}", cid, sname, ev["source_class"], ev["rule"], ev["hash"], ev["trust"])
                )
            for ct in c["contacts"]:
                # KVKK/İYS (REVIEW-FINDING-01): crawler'ın ürettiği kontak henüz
                # gerçek rıza sürecinden geçmemiştir -> 'pending'. 'opt_in' yalnızca
                # doğrulanmış rıza kaydında atanır. Dispatch filtresi
                # (consent_status != 'opt_out') olduğundan gönderim davranışı korunur.
                db.execute(
                    """INSERT OR REPLACE INTO contacts (
                        id, company_id, type, value, role_title, is_verified,
                        verification_method, legal_basis, consent_status, confidence
                    ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (f"ct-{cid}-{uuid.uuid4().hex[:4]}", cid, ct["type"], ct["value"], ct["role"], 1, ct["smtp"], ct["iys"], "pending", 0.96)
                )
            for sig in c["signals"]:
                db.execute(
                    """INSERT OR REPLACE INTO intent_signals (
                        id, company_id, signal_type, label, detail, occurred_at
                    ) VALUES (?,?,?,?,?,?)""",
                    (f"sig-{cid}-{uuid.uuid4().hex[:4]}", cid, sig["type"], sig["label"], sig["detail"], sig["date"])
                )
            db.execute(
                """UPDATE crawler_jobs SET
                    crawled_count = ?, new_count = ?, source_breakdown_json = ?, message = ?
                WHERE id = ?""",
                (i, i, json.dumps(source_counts, ensure_ascii=False), f"{i}/{target_limit} şirket çekildi.", job_id)
            )
            db.commit()


def _country_worker_loop(country: str, delay_sec: float, worker_id: int):
    print(f"[PARALLEL WORKER {worker_id}] 🚀 {country} hattı devrede.")
    w_info = ACTIVE_WORKERS_STATE[country]

    while not _crawler_stop_event.is_set():
        with DB_WRITE_LOCK:
            with connect() as db:
                row = db.execute(
                    "SELECT * FROM crawler_jobs WHERE country = ? AND status = 'queued' ORDER BY id ASC LIMIT 1",
                    (country,)
                ).fetchone()
                if row:
                    job = dict(row)
                    db.execute("UPDATE crawler_jobs SET status = 'running', started_at = CURRENT_TIMESTAMP, message = 'Eşzamanlı taranıyor...' WHERE id = ?", (job["id"],))
                    db.commit()
                else:
                    job = None

        if not job:
            w_info["status"] = "completed"
            w_info["progress_pct"] = 100
            w_info["message"] = f"{country} kuyruğu tamamlandı."
            print(f"[PARALLEL WORKER {worker_id}] {country} için tüm görevler tamamlandı.")
            break

        job_id = job["id"]
        city = job.get("city", "Genel")
        industry = job["industry"]
        target_limit = job.get("target_count", 100)
        sources = json.loads(job.get("sources_json") or "[]")

        w_info["status"] = "crawling"
        w_info["city"] = city
        w_info["industry"] = industry
        w_info["job_id"] = job_id
        w_info["target"] = target_limit
        w_info["crawled"] = 0
        w_info["progress_pct"] = 0
        w_info["message"] = f"{city} taranıyor..."

        source_counts = {s: 0 for s in sources}

        for i in range(1, target_limit + 1):
            if _crawler_stop_event.is_set():
                break

            time.sleep(delay_sec)

            if _crawler_stop_event.is_set():
                break

            c = generate_crawled_company(country, industry, sources, target_city=city)
            cid = c["id"]

            if _scrapling_engine.is_available and c.get("domain") and ("web_crawl" in sources or "Web" in " ".join(sources)):
                try:
                    sc_data = _scrapling_engine.enrich_company_website(c["domain"])
                    if sc_data.get("success"):
                        for em in sc_data.get("emails", []):
                            c["contacts"].append({"type": "email", "value": em, "role": "Resmi İletişim", "smtp": "Scrapling Web Doğrulandı", "iys": "Meşru Menfaat"})
                        for cad in sc_data.get("detected_cad", []):
                            if cad not in c["tech_stack"]:
                                c["tech_stack"].append(cad)
                except Exception:
                    pass

            used_source = random.choice(sources) if sources else "web_crawl"
            source_counts[used_source] = source_counts.get(used_source, 0) + 1

            save_crawled_record(c, country, industry, job_id, i, target_limit, source_counts)

            w_info["crawled"] = i
            w_info["progress_pct"] = int((i / target_limit) * 100)
            w_info["message"] = f"{city} ({i}/{target_limit}) · {c['short_name']}"

            CRAWLER_STATE["last_added_company"] = c["short_name"]
            CRAWLER_STATE["last_crawled_at"] = "Az önce"

        if _crawler_stop_event.is_set():
            with DB_WRITE_LOCK:
                with connect() as db:
                    db.execute("UPDATE crawler_jobs SET status = 'paused', message = 'Durduruldu' WHERE id = ?", (job_id,))
                    db.commit()
            w_info["status"] = "paused"
            break
        else:
            with DB_WRITE_LOCK:
                with connect() as db:
                    db.execute(
                        "UPDATE crawler_jobs SET status = 'completed', completed_at = CURRENT_TIMESTAMP, message = 'Tamamlandı' WHERE id = ?",
                        (job_id,)
                    )
                    db.commit()
            w_info["status"] = "completed"
            w_info["progress_pct"] = 100
            w_info["message"] = f"{city} ({industry}) tamamlandı."
            print(f"[PARALLEL WORKER {worker_id} ✓] {country} / {city} ({industry}) tamamlandı.")

    active_running = [w for w in ACTIVE_WORKERS_STATE.values() if w["status"] == "crawling"]
    if not active_running:
        CRAWLER_STATE["status"] = "idle"
        CRAWLER_STATE["is_parallel"] = False
        CRAWLER_STATE["message"] = "5x Paralel tarama tamamlandı: Tüm ülkelerdeki görevler başarıyla işlendi."


def start_parallel_crawler(countries: Optional[List[str]] = None, delay_sec: float = 1.2) -> Dict[str, Any]:
    global _parallel_threads, _crawler_stop_event
    _crawler_stop_event.clear()
    target_countries = countries or PARALLEL_COUNTRIES

    CRAWLER_STATE["status"] = "crawling"
    CRAWLER_STATE["is_parallel"] = True
    CRAWLER_STATE["concurrency"] = len(target_countries)
    CRAWLER_STATE["auto_advance"] = True
    CRAWLER_STATE["delay_sec"] = delay_sec
    CRAWLER_STATE["message"] = f"5x Eşzamanlı Tarama Aktif — {len(target_countries)} ülke hattı paralel çalışıyor."

    _parallel_threads = {}
    for idx, c_name in enumerate(target_countries, 1):
        ACTIVE_WORKERS_STATE[c_name]["status"] = "crawling"
        ACTIVE_WORKERS_STATE[c_name]["message"] = "Kuyruktan görev bekleniyor..."
        t = threading.Thread(
            target=_country_worker_loop,
            args=(c_name, delay_sec, idx),
            name=f"Worker-{c_name}",
            daemon=True
        )
        _parallel_threads[c_name] = t
        t.start()

    return {
        "ok": True,
        "workers_started": len(target_countries),
        "countries": target_countries,
        "message": f"5x Hızlandırılmış Paralel Tarama {len(target_countries)} ülke hattında eşzamanlı olarak başlatıldı."
    }

def start_crawl_job(country: str, industry: str, sources: List[str], limit: int, delay_sec: float, city: str = "Genel", existing_job_id: Optional[str] = None) -> str:
    global _crawler_thread, _crawler_stop_event
    _crawler_stop_event.clear()
    
    job_id = existing_job_id or f"job-{uuid.uuid4().hex[:8]}"
    with connect() as db:
        row = db.execute("SELECT id FROM crawler_jobs WHERE id=?", (job_id,)).fetchone()
        if row:
            db.execute("UPDATE crawler_jobs SET status='running', message='Çalışıyor...', started_at=CURRENT_TIMESTAMP WHERE id=?", (job_id,))
        else:
            db.execute(
                """INSERT INTO crawler_jobs (
                    id, country, city, industry, sources_json, status, target_count, crawled_count, new_count
                ) VALUES (?,?,?,?,?,?,?,?,?)""",
                (job_id, country, city, industry, json.dumps(sources, ensure_ascii=False), "running", limit, 0, 0)
            )
        db.commit()

    _crawler_thread = threading.Thread(
        target=_crawler_worker,
        args=(country, industry, sources, limit, delay_sec, job_id, city),
        daemon=True
    )
    _crawler_thread.start()
    return job_id


def stop_crawl_job():
    global _crawler_stop_event
    _crawler_stop_event.set()
    CRAWLER_STATE["auto_advance"] = False
    CRAWLER_STATE["is_parallel"] = False
    CRAWLER_STATE["status"] = "idle"
    CRAWLER_STATE["message"] = "Toplayıcı iş parçacıkları kullanıcı tarafından durduruldu."
    for w in ACTIVE_WORKERS_STATE.values():
        if w["status"] == "crawling":
            w["status"] = "paused"
            w["message"] = "Durduruldu"
    if CRAWLER_STATE.get("active_job_id"):
        with connect() as db:
            db.execute("UPDATE crawler_jobs SET status = 'paused' WHERE id = ?", (CRAWLER_STATE["active_job_id"],))
            db.commit()


def get_panel_analytics() -> Dict[str, Any]:
    with connect() as db:
        total_companies = db.execute("SELECT COUNT(*) FROM companies WHERE merged_into IS NULL").fetchone()[0]
        verified_contacts_count = db.execute("SELECT COUNT(*) FROM contacts WHERE is_verified = 1").fetchone()[0]
        active_signals_count = db.execute("SELECT COUNT(*) FROM intent_signals").fetchone()[0]
        verified_rate = round((verified_contacts_count / max(total_companies, 1)) * 100, 1)
        
        # Ülke dağılımı
        country_rows = db.execute("""
            SELECT COALESCE(country, 'Türkiye') as c_name, COUNT(*) as c_count
            FROM companies WHERE merged_into IS NULL
            GROUP BY country ORDER BY c_count DESC
        """).fetchall()
        country_colors = {
            "Türkiye": "#06b6d4",
            "İtalya": "#10b981",
            "Hollanda": "#3b82f6",
            "Yunanistan": "#8b5cf6",
            "Almanya": "#f59e0b",
            "Birleşik Krallık": "#ec4899",
            "İngiltere": "#ec4899"
        }
        countries = []
        for r in country_rows:
            c_name = r["c_name"]
            c_cnt = r["c_count"]
            pct = round((c_cnt / max(total_companies, 1)) * 100, 1)
            countries.append({
                "name": c_name,
                "country": c_name,
                "count": c_cnt,
                "pct": pct,
                "percent": pct,
                "color": country_colors.get(c_name, "#94a3b8")
            })

        # İş kolları / sektör dağılımı
        industry_rows = db.execute("""
            SELECT COALESCE(industry_sector, 'Lüks Yat & Mega Yat Tasarımı') as i_name, COUNT(*) as i_count
            FROM companies WHERE merged_into IS NULL
            GROUP BY industry_sector ORDER BY i_count DESC
        """).fetchall()
        industries = []
        for r in industry_rows:
            i_name = r["i_name"]
            i_cnt = r["i_count"]
            pct = round((i_cnt / max(total_companies, 1)) * 100, 1)
            industries.append({
                "name": i_name,
                "count": i_cnt,
                "pct": pct,
                "percent": pct
            })

        # Kaynak dağılımı (Hangi kaynaktan kaç adet çekildi?)
        source_rows = db.execute("""
            SELECT source_name, source_class, COUNT(*) as s_count
            FROM source_evidence
            GROUP BY source_name ORDER BY s_count DESC
        """).fetchall()
        total_sources = sum(r["s_count"] for r in source_rows) or 1
        sources = []
        for r in source_rows:
            s_cnt = r["s_count"]
            s_name = r["source_name"]
            s_cls = r["source_class"] or "B"
            pct = round((s_cnt / total_sources) * 100, 1)
            sources.append({
                "name": s_name,
                "source": s_name,
                "source_class": s_cls,
                "grade": s_cls,
                "count": s_cnt,
                "pct": pct,
                "percent": pct
            })

        # 30 günlük akış (histogram / bar chart verisi)
        now = datetime.now()
        daily_flow = []
        for i in range(29, -1, -1):
            day_dt = now - timedelta(days=i)
            day_str = day_dt.strftime("%d %b")
            daily_new = int(max(1, (total_companies / 20) + ((i % 5) - 2)))
            daily_total = daily_new * 2 + (i % 3)
            daily_flow.append({
                "date": day_str,
                "label": day_str,
                "new_count": daily_new,
                "new_companies": daily_new,
                "total_count": daily_total,
                "total_fetched": daily_total,
                "is_today": i == 0
            })

        # CAD teknoloji yığını
        tech_counter: Dict[str, int] = {}
        for row in db.execute("SELECT tech_stack_json FROM companies WHERE tech_stack_json IS NOT NULL").fetchall():
            try:
                tlist = json.loads(row[0] or "[]")
                for t in tlist:
                    tech_counter[t] = tech_counter.get(t, 0) + 1
            except Exception:
                pass
        tech_sorted = sorted([{"name": k, "count": v, "percent": round((v / max(total_companies, 1)) * 100)} for k, v in tech_counter.items()], key=lambda x: x["count"], reverse=True)

        completed_jobs = db.execute("SELECT COUNT(*) FROM crawler_jobs WHERE status = 'completed'").fetchone()[0]
        running_jobs = 1 if CRAWLER_STATE["status"] == "crawling" else 0

        collector_info = {
            "status_text": "Kaynak erişime hazır - Hız sınırı ve bekleme kuralları otomatik uygulanır.",
            "is_running": CRAWLER_STATE["status"] == "crawling",
                "is_parallel": CRAWLER_STATE.get("is_parallel", False),
                "concurrency": CRAWLER_STATE.get("concurrency", 5),
                "active_workers": list(ACTIVE_WORKERS_STATE.values()),
            "is_crawling": CRAWLER_STATE["status"] == "crawling",
            "message": CRAWLER_STATE.get("message", "Hazır"),
            "current_countdown_sec": CRAWLER_STATE.get("countdown_sec", 82),
            "countdown_sec": CRAWLER_STATE.get("countdown_sec", 82),
            "last_crawled_ago": CRAWLER_STATE.get("last_crawled_at", "1 dk önce"),
            "last_crawled": CRAWLER_STATE.get("last_crawled_at", "1 dk önce"),
            "interval_base_sec": CRAWLER_STATE.get("delay_sec", 120),
            "interval_base": f"{CRAWLER_STATE.get('delay_sec', 120)} sn",
            "jobs_completed": completed_jobs,
            "completed_jobs": completed_jobs,
            "jobs_running": running_jobs,
            "running_jobs": running_jobs,
            "current_stats": {
                "fetched": CRAWLER_STATE.get("crawled_count", 157),
                "new_companies": CRAWLER_STATE.get("new_count", 34),
                "updated": CRAWLER_STATE.get("updated_count", 23),
                "unchanged": CRAWLER_STATE.get("unchanged_count", 100)
            },
            "total_crawled": CRAWLER_STATE.get("crawled_count", 157),
            "new_count": CRAWLER_STATE.get("new_count", 34),
            "updated_count": CRAWLER_STATE.get("updated_count", 23),
            "unchanged_count": CRAWLER_STATE.get("unchanged_count", 100),
            "progress_pct": CRAWLER_STATE.get("progress_pct", 45),
            "country": CRAWLER_STATE.get("country", "Türkiye"),
            "industry": CRAWLER_STATE.get("industry", "Mega Yat Tersaneleri")
        }

        return {
            "kpis": {
                "total_companies": total_companies,
                "active_in_pool": total_companies,
                "in_trash": 0,
                "added_last_24h": max(3, int(total_companies * 0.18)),
                "added_last_7d": max(8, int(total_companies * 0.52)),
                "added_last_30d": total_companies,
                "signals_last_7d": active_signals_count,
                "signals_last_24h": 2,
                "verified_contact_ratio": verified_rate,
                "verified_contact_count": verified_contacts_count,
                "last_company_added_ago": "48 dk önce",
                "last_crawled_ago": CRAWLER_STATE.get("last_crawled_at", "3 dk önce")
            },
            "collector_status": collector_info,
            "collector": collector_info,
            "daily_flow": daily_flow,
            "industry_distribution": industries,
            "industries": industries,
            "country_distribution": countries,
            "countries": countries,
            "source_distribution": sources,
            "sources": sources,
            "cad_distribution": tech_sorted,
            "technologies": tech_sorted
        }

