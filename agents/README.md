# Ajan Ekibi — NautiGraph TR / Business Manager

5 ajanlı döngüsel (loop) geliştirme modeli. Goal: `../AGENTS_GOAL.md`. Spec: `../scrape_plani.md`.

## Roller ve Sorumluluk Alanları (dosya sahipliği)

| Ajan | Rol | Sahip Olduğu Dosyalar |
|---|---|---|
| ARCHITECT | Planlama, görev kartı üretimi, eskalasyon kararı | `agents/tasks.json`, `agents/loop_log.md` |
| CODER | Kod yazımı + eşlik eden testler | `business_manager/app.py`, `business_manager/entity_resolution.py`, `business_manager/crawler_core.py`, `business_manager/sequence_engine.py` |
| TESTER | Test altyapısı, fixture yönetimi, smoke testleri | `business_manager/tests/**`, `agents/fixtures/**` |
| REVIEWER | Teknik + hukuki gate (KVKK md. 5/2-f, İYS/ROKS, source_evidence) | `tools/check_iys_compliance.py`, `business_manager/supabase/migrations/*` |
| OPS | Deploy, health check, CI, gözlem geri beslemesi | `check_health.py`, `.github/workflows/tests.yml`, `tools/check_schema_drift.py` |

## Döngü

```
BACKLOG (ARCHITECT) → CODER → TESTER → REVIEWER
                              ▲            │
                              └── revizyon ┘  (max 3 tur, sonra ARCHITECT'e eskalasyon)
                                            ▼ geçti
                                           OPS → gözlem bulguları → yeni backlog kartı
```

## Kart Durumları
`pending` → `in_progress` → `in_review` → `done` | `rejected` | `blocked`

## Güvenlik Kuralları
- `business_manager/data/business_manager.db` **canlı veridir** (1.2 MB). Deploy/yedek olmadan resetlenmez, silinmez.
- Scraper testleri asla canlı siteye istek atmaz; `agents/fixtures/` altındaki kayıtlı HTML'lerle koşar.
- `schema.sql` değişikliği `database.initialise()` üzerinden canlı DB'ye işler; bu yüzden şema değişiklikleri REVIEWER onayı olmadan yapılmaz.
