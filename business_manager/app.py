"""NautiGraph TR - Giris Noktasi (Launcher).

LOOP2-08 modulerlestirmesi sonrasi app.py artik ince bir giris noktasidir:
  - crawler_worker.py   : crawler state, is parcilari, kayit yazimi
  - entity_resolution.py: deterministik tekillestirme (pure)
  - crawler_core.py     : ulke kataloglari + aday sirket uretimi (pure)
  - sequence_engine.py  : e-posta sablon motoru (pure)
  - server.py           : HTTP handler + sunucu baslatma
  - crm_api.py          : CRM/liste/kampanya endpoint router'i

Geriye donuk uyumluluk: eski `import app` tuketicileri ayni isimleri gorecek
sekilde crawler_worker sembolleri yeniden export edilir.
"""

from __future__ import annotations

from crawler_worker import (  # noqa: F401 - geriye donuk uyumluluk re-export
    CRAWLER_STATE,
    ACTIVE_WORKERS_STATE,
    MUSTERI_LISTESI,
    GEO_DATA,
    SOURCE_MAP,
    classify_source,
    generate_crawled_company,
    save_crawled_record,
    start_parallel_crawler,
    start_crawl_job,
    stop_crawl_job,
    get_panel_analytics,
    connect,
    initialise,
    rows,
    row_to_dict,
)


def main():
    """Sunucuyu baslatir; HTTP katmani server.py'dedir."""
    from server import run_server  # lazy import - dairesel bagimlilik onleme
    run_server()


if __name__ == "__main__":
    main()
