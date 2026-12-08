from google import genai
from google.genai import types

from app.config.settings import settings

client = genai.Client(
    api_key=settings.gemini_api_key,
    # Gemini often answers 503 for a few seconds when demand is high. The SDK
    # then waits longer before each new attempt.
    http_options=types.HttpOptions(
        retry_options=types.HttpRetryOptions(attempts=4)
    )
)

EMBEDDING_DIMENSIONS = 768
EMBEDDING_BATCH_SIZE = 50


def embed_texts(texts: list[str], task_type: str) -> list[list[float]]:
    """task_type is RETRIEVAL_DOCUMENT for stored texts, RETRIEVAL_QUERY for searches."""
    vectors = []

    for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
        response = client.models.embed_content(
            model="gemini-embedding-001",
            contents=texts[start:start + EMBEDDING_BATCH_SIZE],
            config={
                "task_type": task_type,
                "output_dimensionality": EMBEDDING_DIMENSIONS
            }
        )
        vectors.extend(item.values for item in response.embeddings)

    return vectors
