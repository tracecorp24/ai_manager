"""
NautiGraph TR — app.js Sembol Envanteri (LOOP3-10 regresyon baseline'ı)
=======================================================================
app.js tek 3580 satırlık async IIFE olduğu için (LOOP2-06 kanıtlı blokaj)
kademeli state-lifting refactor'unun güvenlik ağı budur:

  - IIFE içindeki tüm fonksiyon bildirimlerini ve üst-seviye state
    değişkenlerini çıkarır.
  - `--baseline` ile anlık envanteri agents/baselines/ altına yazar.
  - baseline'sız koşuda mevcut kodu baseline ile karşılaştırır; fark varsa
    exit 1 döner (refactor adımı sembol kaybettirdi/kazandırdı demektir →
    bilinçliyse baseline yenilenir).

Kullanım:
    python tools/appjs_symbol_inventory.py --baseline   # baseline'ı güncelle
    python tools/appjs_symbol_inventory.py              # drift kontrolü
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_JS = ROOT / "business_manager" / "frontend" / "app.js"
BASELINE_DIR = ROOT / "agents" / "baselines"
BASELINE_FILE = BASELINE_DIR / "app_js_symbols.json"

FUNC_RE = re.compile(r"^\s{0,8}(?:async\s+)?function\s+([A-Za-z_$][\w$]*)")
CONST_LET_RE = re.compile(r"^\s{0,8}(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=")


def inventory(text: str) -> dict:
    functions, variables = [], []
    for line in text.splitlines():
        m = FUNC_RE.match(line)
        if m:
            functions.append(m.group(1))
        m = CONST_LET_RE.match(line)
        if m:
            variables.append(m.group(1))
    return {
        "functions": sorted(set(functions)),
        "variables": sorted(set(variables)),
        "function_count": len(functions),
        "variable_count": len(variables),
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
        "line_count": len(text.splitlines()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="app.js sembol envanteri")
    parser.add_argument("--baseline", action="store_true", help="Baseline'ı güncelle")
    args = parser.parse_args()

    text = APP_JS.read_text(encoding="utf-8")
    current = inventory(text)

    if args.baseline:
        BASELINE_DIR.mkdir(parents=True, exist_ok=True)
        BASELINE_FILE.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[BASELINE] kaydedildi: {BASELINE_FILE}")
        print(f"  fonksiyon: {current['function_count']} | değişken: {current['variable_count']} | satır: {current['line_count']}")
        return 0

    if not BASELINE_FILE.exists():
        print(f"[INVENTORY FAIL] baseline yok: {BASELINE_FILE} (--baseline ile oluştur)")
        return 1

    baseline = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    problems = []

    lost_funcs = sorted(set(baseline["functions"]) - set(current["functions"]))
    gained_funcs = sorted(set(current["functions"]) - set(baseline["functions"]))
    lost_vars = sorted(set(baseline["variables"]) - set(current["variables"]))
    gained_vars = sorted(set(current["variables"]) - set(baseline["variables"]))

    if lost_funcs:
        problems.append(f"Kaybedilen fonksiyonlar: {lost_funcs}")
    if lost_vars:
        problems.append(f"Kaybedilen değişkenler: {lost_vars}")
    if gained_funcs:
        print(f"[INVENTORY INFO] Yeni fonksiyonlar: {gained_funcs}")
    if gained_vars:
        print(f"[INVENTORY INFO] Yeni değişkenler: {gained_vars}")

    if problems:
        for p in problems:
            print(f"[INVENTORY FAIL] {p}")
        print("[INVENTORY SONUÇ] Sembol kaybı tespit edildi — exit 1 (bilinçliyse baseline yenile)")
        return 1

    print(f"[INVENTORY OK] fonksiyon: {current['function_count']} | değişken: {current['variable_count']} "
          f"| yeni fonksiyon: {len(gained_funcs)} | sha256: {current['sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
