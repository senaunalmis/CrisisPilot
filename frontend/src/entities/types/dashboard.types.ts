export interface TelemetryMetric {
  label: string
  value: number | null
  maxValue?: number
  unit?: string
  trend?: number
  status?: 'warning' | 'stable' | 'critical' | 'normal'
  icon?: string
}

export interface Mission {
  id: string
  name: string
  region: string
  riskScore: number | null
  projectedReduction: number | null
  status: 'active' | 'completed' | 'failed'
}

export interface AgentStep {
  step: string
  status: 'pending' | 'processing' | 'complete' | 'failed'
  confidence?: number
  timestamp?: string
}

export interface Escalation {
  id: string
  title: string
  description: string
  timestamp: string
  severity: 'critical' | 'elevated' | 'normal'
}

export interface RecentEscalation {
  title: string
  level: string
}

export interface ActiveMission {
  name: string
  location: string | null
  risk: number | null
  projectedReduction: number | null
}

export interface DashboardMetrics {
  globalRiskScore: number | null
  activeDisruptions: number
  criticalAlerts: number
  stabilityIndex: number | null
  recentEscalations: RecentEscalation[]
  activeMissions: ActiveMission[]
}
