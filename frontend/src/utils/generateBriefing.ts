import type { Event } from '@/entities/types'
import { getExpectedOutcome } from './expectedOutcome'
import { formatMetric } from './formatMetric'

export const generateBriefing = (event: Event): string => {
  const topActions = event.analysis?.top_actions?.map(a => typeof a === 'string' ? a : a.action).join(', ') || 'N/A'

  let briefing = `CRISISPILOT BRIEFING
==================

EVENT
-----
${event.zoneName}

STRATEGY
--------
${event.analysis?.recommended_strategy?.name || event.primaryThreatVector}
${event.analysis?.recommended_strategy?.reason ? `\nReason: ${event.analysis.recommended_strategy.reason}` : ''}

TOP ACTIONS
-----------
${topActions}

RISK SCORE
-----------
${formatMetric(event.riskScore, { digits: 1 })}

STATUS
------
${event.status.toUpperCase()}
`

  const outcome = getExpectedOutcome(event)
  if (outcome.length > 0) {
    const expectedOutcome = outcome.map(({ label, value }) => `${label}: ${value}`).join(', ')
    briefing = briefing.replace(
      'TOP ACTIONS',
      `EXPECTED OUTCOME
----------------
${expectedOutcome}

TOP ACTIONS`
    )
  }

  return briefing
}
