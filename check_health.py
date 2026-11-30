"""
NautiGraph TR — Health Check (OPS ajanı, LOOP1-03)
==================================================
Çalışan sunucunun (http://127.0.0.1:8765) sağlık durumunu sorgular.

Kullanım:
    python check_health.py [--host 127.0.0.1] [--port 8765] [--timeout 5]

Exit kodları:
    0 = sunucu ayakta ve API yanıt veriyor
    1 = sunucu cevap vermiyor veya API hata döndürdü
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from typing import Any, Dict, List

PROBE_ENDPOINTS = [
    "/api/analytics/panel",
    "/api/health/dedup-queue",
]


def probe(url: str, timeout: float) -> Dict[str, Any]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return {"url": url, "status": resp.status, "ok": resp.status == 200, "body": body[:400]}
    except Exception as exc:  # noqa: BLE001 - health probe tüm hataları raporlar
        return {"url": url, "status": None, "ok": False, "error": str(exc)}


def main() -> int:
    parser = argparse.ArgumentParser(description="NautiGraph TR sunucu health check")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()

    results: List[Dict[str, Any]] = []
    for endpoint in PROBE_ENDPOINTS:
        url = f"http://{args.host}:{args.port}{endpoint}"
        r = probe(url, args.timeout)
        results.append(r)
        label = "OK" if r["ok"] else "FAIL"
        print(f"[HEALTH {label}] {endpoint} -> HTTP {r.get('status', 'no-response')}")

    healthy = all(r["ok"] for r in results)
    print(json.dumps({"healthy": healthy, "host": args.host, "port": args.port,
                      "checked": len(results)}, ensure_ascii=False))
    return 0 if healthy else 1


if __name__ == "__main__":
    sys.exit(main())
