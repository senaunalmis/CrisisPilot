import httpx

from app.config.settings import settings

# The EVREN queue can be long, so an answer may take minutes.
TIMEOUT_SECONDS = 300


def complete_json(prompt: str) -> str:
    """The model's answer to the prompt, asked for as a JSON object.

    Raises httpx.HTTPError when the request fails, and ValueError when the
    response does not have the OpenAI chat shape.
    """
    response = httpx.post(
        f"{settings.evren_base_url}/chat/completions",
        headers={"Authorization": f"Bearer {settings.evren_api_key}"},
        json={
            "model": settings.evren_model,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
            # The same answer for the same prompt, as far as the model allows.
            "temperature": 0,
        },
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()

    try:
        return response.json()["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError) as error:
        raise ValueError("The response has no message content.") from error
