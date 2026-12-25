"""Finds the port that a person means. Several matches are left to the person."""
import unicodedata
from difflib import get_close_matches

from app.models.assistant import ChosenPort
from app.services.route_service import get_ports, list_ports

MAX_CHOICES = 6


def find_port(mention: ChosenPort) -> tuple[dict | None, list[dict]]:
    """The port, or None and the ports to choose from."""
    ports = list_ports()
    if mention.code in get_ports():
        return next(port for port in ports if port["code"] == mention.code), []

    name, country = _simplify(mention.name), _simplify(mention.country or "")
    same_name = [port for port in ports if _simplify(port["name"]) == name]
    in_country = [port for port in same_name if _simplify(port["country"]) == country]

    # With a country that does not fit, the name alone is only a suggestion.
    certain = in_country if country else same_name
    if len(certain) == 1:
        return certain[0], []
    similar = _similar(ports, name)
    similar_in_country = [port for port in similar if _simplify(port["country"]) == country]
    return None, (in_country or similar_in_country or same_name or similar)[:MAX_CHOICES]


def _similar(ports: list[dict], name: str) -> list[dict]:
    names = {_simplify(port["name"]) for port in ports}
    close = get_close_matches(name, names, n=MAX_CHOICES, cutoff=0.8)
    return [
        port for port in ports
        if _simplify(port["name"]) in close or name in _simplify(port["name"]).split()
    ]


def _simplify(text: str) -> str:
    """Lower case without accents, also for the Turkish dotless i."""
    decomposed = unicodedata.normalize("NFKD", text.replace("ı", "i").replace("İ", "I"))
    return " ".join(
        "".join(char for char in decomposed if not unicodedata.combining(char)).lower().split()
    )
