import { formatMetric } from '@/utils/formatMetric'

const HIGH = 80
const MEDIUM = 60

interface ConfidenceScoreProps {
  /** 0 to 100, or undefined when the analysis gave none */
  score: number | undefined
}

export const ConfidenceScore = ({ score }: ConfidenceScoreProps) => {
  const value = score ?? 0
  const [label, color] =
    value >= HIGH ? ['High Confidence', '#238636'] : value >= MEDIUM ? ['Medium Confidence', '#d29922'] : ['Low Confidence', '#F85149']

  return (
    <div>
      <div className="text-[10px] font-label-caps text-on-surface-variant mb-1">CONFIDENCE SCORE</div>
      <div className="space-y-1">
        <div className="flex items-center justify-between">
          <span className="text-data-metric font-bold">{formatMetric(score, { suffix: '%' })}</span>
          <span className="text-xs text-on-surface-variant">{label}</span>
        </div>
        <div className="w-full bg-surface-variant rounded-full h-2">
          <div className="h-2 rounded-full transition-all" style={{ width: `${value}%`, backgroundColor: color }} />
        </div>
      </div>
    </div>
  )
}
