from .views import health


class HealthCheckMiddleware:
    """/health/ isteğini ALLOWED_HOSTS kontrolünden önce yanıtlar.

    Kubernetes probları Host başlığına pod IP'sini yazar; bu IP ALLOWED_HOSTS'ta olmadığı
    için Django normalde 400 döner ve pod sağlıksız sayılır. Bu yüzden middleware zincirinin
    en başında yer alır.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == "/health/":
            return health(request)
        return self.get_response(request)
