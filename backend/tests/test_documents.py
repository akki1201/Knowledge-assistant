from unittest import mock

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.accounts.models import Role
from apps.documents.models import DocumentStatus

pytestmark = pytest.mark.django_db

CONTENT = b"Employees may work remotely two days a week."


@pytest.fixture
def admin_client(make_user, client_for, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    return client_for(make_user("Acme", Role.ADMIN))


def upload(client, name="policy.txt", content=CONTENT):
    return client.post(
        "/api/documents/", {"file": SimpleUploadedFile(name, content), "access_level": "member"}, format="multipart"
    )


def test_admin_upload_is_saved_and_queued(admin_client, django_capture_on_commit_callbacks):
    with mock.patch("apps.documents.views.process_document.delay") as queued:
        with django_capture_on_commit_callbacks(execute=True):
            response = upload(admin_client)

    assert response.status_code == 201, response.content
    assert response.json()["status"] == "pending" and response.json()["title"] == "policy"
    queued.assert_called_once()


def test_duplicate_file_is_rejected_even_under_a_new_name(admin_client):
    with mock.patch("apps.documents.views.process_document.delay"):
        assert upload(admin_client, "a.txt").status_code == 201
        duplicate = upload(admin_client, "renamed.txt")
        different = upload(admin_client, "b.txt", b"Something else entirely.")

    assert duplicate.status_code == 400 and "already been uploaded" in str(duplicate.json())
    assert different.status_code == 201


def test_same_file_is_allowed_in_another_organization(make_user, client_for, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    with mock.patch("apps.documents.views.process_document.delay"):
        assert upload(client_for(make_user("Acme", Role.ADMIN))).status_code == 201
        assert upload(client_for(make_user("Globex", Role.ADMIN))).status_code == 201


def test_retry_requeues_only_failed_documents(admin_client, make_document, django_capture_on_commit_callbacks):
    from apps.documents.models import Document

    with mock.patch("apps.documents.views.process_document.delay") as queued:
        with django_capture_on_commit_callbacks(execute=True):
            upload(admin_client)
        queued.reset_mock()
        document = Document.objects.get()

        assert admin_client.post(f"/api/documents/{document.pk}/retry/").status_code == 400  # still pending

        Document.objects.filter(pk=document.pk).update(status=DocumentStatus.FAILED, error="boom")
        with django_capture_on_commit_callbacks(execute=True):
            response = admin_client.post(f"/api/documents/{document.pk}/retry/")

    assert response.status_code == 200
    assert response.json()["status"] == "pending" and response.json()["error"] == ""
    queued.assert_called_once()


def test_members_and_other_tenants_cannot_retry(make_user, make_document, client_for):
    admin = make_user("Acme", Role.ADMIN)
    member = make_user(role=Role.MEMBER, organization=admin.organization, email="m@example.com")
    outsider = make_user("Globex", Role.ADMIN)
    document = make_document(admin.organization)
    document.status = DocumentStatus.FAILED
    document.save()

    assert client_for(member).post(f"/api/documents/{document.pk}/retry/").status_code == 403
    assert client_for(outsider).post(f"/api/documents/{document.pk}/retry/").status_code == 404
