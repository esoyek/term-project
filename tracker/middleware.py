from .views import health, liveness

PROBES = {"/healthz": liveness, "/readyz": health, "/health/": health}


class HealthCheckMiddleware:
    """Sağlık kontrolü isteklerini (/healthz, /readyz, /health/) ALLOWED_HOSTS kontrolünden önce yanıtlar.

    Kubernetes probları Host başlığına pod IP'sini yazar; bu IP ALLOWED_HOSTS'ta olmadığı
    için Django normalde 400 döner ve pod sağlıksız sayılır. Bu yüzden middleware zincirinin
    en başında yer alır.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        probe = PROBES.get(request.path)
        if probe:
            return probe(request)
        return self.get_response(request)
