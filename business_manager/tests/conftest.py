"""Paylaşımlı test fixture'ları: izole geçici SQLite DB (canlı DB'ye dokunmaz)."""
import shutil
import sqlite3
import tempfile
from pathlib import Path

import pytest

import database


@pytest.fixture
def isolated_db():
    """Geçici SQLite DB; database.DB_PATH yönlendirilir. pytest tmp_path kullanılmaz
    (bazı Windows ortamlarında pytest temp kökü kilitli olabiliyor)."""
    db_dir = Path(tempfile.mkdtemp(prefix="nautigraph_test_"))
    db_file = db_dir / "test_business.db"
    old_path = database.DB_PATH
    database.DB_PATH = db_file
    con = sqlite3.connect(db_file)
    con.executescript(database.SCHEMA_PATH.read_text(encoding="utf-8"))
    con.commit()
    con.close()
    yield db_file
    database.DB_PATH = old_path
    shutil.rmtree(db_dir, ignore_errors=True)
