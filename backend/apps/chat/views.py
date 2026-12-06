import json
from datetime import timedelta

from django.db.models import Count, F, Sum
from django.http import StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsOrgAdmin
from apps.core.guardrails import GuardrailViolation, sanitize_question

from .models import Conversation, Message, MessageRole
from .rag import answer_stream
from .serializers import AskSerializer, ConversationDetailSerializer, ConversationSerializer

USAGE_WINDOW_DAYS = 30


class ConversationViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet
):
    """Conversations are private: every query is scoped to the requesting user."""

    def get_queryset(self):
        return Conversation.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        return ConversationDetailSerializer if self.action == "retrieve" else ConversationSerializer


class AskView(APIView):
    throttle_scope = "ask"

    def post(self, request):
        payload = AskSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        try:
            question = sanitize_question(payload.validated_data["question"])
        except GuardrailViolation as exc:
            raise ValidationError({"question": [str(exc)]}) from exc

        conversation_id = payload.validated_data.get("conversation_id")
        if conversation_id:
            conversation = get_object_or_404(Conversation, pk=conversation_id, user=request.user)
        else:
            conversation = Conversation.objects.create(user=request.user, title=question[:80])

        def sse():
            for event in answer_stream(request.user, conversation, question):
                yield f"data: {json.dumps(event)}\n\n"

        response = StreamingHttpResponse(sse(), content_type="text/event-stream")
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"
        return response


class UsageView(APIView):
    """Per-member LLM token usage for the admin's organization over the last 30 days."""

    permission_classes = [IsOrgAdmin]

    def get(self, request):
        rows = (
            Message.objects.filter(
                role=MessageRole.ASSISTANT,
                conversation__user__organization_id=request.user.organization_id,
                created_at__gte=timezone.now() - timedelta(days=USAGE_WINDOW_DAYS),
            )
            .values(email=F("conversation__user__email"))
            .annotate(
                answers=Count("id"),
                input_tokens=Sum("prompt_tokens"),
                output_tokens=Sum("completion_tokens"),
            )
            .order_by("-input_tokens")
        )
        return Response({"window_days": USAGE_WINDOW_DAYS, "members": list(rows)})

