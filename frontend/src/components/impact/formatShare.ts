import type { NetworkImpact } from '@/entities/types'

/** The share of port pairs that lose their usual route */
export const formatShare = ({ affected, pairs }: Pick<NetworkImpact, 'affected' | 'pairs'>) =>
  `${Math.round((affected / pairs) * 100)}%`
