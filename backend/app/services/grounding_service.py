"""Checks that every cited source was really given to the model.

The model may cite only the current event and the past events it received.
Anything else is reported, so that the share of supported statements can be
measured (the grounding rate in the evaluation).
"""
from app.models.analysis import CURRENT_EVENT_SOURCE, Claim, ResponseAnalysis


def check_claim(claim: Claim, allowed_sources: set[str]) -> dict:
    invalid = sorted(set(claim.sources) - allowed_sources)
    if invalid:
        status = "invalid"
    elif claim.sources:
        status = "supported"
    else:
        status = "assumption"

    return {
        "statement": claim.statement,
        "sources": claim.sources,
        "status": status,
        "invalid_sources": invalid
    }


def ground_analysis(analysis: ResponseAnalysis, precedent_ids: list[str]) -> dict:
    """The analysis as a dict, with a status on each claim and a summary."""
    allowed = {CURRENT_EVENT_SOURCE, *precedent_ids}
    result = analysis.model_dump()

    result["key_facts"] = [
        check_claim(claim, allowed) for claim in analysis.key_facts
    ]
    for course, checked in zip(analysis.courses_of_action, result["courses_of_action"]):
        checked["claims"] = [check_claim(claim, allowed) for claim in course.claims]

    claims = result["key_facts"] + [
        claim for course in result["courses_of_action"] for claim in course["claims"]
    ]
    counts = {
        status: sum(claim["status"] == status for claim in claims)
        for status in ("supported", "assumption", "invalid")
    }
    result["grounding"] = {
        "claims": len(claims),
        **counts,
        # null instead of a rate when there was nothing to check
        "rate": round(counts["supported"] / len(claims), 3) if claims else None
    }
    return result
