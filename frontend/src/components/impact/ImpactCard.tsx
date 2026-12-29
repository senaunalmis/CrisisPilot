import type { ReactNode } from 'react'
import { Card } from '@/shared/ui'

interface ImpactCardProps {
  title: string
  note: string
  children: ReactNode
}

export const ImpactCard = ({ title, note, children }: ImpactCardProps) => (
  <Card className="p-density-med space-y-2">
    <h2 className="text-label-caps font-label-caps text-on-surface">{title}</h2>
    <p className="text-[11px] text-on-surface-variant">{note}</p>
    {children}
  </Card>
)
