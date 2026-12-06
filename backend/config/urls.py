from django.urls import include, path

from apps.core.views import health

urlpatterns = [
    path("api/health/", health),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/documents/", include("apps.documents.urls")),
    path("api/chat/", include("apps.chat.urls")),
]
