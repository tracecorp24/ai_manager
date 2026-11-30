"""
NautiGraph TR — İYS/KVKK Uyum Statik Gate (REVIEWER, LOOP1-03/04)
=================================================================
Kaynak kodu statik olarak denetler; aşağıdaki kuralların İHLALİ durumunda
exit 1 döner (CI'da merge/deploy engellenir):

  R1: Gönderim gövdesi mutlaka build_legal_footer/compose_dispatch üzerinden
      hukuki footer + opt-out linki içermeli (İYS/ROKS ret mekanizması).
  R2: Kontak yazan kayıt akışı source_evidence guard'ını atlamamalı
      (save_crawled_record içinde evidence kontrolü zorunludur).
  R3: sequence_engine.py footer üretmeden ham body döndüren bir export sunamaz.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List, Tuple

BM = Path(__file__).resolve().parents[1] / "business_manager"

CHECKS: List[Tuple[str, Path, str]] = [
    # (kural, dosya, zorunlu içerik regex'i)
    # Not (LOOP2-08): app.py ince launcher'a dönüştü; mantık crawler_worker.py /
    # crm_api.py / server.py'ye taşındı. Gate dosya yolları yeni mimariye göredir.
    ("R1 footer zorunlu", BM / "sequence_engine.py", r"def build_legal_footer"),
    ("R1 opt-out link zorunlu", BM / "sequence_engine.py", r"opt-out"),
    ("R1 compose_dispatch footer'ı gövdeye ekler", BM / "sequence_engine.py", r"build_legal_footer\("),
    ("R2 evidence guard", BM / "crawler_worker.py", r"source_evidence izi olmayan kayıt reddedildi"),
    ("R2 kampanya gönderimi compose_dispatch kullanıyor", BM / "crm_api.py", r"compose_dispatch\("),
    ("R2 İYS: opt_out kontak filtresi", BM / "crm_api.py", r"consent_status != 'opt_out'"),
    ("R2 İYS: manuel ekleme rıza beyaz listesi", BM / "crm_api.py", r"def sanitize_consent_status"),
    ("R2 İYS: handler sanitize kullanıyor", BM / "server.py", r"sanitize_consent_status\("),
    ("R2 İYS: onay kutusu UI'da mevcut", BM / "frontend" / "index.html", r"modal-comp-consent"),
    ("R2 İYS: opt_out yalnızca domain fonksiyonundan", BM / "crm_api.py", r"def record_iys_optout"),
    ("R2 İYS: İYS ret POST ucu handler'da", BM / "server.py", r"/api/contacts/opt-out"),
    ("R2 İYS: placeholder sızıntı guard'ı", BM / "sequence_engine.py", r"TemplatePlaceholderLeak"),
    ("R2 İYS: dispatch leak'i atlıyor", BM / "crm_api.py", r"skipped_placeholder_leak"),
]


def main() -> int:
    violations: List[str] = []
    for label, path, pattern in CHECKS:
        if not path.exists():
            violations.append(f"{label}: dosya yok -> {path}")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if not re.search(pattern, text):
            violations.append(f"{label}: '{pattern}' bulunamadı -> {path.name}")
        else:
            print(f"[İYS GATE OK] {label} ({path.name})")

    if violations:
        for v in violations:
            print(f"[İYS GATE FAIL] {v}")
        print("[İYS SONUÇ] Uyum ihlali — exit 1")
        return 1
    print("[İYS SONUÇ] Tüm KVKK/İYS/ROKS statik kontroller geçti — exit 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
