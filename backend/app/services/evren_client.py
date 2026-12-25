import logging
import time

import httpx

from app.config.settings import settings

logger = logging.getLogger(__name__)

# The EVREN queue can be long, so an answer may take minutes.
TIMEOUT_SECONDS = 300
# A busy queue or a restarting server usually recovers within a minute.
RETRY_WAIT_SECONDS = (15, 60)
RETRIED_STATUS_CODES = {429, 500, 502, 503, 504}


def _is_temporary(error: httpx.HTTPError) -> bool:
    if isinstance(error, httpx.HTTPStatusError):
        return error.response.status_code in RETRIED_STATUS_CODES
    # Only when the request did not reach the platform. After a read timeout
    # the platform may still be writing the answer: sending the request again
    # would pay for it twice and keep other analyses waiting for minutes.
    return isinstance(error, (httpx.ConnectError, httpx.ConnectTimeout))


def _post(body: dict) -> httpx.Response:
    """The response, after retrying temporary failures."""
    for wait in (*RETRY_WAIT_SECONDS, None):
        try:
            response = httpx.post(
                f"{settings.evren_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {settings.evren_api_key}"},
                json=body,
                timeout=TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return response
        except httpx.HTTPError as error:
            if wait is None or not _is_temporary(error):
                raise
            logger.warning("EVREN request failed (%s), retrying in %s s", type(error).__name__, wait)
            time.sleep(wait)


def complete_json(prompt: str, thinking: bool | None = None) -> str:
    """The model's answer to the prompt, asked for as a JSON object.

    thinking replaces the EVREN_THINKING setting for this request.

    Raises httpx.HTTPError when the request fails, and ValueError when the
    response has no answer.
    """
    response = _post({
        "model": settings.evren_model,
        "messages": [{"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"},
        "thinking": settings.evren_thinking if thinking is None else thinking,
        # The same answer for the same prompt, as far as the model allows.
        "temperature": 0,
    })

    try:
        choice = response.json()["choices"][0]
        content = choice["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise ValueError("The response has no message content.") from error

    if not content:
        # Thinking can use up the output limit before the answer is written.
        logger.error("EVREN returned no answer (finish reason: %s)", choice.get("finish_reason"))
        raise ValueError("The response has no message content.")
    return content
