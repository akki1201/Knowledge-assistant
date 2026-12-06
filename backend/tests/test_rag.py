import pytest

from apps.accounts.models import Role
from apps.chat.models import Conversation, Message, MessageRole
from apps.chat.rag import NO_ANSWER, usable_history
from apps.chat.retrieval import hybrid_search
from apps.documents.models import Chunk, DocumentStatus

pytestmark = pytest.mark.django_db


def test_refusals_and_their_questions_are_left_out_of_history(make_user):
    conversation = Conversation.objects.create(user=make_user("Acme", Role.ADMIN), title="t")
    for role, content in [
        (MessageRole.USER, "How much leave?"),
        (MessageRole.ASSISTANT, NO_ANSWER),
        (MessageRole.USER, "What is the VPN rule?"),
        (MessageRole.ASSISTANT, "Use the VPN on public Wi-Fi [1]."),
    ]:
        Message.objects.create(conversation=conversation, role=role, content=content)

    assert [m.content for m in usable_history(conversation)] == ["What is the VPN rule?", "Use the VPN on public Wi-Fi [1]."]


def test_relevance_threshold_drops_unrelated_chunks(make_user, make_document, settings):
    user = make_user("Acme", Role.ADMIN)
    document = make_document(user.organization)
    document.status = DocumentStatus.READY
    document.save()
    Chunk.objects.create(document=document, position=0, content="unrelated", embedding=[1.0] + [0.0] * 1535)
    orthogonal_query = [0.0, 1.0] + [0.0] * 1534  # cosine distance 1.0 from the chunk

    settings.RAG_MAX_DISTANCE = 0.0
    assert len(hybrid_search(user, "zzz", orthogonal_query)) == 1
    settings.RAG_MAX_DISTANCE = 0.5
    assert hybrid_search(user, "zzz", orthogonal_query) == []
