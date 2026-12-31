"""Reads stored events. Older records have other field names than newer ones."""

MAX_TITLE_LENGTH = 200


def get_analysis(event: dict) -> dict:
    return event.get("analysis") or event.get("response") or {}


def get_title(event: dict) -> str:
    """Only events from the news have a title of their own."""
    return event.get("title") or event.get("event_text", "")[:MAX_TITLE_LENGTH]
