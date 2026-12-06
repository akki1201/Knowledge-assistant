from collections.abc import Iterator
from functools import lru_cache

from django.conf import settings
from openai import OpenAI


@lru_cache(maxsize=1)
def get_client() -> OpenAI:
    return OpenAI(
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL or None,
        timeout=30,
        max_retries=2,
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    vectors: list[list[float]] = []
    step = settings.EMBEDDING_BATCH_SIZE
    for start in range(0, len(texts), step):
        response = get_client().embeddings.create(
            model=settings.EMBEDDING_MODEL,
            input=texts[start : start + step],
            dimensions=settings.EMBEDDING_DIM,
        )
        vectors.extend(item.embedding for item in response.data)
    return vectors


def stream_chat(messages: list[dict]) -> Iterator[tuple[str, object]]:
    """Yield ("token", str) items followed by one ("usage", (prompt_tokens, completion_tokens))."""
    options = {}
    if settings.LLM_STREAM_USAGE:
        options["stream_options"] = {"include_usage": True}
    if settings.LLM_REASONING_EFFORT:
        options["reasoning_effort"] = settings.LLM_REASONING_EFFORT
    stream = get_client().chat.completions.create(
        model=settings.CHAT_MODEL,
        messages=messages,
        stream=True,
        temperature=0.1,
        max_tokens=settings.MAX_ANSWER_TOKENS,
        **options,
    )
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            yield "token", chunk.choices[0].delta.content
        if chunk.usage:
            yield "usage", (chunk.usage.prompt_tokens, chunk.usage.completion_tokens)


def complete(messages: list[dict]) -> str:
    return "".join(value for kind, value in stream_chat(messages) if kind == "token")