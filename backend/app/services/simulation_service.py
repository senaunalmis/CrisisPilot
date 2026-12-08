from app.models.analysis import ResponseAnalysis
from app.services.gemini_service import generate_validated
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
    - location is the place where the current event happens, not a destination or
      the base of a company. Use the most specific place that the event text names.
      Its coordinates are the approximate centre of that place (for a strait or a
      sea, a point on the water). They are the only figures that you may take from
      general knowledge. Return null for location if the text names no place.
    - Set owner to null when no responsible party can be identified.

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
    precedents = format_precedents(find_precedents(event_text))
    prompt = build_prompt(event_text, precedents)
    return generate_validated(prompt, ResponseAnalysis).model_dump()
