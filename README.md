# SprintTrack — Gereksinim, Sprint ve Test Takibi

[![CI](https://github.com/esoyek/term-project/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/esoyek/term-project/actions/workflows/ci.yml)

**Canlı uygulama (VibeHub):** https://term-project.okan-uni.atptech.services

CENG413 dönem projesi. Proje yöneticisi (PM), iş analisti (BA) ve QA analisti aynı tabloya bakar:
**epic → gereksinim → test case → adım → sonuç**. QA bir sonuç girdiğinde gereksinim ve sprint board'u anında güncellenir.

## Özellikler

| Blok | Neler var |
|---|---|
| Proje ve epic (FR-01–04) | Proje oluştur / düzenle / arşivle (ve arşivden çıkar); öncelikli epic'ler |
| Gereksinimler (FR-05–08) | Epic altında fonksiyonel / fonksiyonel olmayan gereksinim, kabul kriterleri; epic, tip, durum ve metinle filtreleme; bağlı testler ve son sonuçları |
| Test case (FR-09–13) | Gereksinime bağlı test case, sıralı adımlar (ekle / düzenle / sil), test case kopyalama |
| Sprint (FR-14–17) | Sprint oluştur / düzenle, gereksinim ekle / çıkar, durumlar: Planned → Active → Completed |
| Roller ve yetkiler (isteğe bağlı, slayt 7) | Giriş / kayıt, proje başına rol (PM, İş Analisti, QA), yetkisiz işlemde **403**, çalıştırmayı kimin yaptığı kaydedilir |
| Çalıştırma ve canlı durum (FR-18–24) | Adım adım Passed / Failed + not, türetilmiş test ve gereksinim durumu, 5 sn'de bir kendini yenileyen sprint board, çalıştırma geçmişi ve detay sayfası |

### Durum kuralları (`tracker/status.py`)

| Eğer… | …o zaman |
|---|---|
| Testin herhangi bir adımı kaldı | Test: **failed** |
| Tüm adımlar geçti | Test: **passed** |
| Sonucu girilmemiş adım var | Test: **not_run** |
| Gereksinimin tüm testleri geçti | Gereksinim: **verified** |
| Herhangi bir testi kaldı | Gereksinim: **failed** |
| Bazı testler henüz koşulmadı | Gereksinim: **waiting** |

Gereksinimin genel durumu her test case'in **en son** çalıştırmasına göre hesaplanır. Sprint board'u ise yalnızca o sprintteki çalıştırmalara bakar.

## Roller ve yetkiler

Giriş yapmadan yalnızca giriş/kayıt sayfaları ve sağlık kontrolleri açılır. Projeyi açan kullanıcı o projenin PM'idir; PM **Üyeler** sayfasından kayıtlı kullanıcıları rol vererek ekler.

| İşlem | PM | İş Analisti | QA |
|---|:-:|:-:|:-:|
| Projedeki her şeyi görmek | ✅ | ✅ | ✅ |
| Proje düzenleme / arşivleme, üyeler, epic, sprint | ✅ | ❌ | ❌ |
| Gereksinim ekleme / düzenleme / **silme** | ✅ | ✅ | ❌ |
| Test case, adım, kopyalama | ✅ | ❌ | ✅ |
| Test çalıştırma | ✅ | ❌ | ✅ |

Kontrol sunucu tarafındadır (`tracker/permissions.py`): yetkisiz butonlar gizlenir, ama istek doğrudan gönderilse de **403** döner. Üye olmayan kullanıcı projeyi göremez.

## Yerelde çalıştırma

Gereksinim: Python 3.12.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # SECRET_KEY değerini değiştirin
python manage.py migrate
python manage.py runserver
```

`DATABASE_URL` boşsa SQLite kullanılır. Uygulama: http://127.0.0.1:8000. Sağlık kontrolleri: `/healthz` (liveness), `/readyz` (readiness, veritabanını da kontrol eder), `/health/` (readyz ile aynı).

### Docker ile (PostgreSQL dahil)

```bash
cp .env.example .env
docker compose up --build
```

### Testler ve güvenlik kontrolleri

```bash
python manage.py test
bandit -r tracker config -ll
pip-audit -r requirements.txt --strict
```

## Ortam değişkenleri

| Değişken | Açıklama |
|---|---|
| `SECRET_KEY` | **Zorunlu** (DEBUG=False iken). Uzun, rastgele bir değer; VibeHub'da secret olarak verin. |
| `DEBUG` | Üretimde `False`. |
| `ALLOWED_HOSTS` | Virgülle ayrılmış alan adları, örn. VibeHub'daki uygulama adresiniz. |
| `CSRF_TRUSTED_ORIGINS` | `https://` ile tam adres; HTTPS arkasında form gönderimi için gerekli. |
| `DATABASE_URL` | VibeHub veritabanı bağlantısı (`postgres://...`). |
| `WEB_CONCURRENCY` | Gunicorn worker sayısı (varsayılan 2). |
| `LOG_LEVEL` | Varsayılan `INFO`. |

Hiçbir anahtar veya şifre koda ya da depoya yazılmaz; `.env` dosyası `.gitignore`'dadır.

## Mühendislik kuralları nasıl karşılanıyor

| Kural | Nerede |
|---|---|
| Durumsuz uygulama, veri VibeHub veritabanında | Tüm veri `DATABASE_URL` ile bağlanan veritabanında; statik dosyalar imajın içinde (WhiteNoise); konteyner salt okunur dosya sistemiyle çalışabilir |
| Root olmayan kullanıcı, sabitlenmiş taban imaj | `Dockerfile`: `python:3.12.16-slim-trixie`, `USER 10001`; sistem paketleri build sırasında güncellenir, pip çalışma imajından kaldırılır |
| Anahtarlar ve ayarlar ortam değişkenlerinden | `config/settings.py` (`python-decouple`); CI'da gitleaks ile sır taraması |
| Sağlık uç noktası ve kaynak sınırları | `/healthz` (liveness), `/readyz` (veritabanını da kontrol eder, 503 döner); Docker `HEALTHCHECK`; `docker-compose.yml` içinde CPU / bellek sınırı; VibeHub'da da istek/sınır değerleri verilmeli |
| Birim testleri ve güvenlik kontrollü pipeline | `tracker/tests.py`: 58 test (slayt 6'daki her kural için bir test dahil). `.github/workflows/ci.yml`: migration kontrolü, testler, bandit, pip-audit, gitleaks, Docker build + `/health/` duman testi. VibeHub build'inde SCA, SAST, secret ve imaj taraması: **0 bulgu** (2026-12-14) |
| README ve AI kullanım günlüğü | Bu dosya ve [`AI_LOG.md`](AI_LOG.md): ilk sürüm ChatGPT, tamamlama Claude Code; her satırda araç, görev, yaptığımız değişiklik ve AI'ın hatası |

## "Assess my project" incelemesi (2026-12-08)

VibeHub'ın `brownfield-assess`, `brownfield-ready-check` ve `develop-engineering-practices` rehberlerine göre güvenlik, kaynak kullanımı ve ölçeklenme açısından incelendi.

| Bulgu | Yapılan |
|---|---|
| Açılışta migration: 2+ pod aynı anda başlarsa çakışabilir | `manage.py migrate_safe`: PostgreSQL advisory lock ile tek pod migration yapar, diğerleri bekler |
| Liste sayfalarında satır başına sorgu (N+1); sınırsız liste | Sayımlar tek sorguda (`annotate`); gereksinim listesi 50'lik sayfalarda. Sayfa başına sorgu sayısı veri büyüdükçe artmıyor (testlerle sabitlendi) |
| Bootstrap üçüncü taraf CDN'den bütünlük kontrolü olmadan yükleniyordu | Bootstrap ve ikonlar uygulamanın içinden sunuluyor (`tracker/static/tracker/vendor/`) |
| Yazma işlemlerinde yetki kontrolü yok | Kapatıldı: giriş zorunlu, proje başına rol, sunucu tarafında 403 (bkz. "Roller ve yetkiler") |

Not: HTTPS yönlendirmesi ve HSTS, VibeHub ingress katmanında yapılır; uygulama `X-Forwarded-Proto` başlığına güvenir.

## VibeHub'a yayınlama

1. VibeHub'da projeyi açın; ortam değişkenlerini (yukarıdaki tablo) secret / configmap olarak girin.
2. Veritabanını bağlayın ve `DATABASE_URL`'i verin.
3. Bu depodan build alın ve release yayınlayın. Konteyner açılışta `migrate_safe` çalıştırır (kilitli migration), sonra 8000 portunda gunicorn'u başlatır.
4. Sağlık kontrolü yolları: liveness `/healthz`, readiness `/readyz` (VibeHub varsayılanları).
5. "Packages" sayfasındaki güvenlik bulgularını kapatın (özellikle critical / high).

## Demo senaryosu

0. Kayıt ol / giriş yap (`/accounts/signup/`).
1. Proje oluştur (oluşturan PM olur) → epic ekle → gereksinim yaz → test case ve iki adım ekle.
2. Sprint oluştur, gereksinimi sprint'e ekle, sprint'i başlat, **Sprint Board**'u aç.
3. Başka bir sekmede **Çalıştır**'a tıkla, bir adımı **Failed** işaretle ve kaydet.
4. İlk sekmedeki board'un sayfa yenilenmeden kırmızıya döndüğünü göster (5 sn içinde).
5. Roller: QA kullanıcısıyla gereksinim sayfasında "Sil" butonu yok; istek doğrudan gönderilirse sunucu 403 döner.
