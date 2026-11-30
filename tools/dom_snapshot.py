"""
NautiGraph TR — DOM Snapshot Regresyon Aracı (LOOP3-10)
=======================================================
Playwright ile canlı panelin (127.0.0.1:8765) DOM anatomisini kaydeder:
  - document.title
  - tüm element id'leri (stabil yapı envanteri)
  - görünür sekme/buton etiketleri
  - konsol hataları
  - window.NG namespace durumu (state-lifting sahne kurulumu denetimi)

Kullanım:
    python tools/dom_snapshot.py --baseline     # anlık görüntüyü baseline olarak kaydet
    python tools/tab_refresh                    # (yardımcı: canlı sekmede yenile)

Refactor adımları arasında:  python tools/dom_snapshot.py  (fark varsa exit 1)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE_DIR = ROOT / "agents" / "baselines"
BASELINE_FILE = BASELINE_DIR / "dom_snapshot.json"
TARGET_URL = "http://127.0.0.1:8765/"


def capture(page) -> dict:
    # Kullanıcı akışını simüle etmeden, yükleme sonrası DOM anatomisini al
    page.goto(TARGET_URL, wait_until="networkidle", timeout=30000)
    page.wait_for_timeout(1500)  # async render otuşu

    return page.evaluate(
        """() => ({
            title: document.title,
            ids: Array.from(document.querySelectorAll('[id]')).map(e => e.id).sort(),
            ngNamespace: (window.NG && typeof window.NG === 'object')
                ? { version: window.NG.version || null, hasState: !!window.NG.state }
                : null,
            visibleTabs: Array.from(document.querySelectorAll('[id^="tab-"]')).map(e => e.id).sort(),
            modalCount: document.querySelectorAll('.fixed.inset-0').length,
        })"""
    )


def compare(baseline: dict, current: dict) -> list:
    problems = []
    if baseline.get("title") != current.get("title"):
        problems.append(f"Sayfa başlığı değişti: {baseline.get('title')!r} -> {current.get('title')!r}")
    b_ids, c_ids = set(baseline.get("ids", [])), set(current.get("ids", []))
    lost = sorted(b_ids - c_ids)
    gained = sorted(c_ids - b_ids)
    if lost:
        problems.append(f"DOM'dan kaybolan id'ler ({len(lost)}): {lost[:20]}")
    if gained:
        print(f"[SNAPSHOT INFO] Yeni id'ler ({len(gained)}): {gained[:20]}")
    b_tabs, c_tabs = set(baseline.get("visibleTabs", [])), set(current.get("visibleTabs", []))
    if b_tabs - c_tabs:
        problems.append(f"Kaybolan sekmeler: {sorted(b_tabs - c_tabs)}")
    # NG namespace yalnızca GELİŞEBİLİR (hasState true -> false kırılma sayılmaz)
    b_ng, c_ng = baseline.get("ngNamespace") or {}, current.get("ngNamespace") or {}
    if b_ng.get("hasState") and not c_ng.get("hasState"):
        problems.append("window.NG.state kayboldu (state-lifting geri adım)")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description="DOM snapshot baseline/compare")
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[SNAPSHOT FAIL] playwright kurulu değil: pip install playwright && playwright install chromium")
        return 1

    console_errors: list = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: console_errors.append(str(err)))
        snapshot = capture(page)
        browser.close()

    snapshot["console_errors"] = console_errors[:30]

    if args.baseline:
        BASELINE_DIR.mkdir(parents=True, exist_ok=True)
        BASELINE_FILE.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[SNAPSHOT BASELINE] {BASELINE_FILE}")
        print(f"  title: {snapshot['title']!r} | id sayısı: {len(snapshot['ids'])} | "
              f"sekme: {len(snapshot['visibleTabs'])} | konsol hatası: {len(console_errors)} | "
              f"NG: {snapshot['ngNamespace']}")
        return 0

    if not BASELINE_FILE.exists():
        print(f"[SNAPSHOT FAIL] baseline yok: {BASELINE_FILE} (--baseline ile oluştur)")
        return 1

    baseline = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    problems = compare(baseline, snapshot)
    if baseline.get("console_errors") == [] and snapshot["console_errors"]:
        # baseline temizken yeni hata = kırılma sinyali
        problems.append(f"Yeni konsol hataları: {snapshot['console_errors'][:5]}")

    if problems:
        for pr in problems:
            print(f"[SNAPSHOT FAIL] {pr}")
        print("[SNAPSHOT SONUÇ] DOM regresyonu — exit 1 (bilinçli UI değişikliği ise baseline yenile)")
        return 1

    print(f"[SNAPSHOT OK] id: {len(snapshot['ids'])} (baseline {len(baseline['ids'])}) | "
          f"konsol hatası: {len(snapshot['console_errors'])} | NG: {snapshot['ngNamespace']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
