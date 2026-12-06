from django.core.cache import cache
from django.db import connection
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([])
def health(request):
    """Liveness + dependency check used by the deploy pipeline. Exposes nothing sensitive."""
    connection.ensure_connection()  # raises (HTTP 500) if the database is unreachable
    cache.set("health", "ok", 5)
    if cache.get("health") != "ok":
        return Response({"status": "cache unavailable"}, status=503)
    return Response({"status": "ok"})
