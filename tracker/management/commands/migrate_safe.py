"""Birden fazla pod aynı anda açılsa bile migration'ı tek seferde çalıştırır.

Her pod açılışta `migrate` çalıştırır. replicas > 1 iken pod'lar aynı anda başlarsa
aynı migration'ı paralel uygulamaya çalışıp çakışabilir. PostgreSQL'in oturum
düzeyindeki advisory lock'u ile yalnızca bir pod migration yapar; diğerleri kilidi
bekler, sırası gelince yapacak iş kalmadığını görür ve devam eder.
"""
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connection

# Bu uygulamaya özel, sabit bir kilit numarası (herhangi bir 64-bit sayı olabilir).
MIGRATION_LOCK_ID = 4130_2026_0001


class Command(BaseCommand):
    help = "Migration'ı veritabanı kilidi altında çalıştırır (çoklu pod için güvenli)."

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            # SQLite (yerel geliştirme) tek süreçtir; kilide gerek yok.
            call_command("migrate", interactive=False)
            return
        with connection.cursor() as cursor:
            self.stdout.write("Migration kilidi bekleniyor...")
            cursor.execute("SELECT pg_advisory_lock(%s)", [MIGRATION_LOCK_ID])
            try:
                call_command("migrate", interactive=False)
            finally:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [MIGRATION_LOCK_ID])
