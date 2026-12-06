import uuid
from pathlib import Path

from django.conf import settings
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVectorField
from django.db import models
from pgvector.django import HnswIndex, VectorField

from apps.accounts.models import Organization, Role


class AccessLevel(models.TextChoices):
    MEMBER = "member", "All members"
    ADMIN = "admin", "Admins only"


class DocumentStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    READY = "ready", "Ready"
    FAILED = "failed", "Failed"


def upload_path(instance, filename: str) -> str:
    # Never trust the client's filename: random name, extension only.
    return f"documents/{instance.organization_id}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


class DocumentQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Single source of truth for document authorization (used by the API and by retrieval)."""
        queryset = self.filter(organization_id=user.organization_id)
        if user.role != Role.ADMIN:
            queryset = queryset.filter(access_level=AccessLevel.MEMBER)
        return queryset


class Document(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="documents")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to=upload_path)
    access_level = models.CharField(max_length=10, choices=AccessLevel.choices, default=AccessLevel.MEMBER)
    status = models.CharField(max_length=12, choices=DocumentStatus.choices, default=DocumentStatus.PENDING)
    error = models.CharField(max_length=255, blank=True)
    content_hash = models.CharField(max_length=64, blank=True, editable=False)  # SHA-256 of the file
    created_at = models.DateTimeField(auto_now_add=True)

    objects = DocumentQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "status"])]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "content_hash"],
                condition=~models.Q(content_hash=""),
                name="unique_document_per_organization",
            )
        ]

    def __str__(self):
        return self.title


class Chunk(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="chunks")
    position = models.PositiveIntegerField()
    content = models.TextField()
    embedding = VectorField(dimensions=settings.EMBEDDING_DIM)
    search_vector = SearchVectorField(null=True)

    class Meta:
        ordering = ["document_id", "position"]
        indexes = [
            GinIndex(fields=["search_vector"], name="chunk_search_gin"),
            HnswIndex(
                name="chunk_embedding_hnsw",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            ),
        ]
