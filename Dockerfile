# Taban imaj tam sürümle sabitlenmiştir (latest / 3.x gibi kayan etiket yok).
# Debian 13 (trixie): güncel kararlı sürüm, bookworm'dan daha yeni güvenlik yamaları.
FROM python:3.12.16-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PORT=8000 \
    WEB_CONCURRENCY=2

WORKDIR /app

# İşletim sistemi paketlerindeki, düzeltmesi yayınlanmış açıkları kapat (VibeHub image-scan).
# Build önbelleği bu katmanı yeniden kullanırsa yeni yamalar gelmez. Yeni bir açık
# çıktığında bu tarihi değiştirmek katmanı yeniden çalıştırır.
ARG OS_PATCH_DATE=2026-12-14
RUN echo "OS patch date: ${OS_PATCH_DATE}" \
    && apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Sabit UID/GID ile root olmayan kullanıcı (Kubernetes runAsNonRoot için sayısal UID gerekir).
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

COPY requirements.txt .
# Bağımlılıklar kurulduktan sonra pip imajdan kaldırılır: çalışma anında gerekmez ve pip kendi
# içinde setuptools 70.3.0 (pkg_resources) taşır, VibeHub image-scan bunu HIGH açık olarak işaretler.
RUN pip install pip==26.3 \
    && pip install -r requirements.txt \
    && pip uninstall -y pip \
    && rm -f /usr/local/lib/python3.12/ensurepip/_bundled/*.whl

# Kod root'a ait kalır; uygulama kullanıcısı onu değiştiremez (salt okunur dosya sistemi ile uyumlu).
COPY . .
RUN DEBUG=False SECRET_KEY=build-only-not-secret python manage.py collectstatic --noinput

USER 10001

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/health/', timeout=2)" || exit 1

# Uygulama durumsuzdur: tüm veri DATABASE_URL ile verilen VibeHub veritabanındadır.
# --no-control-socket: gunicorn'un yönetim soketi kullanılmıyor (ev dizini olmayan kullanıcıda hata da veriyordu).
CMD ["sh", "-c", "python manage.py migrate_safe && exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT} --workers ${WEB_CONCURRENCY} --timeout 30 --access-logfile - --no-control-socket"]
