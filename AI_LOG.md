# AI Kullanım Günlüğü

Ders kuralı: hangi araç, hangi iş için kullanıldı, neyi değiştirdik ve aracın yaptığı en az bir hata.
AI'nın yazdığı tüm kod aynı CI kontrollerinden (testler, bandit, pip-audit, gitleaks) geçer.

| Tarih | Araç | Görev | Bizim değişikliğimiz / kontrolümüz | AI'nın hatası |
|---|---|---|---|---|
| _(doldurun)_ | _(ilk sürümde kullandığınız araç)_ | Django iskeleti, modeller, CRUD ekranları, ilk testler | _(doldurun)_ | _(doldurun)_ |
| _(doldurun)_ | _(doldurun)_ | Test çalıştırma geçmişi (`TestRun` için `unique_together` kaldırıldı, her kayıt yeni çalıştırma) | _(doldurun)_ | _(doldurun)_ |
| 2026-12-06 | Claude Code | Eksik özellikleri tamamlama: durum kurallarını `tracker/status.py`'ye taşıma, canlı sprint board (5 sn'de bir yenileme) ve sprint özeti, çalıştırma detay / geçmiş sayfası, proje geneli gereksinim filtresi, arşivden çıkarma, sprint durum butonları | Kodu okuyup demo senaryosunu tarayıcıda iki sekmeyle denedik | Proje filtresi testinde `"şifre"` ile `"Şifre sıfırlama"`nın bulunacağını varsaydı. SQLite'ın `icontains`'i Türkçe harflerde büyük/küçük harf duyarsız değil, test kırıldı; test düzeltildi. Üretimdeki PostgreSQL'de bu sorun yok. |
| 2026-12-06 | Claude Code | Mühendislik kuralları: Django 5.2 LTS'e geçiş ve sürümleri sabitleme, sertleştirilmiş ayarlar, DB kontrollü `/health/` ve onu `ALLOWED_HOSTS`'tan önce yanıtlayan middleware, sabitlenmiş ve root olmayan Docker imajı, CI'a pip-audit + gitleaks + Docker duman testi | `manage.py check --deploy`, bandit, pip-audit yerelde çalıştırıldı; gunicorn ile duman testi yapıldı | Docker imajı oturumda Docker Hub hız sınırı yüzünden yerelde derlenemedi; doğrulama CI'a bırakıldı. |

## Notlar

- AI sohbetlerine hiçbir anahtar, şifre veya VibeHub agent token'ı yapıştırılmadı.
- Demo'da herhangi bir dosyayı satır satır açıklayabilmek için değişiklikler gözden geçirildi.
