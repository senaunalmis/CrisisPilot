export interface TelemetryMetric {
  label: string
  value: number | null
  maxValue?: number
  unit?: string
  trend?: number
  status?: 'warning' | 'stable' | 'critical' | 'normal'
  icon?: string
}

/** A step on the unfinished Simulation Detail page. */
export interface AgentStep {
  step: string
  status: 'pending' | 'processing' | 'complete' | 'failed'
  confidence?: number
  timestamp?: string
}

/** Plain counts and averages of the stored analyses. */
export interface DashboardMetrics {
  /** Average risk score of the analyzed events; null when none has a score */
  averageRiskScore: number | null
  analyzedEvents: number
  criticalEvents: number
  /** Analyzed events on which no decision has been recorded yet */
  awaitingDecision: number
}
