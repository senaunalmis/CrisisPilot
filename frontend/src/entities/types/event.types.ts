export interface Event {
  id: string
  regionId: string
  zoneName: string
  /** null when the analysis has no risk score (records created before it existed) */
  riskScore: number | null
  primaryThreatVector: string
  status: 'critical' | 'elevated' | 'stable' | 'monitoring'
  timestamp: string
  /** Full text that was analyzed */
  description?: string
  source?: string
  sourceUrl?: string
  region?: string
  analysis?: {
    crisis_level?: string
    executive_summary?: string
    recommended_strategy?: {
      name?: string
      reason?: string
    }
    expected_outcome?: {
      delay_reduction_percent?: number | null
      cost_saving_percent?: number | null
      risk_reduction_percent?: number | null
    }
    top_actions?: Array<string | { priority?: string; action?: string; owner?: string }>
    secondary_risks?: Array<string | { priority?: string; action?: string; owner?: string }>
    confidence_score?: number
    supply_chain_impact?: {
      delay_days?: number | null
      cost_increase_percent?: number | null
    }
    recommended_hubs?: string[]
  }
}

export interface EventFilters {
  status?: Event['status']
  region?: string
  minRiskScore?: number
  maxRiskScore?: number
}

export interface EventListResponse {
  events: Event[]
  total: number
  page: number
  pageSize: number
}
