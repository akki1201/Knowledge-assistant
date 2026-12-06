import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Organization, Role, User
from apps.documents.models import AccessLevel, Document

PASSWORD = "Str0ng-passw0rd!"


@pytest.fixture(autouse=True)
def isolated_cache(settings):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    from django.core.cache import cache

    cache.clear()


@pytest.fixture
def make_user(db):
    def factory(org_name="Acme", role=Role.MEMBER, email=None, organization=None):
        organization = organization or Organization.objects.create(name=org_name)
        email = email or f"{role}-{organization.pk}@example.com"
        return User.objects.create_user(email, PASSWORD, organization=organization, role=role)

    return factory


@pytest.fixture
def client_for():
    def factory(user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    return factory


@pytest.fixture
def make_document(db):
    def factory(organization, title="Policy", access_level=AccessLevel.MEMBER):
        return Document.objects.create(organization=organization, title=title, file="x.txt", access_level=access_level)

    return factory
