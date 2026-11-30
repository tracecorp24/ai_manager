"""
NautiGraph TR — Veritabanı Yedekleme (OPS, deploy/loop gate'i)
==============================================================
Goal kuralı: "Deploy öncesi data/*.db yedekleme zorunludur."
Canlı SQLite dosyasını (business_manager/data/business_manager.db)
data/backups/ altına zaman damgalı kopyalar. WAL/SHM yan dosyalarını da
içerirse checkpoint alıp tek dosyaya indirger.

Kullanım:
    python tools/backup_db.py            -> yedek al
    python tools/backup_db.py --verify   -> yedek al + bütünlük kontrolü (PRAGMA quick_check)
"""
from __future__ import annotations

import argparse
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIVE_DB = ROOT / "business_manager" / "data" / "business_manager.db"
BACKUP_DIR = ROOT / "business_manager" / "data" / "backups"


def main() -> int:
    parser = argparse.ArgumentParser(description="NautiGraph canlı DB yedekleme")
    parser.add_argument("--verify", action="store_true", help="Yedek sonrası quick_check çalıştır")
    args = parser.parse_args()

    if not LIVE_DB.exists():
        print(f"[BACKUP SKIP] Canlı DB bulunamadı (CI ortamı olabilir): {LIVE_DB}")
        return 0

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = BACKUP_DIR / f"business_manager_{stamp}.db"

    # WAL modunda güvenli kopya: sqlite backup API'si tutarlı anlık görüntü alır
    src = sqlite3.connect(str(LIVE_DB))
    dst = sqlite3.connect(str(target))
    src.backup(dst)
    dst.commit()
    dst.close()
    src.close()

    size_kb = target.stat().st_size / 1024
    print(f"[BACKUP OK] {target.name} ({size_kb:.1f} KB)")

    if args.verify:
        con = sqlite3.connect(str(target))
        result = con.execute("PRAGMA quick_check").fetchone()[0]
        con.close()
        if result != "ok":
            print(f"[BACKUP FAIL] quick_check: {result}")
            return 1
        print("[BACKUP VERIFY] quick_check: ok")

    return 0


if __name__ == "__main__":
    sys.exit(main())
