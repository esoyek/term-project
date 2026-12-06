"""Sonuçtan duruma geçiş kuralları (ödev slaytı 6: "The core logic").

Saf fonksiyonlardır: veritabanına dokunmazlar, bu yüzden birim testleri hızlı ve nettir.
"""

PASSED, FAILED, NOT_RUN = "passed", "failed", "not_run"
VERIFIED, WAITING = "verified", "waiting"


def derive_run_status(step_ids, results):
    """Bir test çalıştırmasının durumu.

    step_ids: test case'in tüm adım id'leri
    results:  {adım_id: "passed" | "failed"} — sonuç girilmiş adımlar
    """
    if any(r == FAILED for r in results.values()):
        return FAILED  # herhangi bir adım kaldıysa test kalır
    if not step_ids or any(sid not in results for sid in step_ids):
        return NOT_RUN  # sonucu girilmemiş adım var
    return PASSED  # tüm adımlar geçti


def derive_requirement_status(test_statuses):
    """Bir gereksinimin durumu; test_statuses: her test case'in en son çalıştırma durumu."""
    if any(s == FAILED for s in test_statuses):
        return FAILED
    if not test_statuses or any(s != PASSED for s in test_statuses):
        return WAITING  # bazı testler henüz koşulmadı
    return VERIFIED
