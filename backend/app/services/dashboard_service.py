def get_analysis(event: dict) -> dict:
    return event.get("analysis") or event.get("response") or {}


def build_dashboard_metrics(events: list[dict], decided_event_ids: set[str]) -> dict:
    """Counts shown at the top of the dashboard.

    Every figure is a plain count or average of stored analyses, so the
    analyst can check it against the list of events.
    """
    analyses = [get_analysis(event) for event in events]

    # Records stored before risk_score existed have no risk value. They are
    # left out of the average instead of being counted as zero risk.
    risk_scores = [
        analysis["risk_score"]
        for analysis in analyses
        if analysis.get("risk_score") is not None
    ]

    return {
        "averageRiskScore": round(sum(risk_scores) / len(risk_scores)) if risk_scores else None,
        "analyzedEvents": len(events),
        "criticalEvents": sum(
            "critical" in (analysis.get("crisis_level") or "").lower()
            for analysis in analyses
        ),
        # Only analyses with courses of action can be decided on.
        "awaitingDecision": sum(
            bool(analysis.get("courses_of_action")) and str(event.get("_id")) not in decided_event_ids
            for event, analysis in zip(events, analyses)
        ),
    }
