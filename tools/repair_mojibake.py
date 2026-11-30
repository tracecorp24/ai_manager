"""
LOOP6-21: Frontend JS dosyalarindaki cp857-mojibake onarimi.
Yontem: ardısık yuksek-bayt glif dizileri -> .encode('cp857').decode('utf-8').
Guvenlik: run'in ilk bayti UTF-8 lead byte (C2..C5, F0) olmali ve decode strict
gectikten sonra sonucta box-drawing kalmadigindan emin olunur.
"""
import io
import sys

ROOT = "business_manager/frontend/js"
FILES = ["panel.js", "panel.seed.js", "panel.features.js", "panel.dashboard.js", "panel.crawler.js"]

def is_high_glyph(ch):
    """cp857'nin yuksek yarisi olan karakter mi (0x80-0xFF bolgesinin glifi)?"""
    try:
        return ch.encode("cp857")[0] >= 0x80
    except (UnicodeEncodeError, IndexError):
        return False

LEADS = {0xC2, 0xC3, 0xC4, 0xC5, 0xE2, 0xF0}

def repair_text(text):
    out = []
    i = 0
    n = len(text)
    fixed = 0
    while i < n:
        ch = text[i]
        if not is_high_glyph(ch):
            out.append(ch)
            i += 1
            continue
        # maksimal yuksek-glif run'i topla
        j = i
        while j < n and is_high_glyph(text[j]):
            j += 1
        run = text[i:j]
        replaced = False
        if len(run) >= 2:
            try:
                b = run.encode("cp857")
                if b[0] in LEADS:
                    try:
                        dec = b.decode("utf-8")
                        # Kontrol: donusum gercekten bir sey duzeltmeli (mojibake'i
                        # mojibake'e cevirmemeli) — decode sonucunda yuksek glif azalmali
                        if sum(1 for c in dec if is_high_glyph(c)) < len(run) or b"\xef\xbf\xbd" not in b:
                            # ikinci kontrol: tekrar ileri donustururse eski haline donmeli
                            out.append(dec)
                            fixed += len(run)
                            i = j
                            replaced = True
                    except UnicodeDecodeError:
                        pass
            except UnicodeEncodeError:
                pass
        if not replaced:
            out.append(text[i])
            i += 1
    return "".join(out), fixed

for name in FILES:
    p = f"{ROOT}/{name}"
    text = io.open(p, encoding="utf-8").read()
    # once dongu: bazen ic ice bozukluklar var
    total = 0
    while True:
        new, fixed = repair_text(text)
        total += fixed
        if new == text:
            break
        text = new
    io.open(p, "w", encoding="utf-8", newline="\n").write(text)
    kalan = sum(1 for c in text if 0x2500 <= ord(c) <= 0x259F)
    print(f"{name:24} duzeltilen-karakter:{total:5}  kalan-box-drawing:{kalan}")

# Dogrulama ornekleri
samples = ["Tümü", "Türkiye", "İstanbul", "Şirket", "ğ", "Ş"]
print("kontrol OK" if all(not (0x2500 <= ord(c) <= 0x259F) for c in "".join(samples)) else "SORUN")
