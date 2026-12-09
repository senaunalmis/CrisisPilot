from app.config.settings import settings
from app.models.analysis import COURSE_COUNT, CURRENT_EVENT_SOURCE, ResponseAnalysis
from app.models.historical_event import HistoricalEvent
from app.services.gemini_service import generate_validated
from app.services.grounding_service import ground_analysis
from app.services.historical_event_service import find_precedents, format_precedents


def build_prompt(event_text: str, precedents: str) -> str:
    return f"""
    You are CrisisPilot, a decision support system for military logistics staff.

    You support planners responsible for sustainment, lines of communication,
    and supply chain resilience in contested environments. You advise.
    A human commander makes every decision.

    Tasks:

    1. Assess the severity of the disruption
    2. Assess the impact on sustainment and lines of communication
    3. Develop exactly {COURSE_COUNT} distinct courses of action, each with
       advantages, disadvantages, and risk (Low, Medium, or High)
    4. Name the course you would recommend and explain why. The commander may
       choose another one.
    5. Prioritize actions from highest to lowest impact

    Disruption Event:

    {event_text}

    Source ID of the disruption event: {CURRENT_EVENT_SOURCE}

    Similar Past Events (the ID of each is in square brackets):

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
    - location is the place where the current event happens, not a destination or
      the base of a company. Use the most specific place that the event text names.
      Its coordinates are the approximate centre of that place (for a strait or a
      sea, a point on the water). They are the only figures that you may take from
      general knowledge. Return null for location if the text names no place.
    - Set owner to null when no responsible party can be identified.

    Citing sources:

    - key_facts are the facts that the assessment rests on. Each course of
      action lists in claims the facts and expectations that support it.
    - Write one statement per claim. In sources, list the IDs of the texts
      that support it: {CURRENT_EVENT_SOURCE} for the disruption event, or the
      ID of a past event. Use no other IDs.
    - If no text above supports a statement, leave sources empty. It will be
      shown as an assumption. Do not cite a source that does not support it.

    Scores (your own judgement, integers from 0 to 100):

    - risk_score: how severe the disruption is for logistics operations.
      0-29 low, 30-59 medium, 60-79 high, 80-100 critical.
    - confidence_score: how well the evidence supports this assessment.
      Sparse evidence means low confidence, even when the risk is high.

    Return ONLY valid JSON, without markdown, in this schema:

    {{
        "location": {{
            "name": "<text>",
            "latitude": <decimal degrees>,
            "longitude": <decimal degrees>
        }} or null,
        "risk_score": <integer>,
        "executive_summary": "<text>",
        "key_facts": [
            {{"statement": "<text>", "sources": ["<source ID>"]}}
        ],
        "courses_of_action": [
            {{
                "name": "<text>",
                "description": "<text>",
                "advantages": ["<text>"],
                "disadvantages": ["<text>"],
                "risk": "Low" | "Medium" | "High",
                "claims": [
                    {{"statement": "<text>", "sources": ["<source ID>"]}}
                ]
            }}
        ],
        "recommended_course": <integer, 1 to {COURSE_COUNT}>,
        "recommendation_reason": "<text>",
        "expected_outcome": {{
            "delay_reduction_percent": <number or null>,
            "cost_saving_percent": <number or null>,
            "risk_reduction_percent": <number or null>
        }},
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
    return analyze_with_precedents(event_text, find_precedents(event_text))


def analyze_with_precedents(event_text: str, precedents: list[HistoricalEvent]) -> dict:
    """The analysis, given the past events to use as evidence.

    The evaluation calls this directly to compare ways of finding them.
    """
    prompt = build_prompt(event_text, format_precedents(precedents))
    analysis = generate_validated(prompt, ResponseAnalysis)

    result = ground_analysis(analysis, [event.id for event in precedents])
    # Needed to report and repeat the results: Google may retire a model.
    result["model"] = settings.analysis_model
    # Stored with the analysis so that every cited past event can be shown.
    result["precedents"] = [
        {
            "id": event.id,
            "name": event.name,
            "start_date": event.start_date.isoformat(),
            "sources": [str(url) for url in event.sources]
        }
        for event in precedents
    ]
    return result
