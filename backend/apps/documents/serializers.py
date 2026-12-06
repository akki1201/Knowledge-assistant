from pathlib import Path

from rest_framework import serializers

from .models import Document
from .validators import file_sha256, validate_document_file

DUPLICATE_MESSAGE = "This file has already been uploaded."


class DocumentSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True, validators=[validate_document_file])
    title = serializers.CharField(max_length=200, required=False)

    class Meta:
        model = Document
        fields = ("id", "title", "file", "access_level", "status", "error", "created_at")
        read_only_fields = ("id", "status", "error", "created_at")

    def validate(self, attrs):
        if self.instance is None:
            upload = attrs["file"]
            attrs["content_hash"] = file_sha256(upload)
            organization_id = self.context["request"].user.organization_id
            if Document.objects.filter(organization_id=organization_id, content_hash=attrs["content_hash"]).exists():
                raise serializers.ValidationError({"file": [DUPLICATE_MESSAGE]})
            if not attrs.get("title"):
                attrs["title"] = Path(upload.name).stem[:200]
        return attrs
