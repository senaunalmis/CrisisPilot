import type { Decision, Event } from '@/entities/types'

// Kept apart from the components, so that editing a component file can be
// hot-reloaded during development.

export const getStatusLabel = (status: Event['status']) => {
  switch (status) {
    case 'critical': return 'CRITICAL'
    case 'elevated': return 'ELEVATED'
    case 'monitoring': return 'MONITOR'
    default: return 'STABLE'
  }
}

export const formatDecision = (decision: Decision) =>
  decision.course !== null ? `Course ${decision.course}: ${decision.course_name}` : `Other: ${decision.other_action}`
