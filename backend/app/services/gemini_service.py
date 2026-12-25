import logging
from contextlib import contextmanager
from typing import TypeVar

import httpx
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from app.config.settings import settings
from app.services import evren_client
from app.utils.json_parser import parse_json_response

logger = logging.getLogger(__name__)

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

Output = TypeVar("Output", bound=BaseModel)


class AnalysisError(Exception):
    """The AI model was unreachable or returned unusable output."""


@contextmanager
def _report_unavailable():
    try:
        yield
    except (errors.APIError, httpx.HTTPError) as error:
        logger.error("AI model request failed: %s", type(error).__name__)
        raise AnalysisError("The AI model is currently unavailable.") from error


def _generate_json_text(prompt: str, thinking: bool | None) -> str:
    if settings.llm_provider == "evren":
        return evren_client.complete_json(prompt, thinking)

    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )
    return response.text or ""


def generate_validated(
    prompt: str, output_model: type[Output], thinking: bool | None = None
) -> Output:
    """Analyses are written by the provider set in LLM_PROVIDER.

    thinking=False asks EVREN for a quick answer. Gemini ignores it.
    """
    try:
        with _report_unavailable():
            text = _generate_json_text(prompt, thinking)
        return output_model.model_validate(parse_json_response(text))
    except ValidationError as error:
        logger.error(
            "AI model output failed validation: %s",
            [(item["loc"], item["type"]) for item in error.errors()]
        )
        raise AnalysisError("The AI model returned an invalid analysis.") from error
    except ValueError as error:
        logger.error("AI model output is not valid JSON")
        raise AnalysisError("The AI model returned an invalid analysis.") from error


def embed_texts(texts: list[str], task_type: str) -> list[list[float]]:
    """task_type is RETRIEVAL_DOCUMENT for stored texts, RETRIEVAL_QUERY for searches."""
    vectors = []

    for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
        with _report_unavailable():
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
