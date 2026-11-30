# LOOP5-18 Supabase Push — Hazır Durum (token bekliyor)

## Kurulu ve hazır olanlar
- Supabase CLI 3.4.0 → `C:\Users\eminf\tools\supabase.exe` (kalıcı)
- Bağlı proje: `jxfllwlngrjctjhclwzj` (ai_manager) — `business_manager/supabase/.temp/project-ref`
- Bekleyen migration: `business_manager/supabase/migrations/004_nautigraph_schema.sql`

## Senin tek yapman gereken
1. https://supabase.com/dashboard/account/tokens → **Generate new token**
2. Çıkan token'i bana ver (veya kendin aşağıdaki komutu çalıştır):
   ```powershell
   $env:SUPABASE_ACCESS_TOKEN = "<TOKEN>"
   cd C:\Users\eminf\Desktop\marketing_manager\business_manager
   C:\Users\eminf\tools\supabase.exe migration push --project-ref jxfllwlngrjctjhclwzj
   ```
   (Onay sorarsa `--password` ile DB parolası gerekir; olmadan `y` onay akışı CLI interaktif sorar.)

## Alternatif (CLI'sız)
Dashboard → SQL Editor → `004_nautigraph_schema.sql` içeriğini yapıştır ve çalıştır.
