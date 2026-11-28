import type { ButtonHTMLAttributes } from 'react'

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'danger' | 'link'
}

export function Button({ variant = 'primary', className = '', ...rest }: Props) {
  return <button className={`btn btn-${variant} ${className}`} {...rest} />
}
