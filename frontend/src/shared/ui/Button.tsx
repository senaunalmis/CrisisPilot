import type { ButtonHTMLAttributes } from 'react'
import { getButtonStyles, type ButtonSize, type ButtonVariant } from './buttonStyles'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant
  size?: ButtonSize
}

export const Button = ({ variant = 'primary', size = 'md', type = 'button', className = '', ...props }: ButtonProps) => (
  <button type={type} className={getButtonStyles(variant, size, className)} {...props} />
)
