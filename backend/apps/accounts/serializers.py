from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from .models import Organization, Role, User


class UserSerializer(serializers.ModelSerializer):
    organization = serializers.CharField(source="organization.name", read_only=True)

    class Meta:
        model = User
        fields = ("id", "email", "role", "organization", "created_at")
        read_only_fields = fields


class _CredentialsSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, max_length=128, style={"input_type": "password"})

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs):
        validate_password(attrs["password"], user=User(email=attrs["email"]))
        return attrs


class RegisterSerializer(_CredentialsSerializer):
    """Self-service signup: creates a new organization with its first admin."""

    organization_name = serializers.CharField(max_length=120)

    @transaction.atomic
    def create(self, validated_data):
        organization = Organization.objects.create(name=validated_data["organization_name"].strip())
        return User.objects.create_user(
            validated_data["email"], validated_data["password"], organization=organization, role=Role.ADMIN
        )


class MemberCreateSerializer(_CredentialsSerializer):
    """Admin-created member; the organization always comes from the requester."""

    def create(self, validated_data):
        return User.objects.create_user(
            validated_data["email"],
            validated_data["password"],
            organization=self.context["request"].user.organization,
            role=Role.MEMBER,
        )
