# DURUM
Aktif faz: TAMAMLANDI — Üçlük devrimi Faz 7 (Görev 8) kapıları geçti, logs/FINAL_RAPOR.md yazıldı
Aktif adım: (yok)
Döngü: Faz 7 1/8 · Yeniden tasarım: 0/2 · Bu hata için deneme: 0/3
## Notlar
- Proje 2026-11-22'de PPG tahmininden üçlük devrimi analizine dönüştü (K-026); eski PPG fazları geçmişte.
- Kapılar `./make <hedef>` (Git Bash) veya `make.bat <hedef>` ile çalıştırılır (K-002). Python 3.12 venv (K-001).
- Test seti KULLANILDI (bayrak: TS_PCT num_leaves 31 / lr 0,1 / 102 iter; FG2_PCT num_leaves 15 / lr 0,03 / 397 iter).
  Yeniden test değerlendirmesi yalnızca aynı ayarlarla (K-033, K-034).
## Plan
- [x] Faz 0 — PPG'yi kaldır, iskelet (Görev 1)
- [x] Faz 1 — Lig tablosu ve şut matematiği (Görev 2)
- [x] Faz 2 — Oyuncu öznitelikleri (Görev 3)
- [x] Faz 3 — Oyuncu tipleri (Görev 4)
- [x] Faz 4 — Verim modeli (Görev 5)
- [x] Faz 5 — Notebook (Görev 6)
- [x] Faz 6 — Web sitesi (Görev 7)
- [x] Faz 7 — Belgeler ve son doğrulama (Görev 8)
## Son kapı sonuçları (2026-11-28)
Faz 7: temiz durumdan `./make hepsi` ✅ exit 0, 56 sn · `./make test-tam` 71 passed ✅ · `./make test` 52 passed ✅ · `./make test-veri` 17 passed ✅ · `./make lint` ✅ · reports/ + site/index.html bayt düzeyinde aynı ✅ · yerel yol taraması temiz ✅
Faz 4-6: K5 alarm yok ✅ · K6 ✅ · K7 doğrulamada LightGBM < Ridge < ortalama ✅ (testte MAE'de Ridge biraz önde — raporlandı) · K8 bayrak ✅ · anlati_kontrol ✅
Faz 0-3: K1-K4 ✅ · K9 ✅ (git push yok, proje dışı değişiklik yok)
## KISMİ işaretli maddeler
(yok)
