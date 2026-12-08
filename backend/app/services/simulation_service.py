import logging

import httpx
from google.genai import errors
from pydantic import ValidationError

from app.models.analysis import ResponseAnalysis
from app.services.gemini_service import client
from app.services.historical_event_service import find_precedents, format_precedents
from app.utils.json_parser import parse_json_response

logger = logging.getLogger(__name__)


class AnalysisError(Exception):
    """The AI model was unreachable or returned an unusable analysis."""


def build_prompt(event_text: str, precedents: str) -> str:
    return f"""
    You are CrisisPilot, a decision support system for military logistics staff.

    You support planners responsible for sustainment, lines of communication,
    and supply chain resilience in contested environments. You advise.
    A human commander makes every decision.

    Tasks:

    1. Assess the severity of the disruption
    2. Assess the impact on sustainment and lines of communication
    3. Recommend a response strategy and explain why it fits
    4. Explain why other options are less suitable
    5. Prioritize actions from highest to lowest impact

    Disruption Event:

    {event_text}

    Similar Past Events:

    {precedents or "None found."}

    Evidence rules:

    - The only evidence is the text of the disruption event and of the similar
      past events above.
    - Never invent, guess, or estimate a number.
    - Fill delay_days, cost_increase_percent, delay_reduction_percent,
      cost_saving_percent, and risk_reduction_percent only when the evidence
      states a figure for that quantity. Otherwise return null.
    - Do not use 0 to mean unknown. 0 means the evidence states there is no change.
    - A figure from a past event describes that past event. Do not report it as
      a figure for the current event.
    - Do not put figures in text fields unless the evidence states them.
    - If important information is missing, say so in executive_summary.
    - Set owner to null when no responsible party can be identified.

    Scores (your own judgement, integers from 0 to 100):

    - risk_score: how severe the disruption is for logistics operations.
      0-29 low, 30-59 medium, 60-79 high, 80-100 critical.
    - confidence_score: how well the evidence supports this assessment.
      Sparse evidence means low confidence, even when the risk is high.

    Return ONLY valid JSON, without markdown, in this schema:

    {{
        "risk_score": <integer>,
        "executive_summary": "<text>",
        "recommended_strategy": {{
            "name": "<text>",
            "reason": "<text>"
        }},
        "expected_outcome": {{
            "delay_reduction_percent": <number or null>,
            "cost_saving_percent": <number or null>,
            "risk_reduction_percent": <number or null>
        }},
        "why_not_other_options": ["<text>"],
        "top_actions": [
            {{
                "priority": <integer, 1 is highest>,
                "action": "<text>",
                "owner": "<text or null>"
            }}
        ],
        "supply_chain_impact": {{
            "delay_days": <number or null>,
            "cost_increase_percent": <number or null>
        }},
        "recommended_hubs": ["<text>"],
        "secondary_risks": ["<text>"],
        "confidence_score": <integer>
    }}
    """


def simulate_response(event_text: str) -> dict:
    try:
        precedents = format_precedents(find_precedents(event_text))
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=build_prompt(event_text, precedents),
            config={"response_mime_type": "application/json"}
        )
    except (errors.APIError, httpx.HTTPError) as error:
        logger.error("Gemini request failed: %s", type(error).__name__)
        raise AnalysisError("The AI model is currently unavailable.") from error

    try:
        analysis = ResponseAnalysis.model_validate(
            parse_json_response(response.text or "")
        )
    except ValidationError as error:
        logger.error(
            "Gemini output failed validation: %s",
            [(item["loc"], item["type"]) for item in error.errors()]
        )
        raise AnalysisError("The AI model returned an invalid analysis.") from error
    except ValueError as error:
        logger.error("Gemini output is not valid JSON")
        raise AnalysisError("The AI model returned an invalid analysis.") from error

    return analysis.model_dump()
