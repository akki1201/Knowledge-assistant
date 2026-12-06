from collections import defaultdict
from functools import reduce
from operator import or_
import re

from django.conf import settings
from django.contrib.postgres.search import SearchQuery, SearchRank
from pgvector.django import CosineDistance

from apps.documents.models import Chunk, Document, DocumentStatus

RRF_K = 60  # Reciprocal Rank Fusion constant


def _keyword_query(question: str) -> SearchQuery | None:
    words = {word for word in re.findall(r"\w{3,}", question.lower())}
    if not words:
        return None
    return reduce(or_, (SearchQuery(word, config="english") for word in sorted(words)))


def hybrid_search(user, question: str, query_vector: list[float]) -> list[Chunk]:
    """Semantic (pgvector) + keyword (Postgres FTS) search fused with Reciprocal Rank Fusion.

    Authorization is enforced here: only chunks of documents the user may see are searched.
    """
    pool = settings.RAG_CANDIDATE_POOL
    allowed = Chunk.objects.select_related("document").filter(
        document__in=Document.objects.visible_to(user), document__status=DocumentStatus.READY
    )
    semantic = allowed.annotate(distance=CosineDistance("embedding", query_vector))
    if settings.RAG_MAX_DISTANCE:  # drop chunks that are not actually close to the question
        semantic = semantic.filter(distance__lte=settings.RAG_MAX_DISTANCE)
    rankings = [list(semantic.order_by("distance")[:pool])]

    keyword_query = _keyword_query(question)
    if keyword_query is not None:
        keyword_hits = (
            allowed.filter(search_vector=keyword_query)
            .annotate(rank=SearchRank("search_vector", keyword_query))
            .order_by("-rank")[:pool]
        )
        rankings.append(list(keyword_hits))

    scores: dict[int, float] = defaultdict(float)
    chunks: dict[int, Chunk] = {}
    for ranking in rankings:
        for position, chunk in enumerate(ranking):
            scores[chunk.pk] += 1 / (RRF_K + position + 1)
            chunks[chunk.pk] = chunk
    best = sorted(scores, key=scores.__getitem__, reverse=True)[: settings.RAG_TOP_K]
    return [chunks[pk] for pk in best]
