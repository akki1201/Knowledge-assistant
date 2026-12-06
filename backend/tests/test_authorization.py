from unittest import mock

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.documents.models import AccessLevel

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db


def test_unauthenticated_requests_are_rejected():
    for path in ("/api/documents/", "/api/chat/conversations/", "/api/auth/me/", "/api/chat/usage/"):
        assert APIClient().get(path).status_code == 401


def test_tenant_isolation_for_documents(make_user, make_document, client_for):
    alice = make_user("Acme", Role.ADMIN)
    bob = make_user("Globex", Role.ADMIN)
    secret = make_document(alice.organization, "Acme secret")

    assert client_for(bob).get("/api/documents/").json() == []
    assert client_for(bob).get(f"/api/documents/{secret.pk}/").status_code == 404
    assert client_for(bob).delete(f"/api/documents/{secret.pk}/").status_code == 404


def test_members_cannot_see_admin_only_documents(make_user, make_document, client_for):
    admin = make_user("Acme", Role.ADMIN)
    member = make_user(role=Role.MEMBER, organization=admin.organization, email="m@example.com")
    make_document(admin.organization, "Public", AccessLevel.MEMBER)
    restricted = make_document(admin.organization, "Board minutes", AccessLevel.ADMIN)

    titles = {d["title"] for d in client_for(member).get("/api/documents/").json()}
    assert titles == {"Public"}
    assert client_for(member).get(f"/api/documents/{restricted.pk}/").status_code == 404
    assert {d["title"] for d in client_for(admin).get("/api/documents/").json()} == {"Public", "Board minutes"}


def test_members_cannot_manage_documents_or_team(make_user, client_for):
    admin = make_user("Acme", Role.ADMIN)
    member = make_user(role=Role.MEMBER, organization=admin.organization, email="m@example.com")
    client = client_for(member)

    assert client.post("/api/documents/", {}, format="json").status_code == 403
    assert client.get("/api/auth/members/").status_code == 403
    assert client.get("/api/chat/usage/").status_code == 403


def test_conversations_are_private_even_within_an_organization(make_user, client_for):
    from apps.chat.models import Conversation

    admin = make_user("Acme", Role.ADMIN)
    member = make_user(role=Role.MEMBER, organization=admin.organization, email="m@example.com")
    conversation = Conversation.objects.create(user=admin, title="Private")

    assert client_for(member).get(f"/api/chat/conversations/{conversation.pk}/").status_code == 404
    response = client_for(member).post(
        "/api/chat/ask/", {"question": "hi", "conversation_id": str(conversation.pk)}, format="json"
    )
    assert response.status_code == 404


def test_upload_rejects_disguised_files(make_user, client_for):
    from django.core.files.uploadedfile import SimpleUploadedFile

    client = client_for(make_user("Acme", Role.ADMIN))
    fake_pdf = SimpleUploadedFile("report.pdf", b"not really a pdf")
    exe = SimpleUploadedFile("tool.exe", b"MZ...")

    with mock.patch("apps.documents.views.process_document.delay"):
        assert client.post("/api/documents/", {"file": fake_pdf}, format="multipart").status_code == 400
        assert client.post("/api/documents/", {"file": exe}, format="multipart").status_code == 400


def test_register_login_refresh_logout_flow():
    client = APIClient()
    payload = {"organization_name": "Acme", "email": "Boss@Example.com", "password": PASSWORD}

    registered = client.post("/api/auth/register/", payload, format="json")
    assert registered.status_code == 201
    assert registered.json()["user"]["role"] == "admin"
    cookie = registered.cookies["refresh_token"]
    assert cookie["httponly"] and cookie["samesite"] == "Strict"
    assert "refresh" not in registered.json()  # refresh token is never exposed to JS

    assert client.post("/api/auth/login/", {"email": "boss@example.com", "password": "wrong"}, format="json").status_code == 401

    refreshed = client.post("/api/auth/refresh/")
    assert refreshed.status_code == 200 and refreshed.json()["access"]

    assert client.post("/api/auth/logout/").status_code == 204
    assert APIClient().post("/api/auth/refresh/").status_code == 401


def test_weak_password_is_rejected():
    payload = {"organization_name": "Acme", "email": "a@example.com", "password": "12345678"}
    assert APIClient().post("/api/auth/register/", payload, format="json").status_code == 400
