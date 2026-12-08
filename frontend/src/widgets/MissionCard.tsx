import { Card, Badge, Icon } from '@/shared/ui'
import type { Mission } from '@/entities/types'
import { formatMetric } from '@/utils/formatMetric'

interface MissionCardProps {
  mission: Mission
}

export const MissionCard = ({ mission }: MissionCardProps) => {
  const isCritical = mission.riskScore !== null && mission.riskScore >= 90

  const getRiskBadgeVariant = (riskScore: number | null) => {
    if (riskScore === null) return 'normal'
    if (riskScore >= 90) return 'critical'
    if (riskScore >= 70) return 'elevated'
    return 'normal'
  }

  return (
    <Card className={`p-3 bg-surface-container flex flex-col gap-2 ${isCritical ? 'border border-[#F85149]/30 relative overflow-hidden' : ''}`}>
      {isCritical && (
        <div className="absolute top-0 left-0 w-1 h-full bg-[#F85149]" />
      )}
      <div className={`flex justify-between items-start ${isCritical ? 'pl-2' : ''}`}>
        <div>
          <div className="text-[12px] font-bold text-on-surface">{mission.name}</div>
          <div className="text-[10px] text-on-surface-variant mt-0.5">Region: {mission.region}</div>
        </div>
        <Badge variant={getRiskBadgeVariant(mission.riskScore)}>
          Risk: {formatMetric(mission.riskScore)}
        </Badge>
      </div>
      {/* INCOMPLETE: mission progress is not tracked by the backend yet. */}
      <div className={`mt-2 flex justify-between text-[10px] font-data-metric text-on-surface-variant ${isCritical ? 'pl-2' : ''}`}>
        <span>Progress</span>
        <span className="text-[#d29922]">Not finished</span>
      </div>
      <div className={`text-[10px] text-[#238636] mt-1 font-label-caps flex items-center gap-1 ${isCritical ? 'pl-2' : ''}`}>
        <Icon name="arrow_downward" className="text-[10px]" />
        Projected Reduction: {formatMetric(mission.projectedReduction, { prefix: '-', suffix: '%' })}
      </div>
    </Card>
  )
}
