import logging

from celery import shared_task
from django.contrib.postgres.search import SearchVector
from django.db import transaction

from apps.core.cache import bump_org_version
from apps.core.llm import embed_texts

from .chunking import split_text
from .models import Chunk, Document, DocumentStatus
from .parsing import DocumentParseError, extract_text

logger = logging.getLogger(__name__)


def _mark(document: Document, status: str, error: str = "") -> None:
    document.status, document.error = status, error
    document.save(update_fields=["status", "error"])


@shared_task
def process_document(document_id: str) -> None:
    """Parse -> chunk -> embed -> index a document, then mark it ready."""
    document = Document.objects.get(pk=document_id)
    _mark(document, DocumentStatus.PROCESSING)
    try:
        pieces = split_text(extract_text(document.file))
        if not pieces:
            raise DocumentParseError("No readable text was found in this file.")
        vectors = embed_texts(pieces)
        with transaction.atomic():
            document.chunks.all().delete()
            Chunk.objects.bulk_create(
                Chunk(document=document, position=index, content=text, embedding=vector)
                for index, (text, vector) in enumerate(zip(pieces, vectors))
            )
            document.chunks.update(search_vector=SearchVector("content", config="english"))
        _mark(document, DocumentStatus.READY)
        bump_org_version(document.organization_id)
    except DocumentParseError as exc:
        _mark(document, DocumentStatus.FAILED, str(exc))
    except Exception:
        logger.exception("Processing failed for document %s", document_id)
        _mark(document, DocumentStatus.FAILED, "Processing failed. Please try uploading again.")
