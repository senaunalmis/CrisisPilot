export type ButtonVariant = 'primary' | 'outline' | 'danger'
export type ButtonSize = 'sm' | 'md'

const VARIANT_STYLES: Record<ButtonVariant, string> = {
  primary: 'bg-primary text-on-primary hover:bg-primary/90',
  outline: 'border border-outline-variant text-on-surface hover:bg-surface-variant',
  danger: 'bg-[#DA3633] text-white hover:bg-[#DA3633]/90',
}

const SIZE_STYLES: Record<ButtonSize, string> = {
  sm: 'px-3 py-1.5 text-xs',
  md: 'px-4 py-2 text-sm',
}

/** The look of a button, also for a link that starts an action. */
export const getButtonStyles = (variant: ButtonVariant, size: ButtonSize, className: string) =>
  `inline-flex items-center justify-center gap-1.5 rounded font-bold transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${VARIANT_STYLES[variant]} ${SIZE_STYLES[size]} ${className}`
