# AI Kullanım Günlüğü

Ders kuralı: hangi araç, hangi iş için kullanıldı, neyi değiştirdik ve aracın yaptığı en az bir hata.
AI'nın yazdığı tüm kod aynı CI kontrollerinden (testler, bandit, pip-audit, gitleaks) geçer.

| Tarih | Araç | Görev | Bizim değişikliğimiz / kontrolümüz | AI'nın hatası |
|---|---|---|---|---|
| _(doldurun)_ | _(ilk sürümde kullandığınız araç)_ | Django iskeleti, modeller, CRUD ekranları, ilk testler | _(doldurun)_ | _(doldurun)_ |
| _(doldurun)_ | _(doldurun)_ | Test çalıştırma geçmişi (`TestRun` için `unique_together` kaldırıldı, her kayıt yeni çalıştırma) | _(doldurun)_ | _(doldurun)_ |
| 2026-12-06 | Claude Code | Eksik özellikleri tamamlama: durum kurallarını `tracker/status.py`'ye taşıma, canlı sprint board (5 sn'de bir yenileme) ve sprint özeti, çalıştırma detay / geçmiş sayfası, proje geneli gereksinim filtresi, arşivden çıkarma, sprint durum butonları | Kodu okuyup demo senaryosunu tarayıcıda iki sekmeyle denedik | Proje filtresi testinde `"şifre"` ile `"Şifre sıfırlama"`nın bulunacağını varsaydı. SQLite'ın `icontains`'i Türkçe harflerde büyük/küçük harf duyarsız değil, test kırıldı; test düzeltildi. Üretimdeki PostgreSQL'de bu sorun yok. |
| 2026-12-06 | Claude Code | Mühendislik kuralları: Django 5.2 LTS'e geçiş ve sürümleri sabitleme, sertleştirilmiş ayarlar, DB kontrollü `/health/` ve onu `ALLOWED_HOSTS`'tan önce yanıtlayan middleware, sabitlenmiş ve root olmayan Docker imajı, CI'a pip-audit + gitleaks + Docker duman testi | `manage.py check --deploy`, bandit, pip-audit yerelde çalıştırıldı; gunicorn ile duman testi yapıldı | Docker imajı oturumda Docker Hub hız sınırı yüzünden yerelde derlenemedi; doğrulama CI'a bırakıldı. |
| 2026-12-06 | Claude Code | VibeHub'a yayın: proje kurulumunda rehberlik, MCP/AAT ile build ve deploy, build log'larını okuma, imaj taramasının (image-scan) bulgularını kapatma: Debian 13 taban imaj + sistem paketlerini güncelleme, pip'i çalışma imajından kaldırma | Her düzeltme ayrı PR olarak açıldı, CI yeşil olunca merge edildi; dördüncü build'de tüm taramalar 0 bulgu; pod log'larında migration'lar ve `/healthz`–`/readyz` 200 görüldü | Taramadaki `setuptools 70.3.0` bulgusunu ayrı kurulu bir paket sandı ve `pip uninstall setuptools` ekledi; paket zaten kurulu değildi, bir build boşa gitti. Asıl kaynak pip'in kendi içine gömdüğü kopyaydı (`pip/_vendor/pkg_resources`); çözüm pip'i çalışma imajından kaldırmak oldu. |
| 2026-12-08 | Claude Code | Pod log'undaki gunicorn hatasını düzeltme (`Control server error: Permission denied: '/home/app'`) | gunicorn'un kaynak kodunda soketin nereye açıldığına bakıldı; kullanılmayan soket `--no-control-socket` ile kapatıldı | — |

| 2026-12-08 | Claude Code | "Assess my project" incelemesi (VibeHub rehberleriyle) ve düzeltmeleri: kilitli migration (`migrate_safe`), N+1 sorguların giderilmesi ve sayfalama, Bootstrap'ı CDN yerine uygulamadan sunma | Sorgu sayıları önce/sonra ölçüldü (gereksinim listesi 18 → 4); yerel PostgreSQL'de testler ve 3 paralel `migrate_safe` denendi; Bootstrap dosyasının özeti resmi SRI değeriyle karşılaştırıldı | VibeHub arayüzündeki "Assess my project" butonunu agent token ile çağırabileceğini düşündü; buton yalnızca arayüzde. İnceleme, aynı kuralları içeren VibeHub API rehberleriyle yapıldı. |
## Notlar

- AI sohbetlerine hiçbir anahtar, şifre veya VibeHub agent token'ı yapıştırılmadı.
- Demo'da herhangi bir dosyayı satır satır açıklayabilmek için değişiklikler gözden geçirildi.
