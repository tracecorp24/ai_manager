"""
LOOP21-42 BULGU TESTİ: Windows cp1254 konsolunda emoji'li print worker
thread'ini DÜŞÜRÜYORDU (canlı radar smoke'ında yakalandı: workers_alive: 0).

Modül import'undaki stdout/stderr reconfigure(errors='replace') düzeltmesi,
katı kodlamalı bir akışta bile print'in exception fırlatmamasını garanti eder.
"""
import io
import sys

import pytest


class TestStdoutEncodingSafety:
    def test_reconfigure_mechanism_fixes_strict_console(self):
        """Modülün kullandığı mekanizma (reconfigure errors='replace')
        cp1254+strict konsolda emoji print'i exception'sız yapar."""
        strict_stream = io.TextIOWrapper(
            io.BytesIO(), encoding="cp1254", errors="strict", line_buffering=True
        )
        emoji = "\U0001F680"  # 🚀 — cp1254'te YOK
        with pytest.raises(UnicodeEncodeError):
            strict_stream.write(f"[PARALLEL WORKER 1] {emoji} test.")
            strict_stream.flush()
            strict_stream.getvalue()

        # Modülün düzeltmesi aynı mekanizma:
        strict_stream.reconfigure(errors="replace")
        strict_stream.write(f"[PARALLEL WORKER 1] {emoji} test.")  # exception YOK
        strict_stream.flush()

    def test_reconfigure_block_present_and_effective(self):
        """Kaynakta koruma bloğu var ve gerçek sys.stdout'a uygulanıyor."""
        import crawler_worker
        src = open(crawler_worker.__file__, encoding="utf-8").read()
        assert 'reconfigure(errors="replace")' in src

        # Gerçek akışta hata stratejisi 'replace' (veya backslashreplace
        # gibi toleranlı bir değer) olmalı — strict KALMAMALI
        strategy = getattr(sys.stdout, "errors", None)
        assert strategy in ("replace", "backslashreplace", "ignore", None) or \
            strategy != "strict", f"stdout hâlâ strict: {strategy}"
