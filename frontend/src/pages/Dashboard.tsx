import { TelemetryCard, RecentAnalyses, RiskHeatmap, HighRiskRegionsTable } from '@/widgets'
import { useDashboardMetrics } from '@/hooks/useDashboardMetrics'
import { useEvents } from '@/hooks/useEvents'
import { ErrorState } from '@/shared/ui/ErrorState'
import type { TelemetryMetric } from '@/entities/types'

export const Dashboard = () => {
  const { data: metrics, isLoading, error, refetch } = useDashboardMetrics()
  const { data: eventData } = useEvents()
  const events = eventData?.events ?? []

  if (isLoading) {
    return (
      <main className="flex-1 p-gutter overflow-y-auto overflow-x-hidden flex flex-col gap-gutter">
        {/* Top Telemetry Row Skeleton */}
        <div className="grid grid-cols-4 gap-gutter shrink-0">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="bg-surface-container-low border border-outline-variant rounded h-24 animate-pulse" />
          ))}
        </div>

        {/* Main Workspace Skeleton */}
        <div className="grid grid-cols-12 grid-rows-2 gap-gutter flex-1 min-h-[500px]">
          <div className="col-span-8 row-span-2 bg-surface-container-low border border-outline-variant rounded animate-pulse" />
          <div className="col-span-4 row-span-2 bg-surface-container-low border border-outline-variant rounded animate-pulse" />
        </div>

        {/* Table Skeleton */}
        <div className="bg-surface-container-low border border-outline-variant rounded h-64 animate-pulse" />
      </main>
    )
  }

  if (error || !metrics) {
    return (
      <main className="flex-1 p-gutter overflow-y-auto overflow-x-hidden">
        <ErrorState message="Failed to load dashboard metrics" onRetry={() => refetch()} />
      </main>
    )
  }

  const telemetry: TelemetryMetric[] = [
    {
      label: 'Average Risk',
      value: metrics.averageRiskScore,
      maxValue: 100,
      status: metrics.averageRiskScore === null ? undefined : metrics.averageRiskScore >= 80 ? 'critical' : metrics.averageRiskScore >= 60 ? 'warning' : 'stable',
      icon: 'monitoring',
    },
    {
      label: 'Analyzed Events',
      value: metrics.analyzedEvents,
      icon: 'sensors',
    },
    {
      label: 'Critical Events',
      value: metrics.criticalEvents,
      status: metrics.criticalEvents > 0 ? 'critical' : 'normal',
      icon: 'warning',
    },
    {
      label: 'Awaiting Decision',
      value: metrics.awaitingDecision,
      status: metrics.awaitingDecision > 0 ? 'warning' : 'normal',
      icon: 'gavel',
    },
  ]

  const newestFirst = [...events].sort((a, b) => Date.parse(b.timestamp) - Date.parse(a.timestamp))
  const byRisk = [...events].sort((a, b) => (b.riskScore ?? -1) - (a.riskScore ?? -1))

  return (
    <main className="flex-1 p-gutter overflow-y-auto overflow-x-hidden flex flex-col gap-gutter">
      {/* Top Telemetry Row */}
      <div className="grid grid-cols-4 gap-gutter shrink-0">
        {telemetry.map((metric, index) => (
          <TelemetryCard key={index} metric={metric} />
        ))}
      </div>

      {/* Main Workspace: Bento Layout */}
      <div className="grid grid-cols-12 grid-rows-2 gap-gutter flex-1 min-h-[500px]">
        {/* Center Map Area (Spans 8 cols, 2 rows) */}
        <RiskHeatmap events={events} />

        <RecentAnalyses events={newestFirst.slice(0, 8)} />
      </div>

      {/* Bottom Data Table */}
      <HighRiskRegionsTable regions={byRisk} />
    </main>
  )
}
