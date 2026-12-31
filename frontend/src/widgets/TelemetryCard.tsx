import type { TelemetryMetric } from '@/entities/types'
import { Card, Icon } from '@/shared/ui'
import { formatMetric } from '@/utils/formatMetric'

const RED = { value: 'text-[#F85149]', badge: 'bg-[#F85149]/10 text-[#F85149] border border-[#F85149]/30' }

const STATUS_STYLES: Record<NonNullable<TelemetryMetric['status']>, { value: string; badge: string }> = {
  critical: RED,
  warning: RED,
  stable: { value: 'text-[#238636]', badge: 'bg-[#238636]/10 text-[#238636] border border-[#238636]/30' },
  normal: { value: 'text-on-surface', badge: '' },
}

export const TelemetryCard = ({ metric }: { metric: TelemetryMetric }) => {
  const styles = STATUS_STYLES[metric.status ?? 'normal']

  return (
    <Card className="p-density-med flex flex-col relative overflow-hidden">
      <div className="absolute top-0 right-0 p-2">
        <Icon name={metric.icon} className="text-outline text-[16px]" />
      </div>
      <div className="text-label-caps font-label-caps text-on-surface-variant uppercase tracking-widest border-b border-outline-variant pb-1 mb-2">
        {metric.label}
      </div>
      <div className="flex items-baseline gap-2">
        <span className={`font-data-metric text-data-metric text-2xl font-bold ${styles.value}`}>
          {formatMetric(metric.value)}
        </span>
        {metric.value !== null && metric.maxValue && (
          <span className="font-data-metric text-data-metric text-on-surface-variant text-sm">/{metric.maxValue}</span>
        )}
      </div>
      {metric.status && (
        <div className={`mt-1 text-[10px] font-label-caps ${styles.badge} rounded px-1 w-fit`}>
          {metric.status.toUpperCase()}
        </div>
      )}
    </Card>
  )
}
