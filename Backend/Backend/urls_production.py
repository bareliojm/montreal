from django.conf import settings
from django.http import FileResponse
from django.urls import re_path
from django.views.decorators.http import require_safe

from .urls import urlpatterns as api_patterns


@require_safe
def frontend(request):
    return FileResponse((settings.WHITENOISE_ROOT / "index.html").open("rb"), content_type="text/html")


urlpatterns = [
    *api_patterns,
    re_path(r"^(?!(?:api|admin|static|media|archivos_privados)(?:/|$))(?!.*\.).*$", frontend),
]
