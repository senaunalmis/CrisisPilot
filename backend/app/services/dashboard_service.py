def get_analysis(event: dict) -> dict:
    return event.get("analysis") or event.get("response") or {}


def build_dashboard_metrics(events: list[dict]) -> dict:
    analyses = [get_analysis(event) for event in events]

    # Records stored before risk_score existed have no risk value. They are
    # left out of the average instead of being counted as zero risk.
    risk_scores = [
        analysis["risk_score"]
        for analysis in analyses
        if analysis.get("risk_score") is not None
    ]

    if risk_scores:
        global_risk_score = round(sum(risk_scores) / len(risk_scores))
        stability_index = round(100 - global_risk_score * 0.4, 1)
    else:
        global_risk_score = None
        stability_index = None

    return {
        "globalRiskScore": global_risk_score,
        "activeDisruptions": len(events),
        "criticalAlerts": sum(
            "critical" in (analysis.get("crisis_level") or "").lower()
            for analysis in analyses
        ),
        "stabilityIndex": stability_index,
        "recentEscalations": [
            {
                "title": event.get("title") or event["event_text"],
                "level": analysis.get("crisis_level") or "Unknown"
            }
            for event, analysis in list(zip(events, analyses))[:5]
        ],
        "activeMissions": [
            {
                "name": event.get("title") or event["event_text"],
                "location": (analysis.get("location") or {}).get("name"),
                "risk": analysis.get("risk_score"),
                "projectedReduction": (
                    analysis.get("expected_outcome") or {}
                ).get("risk_reduction_percent")
            }
            for event, analysis in list(zip(events, analyses))[:3]
        ]
    }
