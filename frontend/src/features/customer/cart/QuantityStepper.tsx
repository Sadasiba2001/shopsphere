import { useId, useState, type KeyboardEvent } from 'react'

import { Icon } from '../../../components/common/Icon'

const MAX_QUANTITY = 1_000_000

interface QuantityStepperProps {
  value: number
  onChange: (quantity: number) => void
  label: string
  disabled?: boolean
  hideLabel?: boolean
}

export function QuantityStepper({ value, onChange, label, disabled = false, hideLabel = false }: QuantityStepperProps) {
  const inputId = useId()
  const [draft, setDraft] = useState<string | null>(null)

  const commit = () => {
    if (draft === null) {
      return
    }
    const parsed = Number(draft)
    setDraft(null)
    if (!/^\d+$/.test(draft.trim()) || parsed < 1) {
      return
    }
    const quantity = Math.min(parsed, MAX_QUANTITY)
    if (quantity !== value) {
      onChange(quantity)
    }
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Enter') {
      event.preventDefault()
      commit()
    }
  }

  return (
    <div className="quantity-field">
      <label htmlFor={inputId} className={hideLabel ? 'sr-only' : 'form-label'}>
        {label}
      </label>
      <div className="quantity-stepper">
        <button
          type="button"
          className="quantity-button"
          onClick={() => onChange(value - 1)}
          disabled={disabled || value <= 1}
          aria-label="Decrease quantity"
        >
          <Icon name="minus" size={16} />
        </button>
        <input
          id={inputId}
          className="quantity-input"
          type="text"
          inputMode="numeric"
          pattern="[0-9]*"
          value={draft ?? String(value)}
          onChange={(event) => setDraft(event.target.value)}
          onBlur={commit}
          onKeyDown={handleKeyDown}
          disabled={disabled}
        />
        <button
          type="button"
          className="quantity-button"
          onClick={() => onChange(value + 1)}
          disabled={disabled || value >= MAX_QUANTITY}
          aria-label="Increase quantity"
        >
          <Icon name="plus" size={16} />
        </button>
      </div>
    </div>
  )
}
