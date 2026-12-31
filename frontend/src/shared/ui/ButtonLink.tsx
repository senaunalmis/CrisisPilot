import { Link, type LinkProps } from 'react-router-dom'
import { getButtonStyles, type ButtonSize, type ButtonVariant } from './buttonStyles'

interface ButtonLinkProps extends LinkProps {
  variant?: ButtonVariant
  size?: ButtonSize
}

/** Opens another page, and looks like the buttons next to it. */
export const ButtonLink = ({ variant = 'primary', size = 'md', className = '', ...props }: ButtonLinkProps) => (
  <Link className={getButtonStyles(variant, size, className)} {...props} />
)
