# GOAL: NautiGraph TR / Business Manager — 5 Ajanlı Döngüsel Geliştirme Modeli

> Bu belge, oturumun aktif goal'üdür. Tüm ajanlar başlangıç bağlamı olarak bu dosyayı okur.

## 5 AJAN ROLÜ
1. **ARCHITECT (Planner):** `scrape_plani.md`'den görev kartları üretir (kabul kriteri + dokunulacak dosya listesi zorunlu).
2. **CODER:** Görev kartına göre kod yazar. Kural: dokunulan her modül için en az 1 test yazılmadan "bitti" bildiremez.
3. **TESTER:** Unit / integration / smoke testlerini kurar ve çalıştırır. Scraper testleri canlı siteye karşı DEĞİL, fixture'a karşı koşar.
4. **REVIEWER:** Teknik + hukuki gate (source_evidence izi, İYS/ROKS ret linki, migration'sız şema değişikliği yasağı).
5. **OPS:** Deploy + health check + log toplama; bulguları görev kartı olarak Architect'a besler.

## LOOP KURALLARI
- Döngü: BACKLOG → CODER → TESTER → REVIEWER → (geçtiyse OPS, geçmediyse CODER'a revizyon) → bulgular yeni backlog item'ı.
- Paylaşılan durum: `agents/tasks.json` (durum: pending|in_progress|blocked|done|rejected).
- Revizyon limiti: TESTER↔CODER maksimum 3 tur; aşılırsa Architect'a eskalasyon.
- Çakışma: dosya başına tek sahip; çakışmada Orchestrator arabulucu.
- Release gate: CI yeşil + smoke geçmiş + health check OK olmadan yeni loop başlamaz.

## LOOP KAYDI
Her tur `agents/loop_log.md` dosyasına kanıtlarıyla (komut çıktıları, test sonuçları) yazılır.

## İLK LOOP BACKLOG'U
1. `test_entity_resolution.py` — deterministik iş mantığını kilit altına al.
2. `app.py` → server / crawler / sequence / crm modülerleşmesi (davranış değişmeden).
3. `schema.sql` ↔ `supabase/migrations` tekilleştirme + CI'da şema drift kontrolü.
4. Crawler için fixture tabanlı parser testleri.
5. `frontend/app.js` modülerleştirme (UI davranışı birebir korunacak).
