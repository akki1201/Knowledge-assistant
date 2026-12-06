from django.db import IntegrityError, transaction
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.accounts.permissions import IsOrgAdmin
from apps.core.cache import bump_org_version

from .models import Document, DocumentStatus
from .serializers import DUPLICATE_MESSAGE, DocumentSerializer
from .tasks import process_document

ADMIN_ACTIONS = {"create", "destroy", "retry"}
UPLOAD_THROTTLED_ACTIONS = {"create", "retry"}


class DocumentViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Everyone reads what they are allowed to see; only admins upload, retry or delete."""

    serializer_class = DocumentSerializer

    def get_queryset(self):
        return Document.objects.visible_to(self.request.user)

    def get_permissions(self):
        if self.action in ADMIN_ACTIONS:
            return [IsOrgAdmin()]
        return super().get_permissions()

    def get_throttles(self):
        self.throttle_scope = "upload" if self.action in UPLOAD_THROTTLED_ACTIONS else None
        return super().get_throttles()

    def _queue(self, document):
        transaction.on_commit(lambda: process_document.delay(str(document.pk)))

    def perform_create(self, serializer):
        try:
            document = serializer.save(organization=self.request.user.organization, uploaded_by=self.request.user)
        except IntegrityError as exc:  # two identical uploads racing each other
            raise ValidationError({"file": [DUPLICATE_MESSAGE]}) from exc
        self._queue(document)

    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        document = self.get_object()
        if document.status != DocumentStatus.FAILED:
            raise ValidationError("Only failed documents can be retried.")
        document.status, document.error = DocumentStatus.PENDING, ""
        document.save(update_fields=["status", "error"])
        self._queue(document)
        return Response(self.get_serializer(document).data)

    def perform_destroy(self, instance):
        organization_id = instance.organization_id
        instance.file.delete(save=False)
        instance.delete()
        bump_org_version(organization_id)
