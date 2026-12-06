import hashlib

from django.core.cache import cache


def _version_key(organization_id) -> str:
    return f"rag:version:{organization_id}"


def get_org_version(organization_id) -> int:
    return cache.get(_version_key(organization_id), 1)


def bump_org_version(organization_id) -> None:
    """Invalidate every cached answer of an organization (call when its documents change)."""
    key = _version_key(organization_id)
    cache.set(key, cache.get(key, 1) + 1, timeout=None)


def answer_cache_key(user, question: str) -> str:
    # Scoped by organization version AND role, so cached answers never cross access boundaries.
    normalized = " ".join(question.lower().split())
    digest = hashlib.sha256(normalized.encode()).hexdigest()
    return f"rag:answer:{user.organization_id}:{get_org_version(user.organization_id)}:{user.role}:{digest}"
