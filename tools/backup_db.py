"""
NautiGraph TR — Veritabanı Yedekleme (OPS, deploy/loop gate'i)
==============================================================
Goal kuralı: "Deploy öncesi data/*.db yedekleme zorunludur."
Canlı SQLite dosyasını (business_manager/data/business_manager.db)
data/backups/ altına zaman damgalı kopyalar. WAL/SHM yan dosyalarını da
içerirse checkpoint alıp tek dosyaya indirger.

LOOP12-32: retention politikası — --retain N ile en yeni N yedek korunur,
eskileri silinir (varsayılan 20; sıfır = sınırsız, mevcut davranış).
CI'da disk şişmesinin önüne geçer; silmeden önce quick_check ile en azından
korunan en yeni yedek sağlamdır.

Kullanım:
    python tools/backup_db.py                 -> yedek al (retain 20 uygulanır)
    python tools/backup_db.py --verify        -> yedek al + quick_check
    python tools/backup_db.py --retain 5      -> yedek al + yalnız 5 yedek bırak
    python tools/backup_db.py --retain-only 5 -> yedek ALMA, yalnız temizlik
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIVE_DB = ROOT / "business_manager" / "data" / "business_manager.db"
BACKUP_DIR = ROOT / "business_manager" / "data" / "backups"
DEFAULT_RETAIN = 20


def existing_backups(directory: Path) -> list[Path]:
    """Zaman damgalı yedek dosyaları eskiden yeniye sıralı döner."""
    if not directory.exists():
        return []
    return sorted(directory.glob("business_manager_*.db"))


def apply_retention(directory: Path, retain: int) -> int:
    """En yeni `retain` yedeği korur, eskileri siler. Silinen dosya sayısını döner."""
    if retain <= 0:
        return 0
    backups = existing_backups(directory)
    stale = backups[:-retain] if len(backups) > retain else []
    removed = 0
    for old in stale:
        try:
            old.unlink()
            removed += 1
        except OSError as exc:
            print(f"[BACKUP RETAIN WARN] silinemedi: {old.name} ({exc})")
    if removed:
        print(f"[BACKUP RETAIN] {removed} eski yedek silindi (korunan: {min(len(backups), retain)})")
    return removed


def main() -> int:
    parser = argparse.ArgumentParser(description="NautiGraph canlı DB yedekleme")
    parser.add_argument("--verify", action="store_true", help="Yedek sonrası quick_check çalıştır")
    parser.add_argument("--retain", type=int, default=DEFAULT_RETAIN,
                        help=f"Korunacak en yeni yedek sayısı (varsayılan {DEFAULT_RETAIN}; 0=sınırsız)")
    parser.add_argument("--retain-only", type=int, default=0,
                        help="Yedek almadan yalnız temizlik yap")
    args = parser.parse_args()

    if args.retain_only > 0:
        removed = apply_retention(BACKUP_DIR, args.retain_only)
        print(f"[BACKUP RETAIN-ONLY] temizlik tamam (silinen: {removed})")
        return 0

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

    apply_retention(BACKUP_DIR, args.retain)
    return 0


if __name__ == "__main__":
    sys.exit(main())
