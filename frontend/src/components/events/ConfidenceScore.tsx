import { formatMetric } from '@/utils/formatMetric'

const HIGH = 80
const MEDIUM = 60

interface ConfidenceScoreProps {
  /** 0 to 100, or undefined when the analysis gave none */
  score: number | undefined
}

export const ConfidenceScore = ({ score }: ConfidenceScoreProps) => {
  // A missing score is not a low score, so it gets no label and no bar.
  const level =
    score === undefined || score === null
      ? null
      : score >= HIGH
        ? { label: 'High Confidence', color: '#238636' }
        : score >= MEDIUM
          ? { label: 'Medium Confidence', color: '#d29922' }
          : { label: 'Low Confidence', color: '#F85149' }

  return (
    <div>
      <div className="text-[10px] font-label-caps text-on-surface-variant mb-1" title="The model's own estimate of how well the evidence supports its assessment. It is not a measured accuracy.">
        MODEL'S OWN CONFIDENCE
      </div>
      <div className="space-y-1">
        <div className="flex items-center justify-between">
          <span className="text-data-metric font-bold">{formatMetric(score, { suffix: '%' })}</span>
          {level && <span className="text-xs text-on-surface-variant">{level.label}</span>}
        </div>
        {level && (
          <div className="w-full bg-surface-variant rounded-full h-2">
            <div className="h-2 rounded-full transition-all" style={{ width: `${score}%`, backgroundColor: level.color }} />
          </div>
        )}
      </div>
    </div>
  )
}
