import type { ReactNode } from 'react'

interface CardProps {
  children: ReactNode
  className?: string
}

export const Card = ({ children, className = '' }: CardProps) => (
  <div className={`bg-surface-container-low border border-outline-variant rounded ${className}`}>{children}</div>
)
