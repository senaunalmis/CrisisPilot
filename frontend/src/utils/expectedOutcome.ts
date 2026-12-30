import type { Event } from '@/entities/types'
import { formatMetric } from './formatMetric'

/** The expected figures that the analysis has evidence for. The others are left out. */
export const getExpectedOutcome = (event: Event) => {
  const outcome = event.analysis?.expected_outcome
  return [
    { label: 'Delay reduction', value: outcome?.delay_reduction_percent, color: 'text-primary' },
    { label: 'Cost savings', value: outcome?.cost_saving_percent, color: 'text-[#238636]' },
    { label: 'Risk reduction', value: outcome?.risk_reduction_percent, color: 'text-[#d29922]' },
  ]
    .filter(({ value }) => typeof value === 'number')
    .map((figure) => ({ ...figure, value: formatMetric(figure.value, { suffix: '%' }) }))
}
