"""Prepares a draft of the incident report that the NATO Shipping Centre asks for.

The fields are those of its online form (checked on 27 December 2026):
https://shipping.nato.int/nsc/incident-reporting.aspx

Only the text of the news report and its source are filled in. The form asks for
first-hand facts about a ship, such as its position, and an analyzed event does
not contain them. They stay empty for a person instead of being guessed, and no
assessment of the AI model is used. Nothing is sent or stored.
"""
from app.services.event_view import get_analysis, get_title

FORM_URL = "https://shipping.nato.int/nsc/incident-reporting.aspx"


def draft_incident_report(event: dict) -> dict:
    position = _position_hint(get_analysis(event).get("location"))
    return {
        "event_title": get_title(event),
        "form_url": FORM_URL,
        # In the order of the form.
        "fields": [
            _field("imo_number", "IMO Number", required=True, hint="7 digits."),
            _field("vessel_name", "Vessel Name", required=True),
            _field("mmsi", "MMSI", required=True, hint="9 digits."),
            _field("call_sign", "International Call Sign"),
            _field("flag", "Flag"),
            _field("date", "Current Date", hint="The day of the report, in UTC."),
            _field("time", "Time (UTC)", required=True, hint="The time of the report."),
            _field("movement", "Intended Movement (Course and Speed)"),
            _field("latitude", "Current Position Latitude", required=True, hint=position),
            _field("longitude", "Current Position Longitude", required=True, hint=position),
            _field(
                "description",
                "Incident Description",
                required=True,
                value=_describe(event),
                hint="Taken from the news report. Check it, and add what the ship saw itself and when.",
                multiline=True,
            ),
            _field("damage", "Damage"),
            _field("cargo", "Cargo"),
            _field("dead", "Number of dead"),
            _field("wounded", "Number of wounded"),
            _field("assistance", "Assistance requested", required=True, hint="Write None if no help is needed."),
            _field("telephone", "INMARSAT Telephone number"),
            _field("email", "Master email address", required=True),
            _field("details", "Additional details", hint="Type of facility if not a ship.", multiline=True),
        ],
    }


def _field(
    key: str,
    label: str,
    required: bool = False,
    value: str = "",
    hint: str | None = None,
    multiline: bool = False,
) -> dict:
    return {
        "key": key,
        "label": label,
        "required": required,
        "value": value,
        "hint": hint,
        "multiline": multiline,
    }


def _describe(event: dict) -> str:
    source = ", ".join(filter(None, [event.get("source"), event.get("source_url")]))
    return (
        f"{event.get('event_text', '').strip()}\n\n"
        f"Source: public report ({source or 'source not recorded'}). Not observed by the reporting ship."
    )


def _position_hint(location: dict | None) -> str:
    hint = "The position of the ship, not of the event."
    if not location:
        return hint
    return (
        f"{hint} The event is near {location['name']} "
        f"({location['latitude']}, {location['longitude']}), estimated by the AI model."
    )
