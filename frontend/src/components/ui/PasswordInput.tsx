import { useState, type ComponentProps } from 'react'

import { Icon } from '../common/Icon'
import { Input } from './Input'

// Password input with an eye button that shows or hides what was typed.
export function PasswordInput({ label, ...rest }: Omit<ComponentProps<typeof Input>, 'type' | 'className'>) {
  const [visible, setVisible] = useState(false)
  return (
    <div className="register-password password-field">
      <Input label={label} type={visible ? 'text' : 'password'} className="register-password-input" {...rest} />
      <button
        type="button"
        className="register-password-toggle"
        onClick={() => setVisible((current) => !current)}
        aria-label={`${visible ? 'Hide' : 'Show'} ${label.toLowerCase()}`}
        aria-pressed={visible}
      >
        <Icon name={visible ? 'eyeOff' : 'eye'} size={18} />
      </button>
    </div>
  )
}
