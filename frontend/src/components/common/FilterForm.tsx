import type { FormEvent, ReactNode } from 'react'

import { Button } from '../ui/Button'
import { Icon } from './Icon'

interface FilterFormProps {
  resetKey: string
  label: string
  children: ReactNode
  hasFilters: boolean
  onApply: (values: Record<string, string>) => void
  onClear: () => void
}

export function FilterForm({ resetKey, label, children, hasFilters, onApply, onClear }: FilterFormProps) {
  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const values: Record<string, string> = {}
    new FormData(event.currentTarget).forEach((value, key) => {
      values[key] = typeof value === 'string' ? value.trim() : ''
    })
    onApply(values)
  }

  return (
    <form key={resetKey} className="card filter-form" aria-label={label} onSubmit={handleSubmit} noValidate>
      <div className="filter-fields">{children}</div>
      <div className="filter-actions">
        <Button type="submit">
          <Icon name="search" size={18} />
          Apply filters
        </Button>
        {hasFilters && (
          <Button variant="secondary" onClick={onClear}>
            Clear filters
          </Button>
        )}
      </div>
    </form>
  )
}
