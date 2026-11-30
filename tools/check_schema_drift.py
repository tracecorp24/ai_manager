"""
NautiGraph TR — Şema Drift Kontrolü (OPS, LOOP1-03)
===================================================
Üç gerçeklik kaynağını karşılaştırır:
  1. business_manager/schema.sql (SQLite omurga)
  2. business_manager/data/business_manager.db (canlı DB — VARSA, salt-okunur bağlanır)
  3. business_manager/supabase/migrations/*.sql (Postgres tarafı, tablo adları regex ile çıkarılır)

Kural: canlı DB'de olup schema.sql'de olmayan tablo = DRIFT (exit 1).
CI'da canlı DB yoksa yalnızca 1↔3 karşılaştırması yapılır.
"""
from __future__ import annotations

import re
import sqlite3
import sys
import tempfile
from pathlib import Path
from typing import List, Set

ROOT = Path(__file__).resolve().parents[1]
BM = ROOT / "business_manager"
SCHEMA_SQL = BM / "schema.sql"
LIVE_DB = BM / "data" / "business_manager.db"
MIGRATIONS_DIR = BM / "supabase" / "migrations"

CREATE_TABLE_RE = re.compile(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"\[]?(\w+)[`\"\]]?", re.IGNORECASE)


def tables_from_sql_files(paths: List[Path]) -> Set[str]:
    tables: Set[str] = set()
    for p in paths:
        text = p.read_text(encoding="utf-8", errors="replace")
        tables |= {m.group(1).lower() for m in CREATE_TABLE_RE.finditer(text)}
    return tables


def tables_from_sqlite(db_path: Path) -> Set[str]:
    # Salt-okunur URI modu: canlı veriye yanlışlıkla yazılamaz
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        rows = con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
        return {r[0].lower() for r in rows}
    finally:
        con.close()


def tables_from_schema_executed() -> Set[str]:
    """schema.sql'i geçici bellek DB'sinde çalıştırıp oluşan tabloları döndürür."""
    con = sqlite3.connect(":memory:")
    try:
        con.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))
        rows = con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
        return {r[0].lower() for r in rows}
    finally:
        con.close()


def main() -> int:
    if not SCHEMA_SQL.exists():
        print(f"[DRIFT FAIL] schema.sql bulunamadı: {SCHEMA_SQL}")
        return 1

    declared = tables_from_schema_executed()
    print(f"[DRIFT] schema.sql tanımladığı tablolar ({len(declared)}): {', '.join(sorted(declared))}")

    problems: List[str] = []

    if MIGRATIONS_DIR.exists():
        mig_tables = tables_from_sql_files(sorted(MIGRATIONS_DIR.glob("*.sql")))
        print(f"[DRIFT] supabase/migrations tabloları ({len(mig_tables)}): {', '.join(sorted(mig_tables))}")
        # Bilinen legacy (eski 'AI Manager' uygulaması + Supabase auth çekirdeği) tablolar:
        # LOOP2-07 sonrası bunlar dışında her iki yönde de tam kapsama aranır.
        legacy_tables = {"users", "sessions", "profiles", "job_postings", "opportunities"}

        common_in_migration_only = mig_tables - declared - legacy_tables
        if common_in_migration_only:
            problems.append(f"Migrations'da olup schema.sql'de olmayan tablolar: {sorted(common_in_migration_only)}")

        # Tek gerçeklik denetimi (LOOP2-07): schema.sql'de tanımlı HER tablo,
        # Supabase migration'larında da bulunmak zorundadır.
        missing_in_supabase = declared - mig_tables
        if missing_in_supabase:
            problems.append(f"schema.sql'de olup Supabase migration'larında EKSİK tablolar: {sorted(missing_in_supabase)}")

    if LIVE_DB.exists():
        live = tables_from_sqlite(LIVE_DB)
        print(f"[DRIFT] Canlı DB tabloları ({len(live)})")
        drift_live = live - declared
        if drift_live:
            problems.append(f"Canlı DB'de olup schema.sql'de TANIMLANMAYAN tablolar (migration gerektirir): {sorted(drift_live)}")

    for problem in problems:
        print(f"[DRIFT FAIL] {problem}")

    if problems:
        print("[DRIFT SONUÇ] ŞİMA DRİFT TESPİT EDİLDİ — exit 1")
        return 1
    print("[DRIFT SONUÇ] Tutarsızlık yok — exit 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
