import type { ReactNode } from 'react'

const VARIANT_STYLES = {
  critical: 'bg-[#F85149]/10 text-[#F85149] border border-[#F85149]/30',
  elevated: 'bg-primary-container text-on-primary-container border border-primary/30',
  normal: 'bg-surface-variant text-on-surface-variant border border-outline-variant',
}

interface BadgeProps {
  children: ReactNode
  variant?: keyof typeof VARIANT_STYLES
}

export const Badge = ({ children, variant = 'normal' }: BadgeProps) => (
  <span className={`${VARIANT_STYLES[variant]} text-[10px] px-1 rounded uppercase font-label-caps`}>{children}</span>
)
