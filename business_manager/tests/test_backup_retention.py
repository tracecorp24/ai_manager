"""LOOP12-32: backup retention politikası birim testleri (izole geçici dizin)."""
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "tools")
from backup_db import apply_retention, existing_backups


def _make_backup_dir(n: int) -> Path:
    d = Path(tempfile.mkdtemp(prefix="retention_"))
    for i in range(n):
        p = d / f"business_manager_20261130_{i:06d}.db"
        con = sqlite3.connect(str(p))
        con.execute("CREATE TABLE t (x INTEGER)")
        con.commit()
        con.close()
    return d


class TestApplyRetention:

    def test_keeps_newest_n(self):
        d = _make_backup_dir(5)
        try:
            removed = apply_retention(d, 3)
            assert removed == 2
            left = [p.name for p in existing_backups(d)]
            assert len(left) == 3
            # en YENİ üçü kalmalı (dosya adı sıralaması = zaman sırası)
            assert "business_manager_20261130_000002.db" in left
            assert "business_manager_20261130_000004.db" in left
            assert "business_manager_20261130_000000.db" not in left
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_zero_retain_means_unlimited(self):
        d = _make_backup_dir(3)
        try:
            assert apply_retention(d, 0) == 0
            assert len(existing_backups(d)) == 3
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_under_limit_removes_nothing(self):
        d = _make_backup_dir(2)
        try:
            assert apply_retention(d, 10) == 0
            assert len(existing_backups(d)) == 2
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_exact_limit_removes_nothing(self):
        d = _make_backup_dir(4)
        try:
            assert apply_retention(d, 4) == 0
            assert len(existing_backups(d)) == 4
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_missing_directory_is_safe(self):
        d = Path(tempfile.mkdtemp(prefix="retention_empty_")) / "yok"
        try:
            assert apply_retention(d, 5) == 0
        finally:
            d.parent.rmdir() if d.parent.exists() else None
