from django.core.management.base import BaseCommand
from pgvector.django import CosineDistance

from apps.accounts.models import User
from apps.core.llm import embed_texts
from apps.documents.models import Chunk, Document, DocumentStatus


class Command(BaseCommand):
    help = "Show how close a question is to a user's chunks (use it to tune RAG_MAX_DISTANCE)."

    def add_arguments(self, parser):
        parser.add_argument("question")
        parser.add_argument("--email", required=True)

    def handle(self, *args, question, email, **options):
        user = User.objects.get(email=email.strip().lower())
        vector = embed_texts([question])[0]
        chunks = (
            Chunk.objects.select_related("document")
            .filter(document__in=Document.objects.visible_to(user), document__status=DocumentStatus.READY)
            .annotate(distance=CosineDistance("embedding", vector))
            .order_by("distance")[:8]
        )
        self.stdout.write("distance  document: excerpt (lower = closer)")
        for chunk in chunks:
            self.stdout.write(f"{chunk.distance:.3f}     {chunk.document.title}: {chunk.content[:60]!r}")
