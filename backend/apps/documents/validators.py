import hashlib
from pathlib import Path

from django.conf import settings
from rest_framework import serializers

# extension -> required leading bytes (None = plain text, no signature)
ALLOWED_TYPES = {".pdf": b"%PDF", ".docx": b"PK\x03\x04", ".txt": None, ".md": None}


def validate_document_file(upload):
    extension = Path(upload.name).suffix.lower()
    if extension not in ALLOWED_TYPES:
        raise serializers.ValidationError(f"Unsupported file type. Allowed: {', '.join(ALLOWED_TYPES)}.")
    if upload.size > settings.MAX_UPLOAD_BYTES:
        raise serializers.ValidationError(f"File is larger than {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    signature = ALLOWED_TYPES[extension]
    header = upload.read(len(signature or b""))
    upload.seek(0)
    if signature and header != signature:
        raise serializers.ValidationError("File content does not match its extension.")
    return upload


def file_sha256(upload) -> str:
    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    return digest.hexdigest()
